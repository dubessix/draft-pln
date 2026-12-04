"""Cycle 2 — Friday arrives: care moments speak as Zora, in HER locked voice.

F1: every proactive moment carries a personality tag (care -> zora, systems ->
ultron). F2: the welcome-back briefing is hers when her care follow-up rides in
it. F4: the evening debrief is opt-in, built from real local data only, at most
five sentences, once per day, and silent when there is nothing true to say.
"""

from __future__ import annotations

import datetime as dt
import unittest
import uuid
from unittest.mock import patch

from backend.app.core import arrival, proactive
from backend.app.core.proactive import PcReadings


def at(hour: int, minute: int = 0, days: int = 0, base: dt.datetime | None = None) -> dt.datetime:
    anchor = base or dt.datetime.now().astimezone()
    return anchor.replace(hour=hour, minute=minute, second=0, microsecond=0) + dt.timedelta(days=days)


def ev(title: str, start: dt.datetime, hours: int = 3, category: str = "exam") -> dict:
    return {"id": uuid.uuid4().hex, "title": title, "category": category, "description": "{}",
            "start_time": start.replace(tzinfo=None).isoformat(),
            "end_time": (start + dt.timedelta(hours=hours)).replace(tzinfo=None).isoformat(),
            "_start": start, "_end": start + dt.timedelta(hours=hours)}


class Case(unittest.TestCase):
    def setUp(self):
        proactive.clear()
        self.addCleanup(proactive.clear)

    def speak(self, now, *, readings=None, events=(), active=True, helper=False):
        with patch.object(proactive, "_active", return_value=active), \
                patch.object(proactive, "top_memory_app", return_value="Chrome"):
            return proactive.run_checks(now=now, readings=readings or PcReadings(),
                                        events=list(events), helper_connected=helper)


# ---------------------------------------------------------------------------
# F1 — the personality tag
# ---------------------------------------------------------------------------
class TestPersonalityTagging(unittest.TestCase):
    def test_care_kinds_are_zora(self):
        now = at(15)
        self.assertEqual(proactive._item("care", "t", "s", now)["personality"], "zora")
        self.assertEqual(proactive._item("stress_care", "t", "s", now)["personality"], "zora")
        self.assertEqual(proactive._item("debrief", "t", "s", now)["personality"], "zora")

    def test_system_kinds_are_ultron(self):
        now = at(15)
        self.assertEqual(proactive._item("pc", "t", "s", now)["personality"], "ultron")
        self.assertEqual(proactive._item("anything_new", "t", "s", now)["personality"], "ultron")

    def test_explicit_tag_wins(self):
        now = at(15)
        self.assertEqual(proactive._item("pc", "t", "s", now, personality="zora")["personality"], "zora")


class TestMomentVoices(Case):
    def test_followup_moment_is_zora(self):
        now = at(11)
        # started 5h ago with a 3h run -> it ENDED 2h ago (inside the 1..36h gate)
        event = ev("math exam", now - dt.timedelta(hours=5), hours=3)
        moments = proactive.event_checks(now, [event], {}, "Sir", active=True)
        self.assertEqual(len(moments), 1)
        self.assertEqual(moments[0]["personality"], "zora")
        self.assertIn("How did the math exam go", moments[0]["speech"])

    def test_evening_before_moment_is_zora(self):
        now = at(20)
        event = ev("interview", at(10, base=now + dt.timedelta(days=1)), category="interview")
        moments = proactive.event_checks(now, [event], {}, "Sir", active=True)
        self.assertEqual(len(moments), 1)
        self.assertEqual(moments[0]["personality"], "zora")

    def test_late_night_moment_is_zora(self):
        now = at(1)
        event = ev("exam", at(9, base=now))
        moments = proactive.event_checks(now, [event], {}, "Sir", active=True)
        self.assertEqual(len(moments), 1)
        self.assertEqual(moments[0]["personality"], "zora")

    def test_pc_strain_moment_is_ultron(self):
        now = at(15)
        high = PcReadings(ram_percent=93)
        with patch.object(proactive, "top_memory_app", return_value="Chrome"):
            state = {}
            moments = proactive.pc_checks(now, high, state, "Sir",
                                          helper_connected=True, active=True)
        self.assertFalse(moments)  # needs 5 minutes of sustained strain
        for minute in range(1, 5):
            moments = proactive.pc_checks(now + dt.timedelta(minutes=minute), high,
                                          state, "Sir", helper_connected=True, active=True)
        self.assertEqual(len(moments), 1)
        self.assertEqual(moments[0]["personality"], "ultron")


# ---------------------------------------------------------------------------
# F2 — the briefing voice follows the care follow-up
# ---------------------------------------------------------------------------
class TestBriefingVoice(unittest.TestCase):
    def _briefing(self, followup):
        now = at(17)
        data = {"missed": [], "tasks": [], "next_event": None, "plan": [],
                "goals": [], "followup": followup, "last_session": None}
        with patch.object(arrival, "last_seen", return_value=now - dt.timedelta(hours=3)), \
                patch.object(arrival, "touch"), \
                patch.object(arrival, "_gather", return_value=data), \
                patch.object(arrival, "_load", return_value={}), \
                patch.object(arrival, "_save"):
            return arrival.briefing(now=now)

    def test_with_care_followup_zora_delivers(self):
        payload = self._briefing("How did the math exam go, Sir?")
        self.assertEqual(payload["personality"], "zora")
        self.assertIn("math exam", payload["speech"])

    def test_without_followup_the_butler_welcomes_back(self):
        payload = self._briefing(None)
        self.assertEqual(payload["personality"], "ultron")


# ---------------------------------------------------------------------------
# F4 — the evening debrief (opt-in)
# ---------------------------------------------------------------------------
class IsolatedData(unittest.TestCase):
    """Real runtime paths (conftest TEST_ROOT) + the real test database;
    the config opt-in is patched per test. No global patches."""

    STATE_FILES = ("proactive.json", "undo_journal.json", "presence.json")

    def setUp(self):
        self._clear()
        self.addCleanup(self._clear)

    def _clear(self):
        from backend.app.database.db import get_db_connection
        from backend.app.runtime_paths import runtime_data_path

        for name in self.STATE_FILES:
            try:
                runtime_data_path(name).unlink()
            except OSError:
                pass
        with get_db_connection() as conn:
            conn.execute("DELETE FROM project_tasks")
            conn.commit()

    def add_task(self, title: str, due: dt.datetime | None, status: str = "todo") -> None:
        from backend.app.database.db import get_db_connection

        with get_db_connection() as conn:
            conn.execute("INSERT INTO project_tasks (title, due_date, priority, status)"
                         " VALUES (?, ?, 'medium', ?)",
                         (title, due.isoformat() if due else None, status))
            conn.commit()

    def journal(self, summary: str, when: dt.datetime) -> None:
        from backend.app.core import action_journal


        entry = {"id": uuid.uuid4().hex[:10], "kind": "organize", "summary": summary,
                 "at": when.timestamp(), "undone": False}
        items = action_journal._load()
        items.insert(0, entry)
        action_journal._save(items)


class TestEveningDebrief(IsolatedData):
    def _run(self, now, state, active=True, enabled=True):
        with patch.object(proactive, "_zora_config",
                          return_value={"evening_debrief": enabled}):
            return proactive.evening_debrief(now, state, "Sir", active=active)

    def test_opt_in_by_default_off_in_real_config(self):
        self.assertFalse(proactive._zora_config().get("evening_debrief", False))

    def test_debrief_speaks_once_with_real_data(self):
        now = at(20)
        self.journal("organized Downloads into folders", now - dt.timedelta(hours=2))
        self.add_task("maths revision", now.replace(hour=23, minute=59))
        state = {}
        moments = self._run(now, state)
        self.assertEqual(len(moments), 1)
        self.assertEqual(moments[0]["personality"], "zora")
        self.assertEqual(moments[0]["kind"], "debrief")
        self.assertLessEqual(len(moments[0]["speech"].split(". ")), 5)  # at most five sentences
        self.assertIn("organized Downloads into folders", moments[0]["speech"])
        self.assertIn("maths revision", moments[0]["speech"])
        again = self._run(now + dt.timedelta(minutes=10), state)
        self.assertEqual(again, [])  # once per day

    def test_disabled_means_silence(self):
        now = at(20)
        self.journal("organized Downloads", now - dt.timedelta(hours=2))
        self.assertEqual(self._run(now, {}, enabled=False), [])

    def test_outside_window_is_silent(self):
        self.add_task("maths revision", at(23, 59))
        for hour in (10, 23, 2):
            self.assertEqual(self._run(at(hour), {}, enabled=True), [])

    def test_inactive_is_silent(self):
        now = at(20)
        self.journal("organized Downloads", now - dt.timedelta(hours=2))
        self.assertEqual(self._run(now, {}, active=False), [])

    def test_nothing_true_is_silent(self):
        now = at(20)
        self.assertEqual(self._run(now, {}), [])  # no journal, no tasks

    def test_journal_only_is_still_a_debrief(self):
        now = at(20)
        self.journal("wrote the physics notes", now - dt.timedelta(hours=1))
        moments = self._run(now, {})
        self.assertEqual(len(moments), 1)
        self.assertIn("wrote the physics notes", moments[0]["speech"])

    def test_slipped_task_gets_a_gentle_line(self):
        now = at(20)
        self.add_task("maths revision", now - dt.timedelta(hours=3))  # overdue
        moments = self._run(now, {})
        self.assertEqual(len(moments), 1)
        self.assertIn("slipped past their time", moments[0]["speech"])
        self.assertIn("no weight on it", moments[0]["speech"])
        self.assertIn("maths revision", moments[0]["speech"])

    def test_undone_journal_entries_do_not_count(self):
        from backend.app.core import action_journal

        now = at(20)
        entry = {"id": "undo1", "kind": "move", "summary": "moved a file", "at": now.timestamp(),
                 "undone": True}
        action_journal._save([entry])
        self.assertEqual(self._run(now, {}), [])

    def test_old_journal_entries_do_not_count(self):
        now = at(20)
        self.journal("yesterday work", now - dt.timedelta(days=2))
        self.assertEqual(self._run(now, {}), [])


class TestDebriefInRunLoop(Case):
    def test_run_checks_includes_debrief_when_enabled(self):
        now = at(20)
        with patch.object(proactive, "_zora_config",
                          return_value={"evening_debrief": True}), \
                patch.object(proactive, "_debrief_data",
                             return_value={"done": ["organized notes"],
                                           "open_today": []}):
            moments = self.speak(now)
        debriefs = [m for m in moments if m["kind"] == "debrief"]
        self.assertEqual(len(debriefs), 1)
        self.assertEqual(debriefs[0]["personality"], "zora")

    def test_run_checks_default_config_stays_silent(self):
        moments = self.speak(at(20))
        self.assertFalse([m for m in moments if m.get("kind") == "debrief"])


if __name__ == "__main__":
    unittest.main()
