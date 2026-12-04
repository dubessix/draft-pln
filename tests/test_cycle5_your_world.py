"""Cycle 5 — routines onboarding, continuous briefing, her daily picks.

PH 5.1: "show my routines" reaches the real routine tool; the reply is the
onboarding — what exists plus the one-line permission rule.
PH 5.2: the morning briefing carries yesterday's real focus (silence when
nothing is true, command wrappers stripped, 72-hour freshness window).
PH 5.3: her picks come only from real local data — fewer when less is true,
an honest note when there is nothing at all.
"""

from __future__ import annotations

import datetime as dt
import unittest
import uuid

from backend.app.core.local_command_engine import (
    _format_tool_reply,
    match_local_command,
)
from backend.app.core.your_world import build_picks
from backend.app.tools.daily_briefing_tool import DailyBriefingTool


def at(hour: int, minute: int = 0, days: int = 0, base: dt.datetime | None = None) -> dt.datetime:
    anchor = base or dt.datetime.now().astimezone()
    return anchor.replace(hour=hour, minute=minute, second=0, microsecond=0) + dt.timedelta(days=days)


def _summary(hours_ago: float, focus=None, intent: str = "Conversation") -> dict:
    stamp = (dt.datetime.now().astimezone() - dt.timedelta(hours=hours_ago)).isoformat()
    return {"last_activity_at": stamp,
            "recent_focus": focus or [],
            "latest": {"timestamp": stamp, "intent": intent, "user": ""}}


# ---------------------------------------------------------------------------
# PH 5.1 — routines onboarding by voice
# ---------------------------------------------------------------------------
class TestRoutinesOnboarding(unittest.TestCase):
    def test_show_routines_maps_to_the_real_tool(self):
        plan = match_local_command("show my routines")
        self.assertEqual(plan["tool_id"], "routine")
        self.assertEqual(plan["arguments"]["action"], "list")

    def test_run_by_name_needs_the_word_routine(self):
        plan = match_local_command("run the coding mode routine")
        self.assertEqual(plan["tool_id"], "routine")
        self.assertEqual(plan["arguments"].get("action"), "run")
        self.assertEqual(plan["arguments"].get("name"), "coding mode")

    def test_generic_run_phrases_stay_with_the_brain(self):
        # "run rm junk.txt" is a terminal ask — never silently a routine name.
        self.assertIsNone(match_local_command("run rm junk.txt"))
        self.assertIsNone(match_local_command("run the command"))

    def test_listing_reply_is_the_onboarding(self):
        reply = _format_tool_reply(
            "routine",
            {"success": True, "data": {"routines": {"coding mode": 5, "normal mode": 2}}},
            {"tool_id": "routine", "arguments": {"action": "list"}},
        )
        self.assertIn("coding mode (5 steps)", reply)
        self.assertIn("normal mode (2 steps)", reply)
        self.assertIn("waits for your yes", reply)

    def test_empty_routines_reply_is_honest_and_explains(self):
        reply = _format_tool_reply(
            "routine", {"success": True, "data": {"routines": {}}},
            {"tool_id": "routine", "arguments": {"action": "list"}},
        )
        self.assertIn("No routines saved yet", reply)
        self.assertIn("routines.yaml", reply)
        self.assertIn("waits for your yes", reply)


# ---------------------------------------------------------------------------
# PH 5.2 — the continuous morning briefing
# ---------------------------------------------------------------------------
class TestBriefingContinuity(unittest.TestCase):
    def setUp(self):
        self.tool = DailyBriefingTool()
        self.now = at(8)

    def test_continuity_from_real_focus(self):
        phrase = self.tool._continuity_phrase(
            _summary(20, focus=[{"user": "React notes revision"}]), self.now)
        self.assertTrue(phrase.startswith("Picking up from last time"))
        self.assertIn("React notes revision", phrase)

    def test_stale_silence(self):
        self.assertEqual(self.tool._continuity_phrase(_summary(80), self.now), "")

    def test_command_wrapper_stripped(self):
        phrase = self.tool._continuity_phrase(
            _summary(10, focus=[{"user": "Remember that my exam is on Friday"}]), self.now)
        self.assertIn("my exam is on Friday", phrase)
        self.assertNotIn("Remember that", phrase)

    def test_compose_speeks_continuity_after_greeting(self):
        speech, _text = self.tool._compose(
            self.now, "Good morning, Sir.", {}, {},  # weather, news unavailable
            {"events": [], "reminders": [], "tasks": [], "goals": [],
             "summary": _summary(20, focus=[{"user": "the Flask API"}])},
            (False, False, False, False),
        )
        sentences = [s for s in speech.split(". ") if s]
        self.assertEqual(sentences[0], "Good morning, Sir")
        self.assertEqual(sentences[1], "It's "
                         + f"{self.now.strftime('%A')}, {self.now.day} {self.now.strftime('%B')}")
        self.assertIn("Picking up from last time", sentences[2])
        self.assertIn("the Flask API", sentences[2])

    def test_compose_without_summary_is_the_cold_report(self):
        speech, _text = self.tool._compose(
            self.now, "Good morning, Sir.", {}, {},
            {"events": [], "reminders": [], "tasks": [], "goals": [], "summary": None},
            (False, False, False, False),
        )
        self.assertNotIn("Picking up", speech)


# ---------------------------------------------------------------------------
# PH 5.3 — her daily picks (real data, honest empties)
# ---------------------------------------------------------------------------
class TempDb(unittest.TestCase):
    """Uses the conftest-isolated TEST_ROOT database directly — no global
    patches (a patch-based version poisoned sibling test modules)."""

    def setUp(self):
        self._clear()
        self.addCleanup(self._clear)

    def _clear(self):
        from backend.app.database.db import get_db_connection

        with get_db_connection() as conn:
            for table in ("sessions", "conversations", "project_tasks", "calendar_events"):
                conn.execute(f"DELETE FROM {table}")
            try:
                conn.execute("DELETE FROM vector_memories")
            except Exception:
                pass  # the vector store creates its table on first use
            conn.commit()

    def save_session_with_focus(self, user_text: str) -> None:
        from backend.app.database.db import get_db_connection
        from backend.app.memory.session_summary import refresh_session_summary

        session_id = f"c5-{uuid.uuid4().hex[:8]}"
        with get_db_connection() as conn:
            conn.execute(
                "INSERT INTO sessions (id, active_project, summary, started_at, ended_at, personality)"
                " VALUES (?, 'personal', NULL, ?, NULL, 'ultron')",
                (session_id, (dt.datetime.now().astimezone() - dt.timedelta(hours=1)).isoformat()))
            conn.execute(
                "INSERT INTO conversations (id, session_id, timestamp, user_message,"
                " ai_response, intent, personality, tools_used, widget_shown, response_ms)"
                " VALUES ('t1', ?, ?, ?, 'Sure.', 'Conversation', 'ultron', '[]', NULL, 0)",
                (session_id,
                 (dt.datetime.now().astimezone() - dt.timedelta(minutes=30)).isoformat(),
                 user_text))
            conn.commit()
            refresh_session_summary(conn, session_id)
            conn.commit()

    def add_task(self, title: str, due: dt.datetime | None) -> None:
        from backend.app.database.db import get_db_connection

        with get_db_connection() as conn:
            conn.execute("INSERT INTO project_tasks (title, due_date, priority, status)"
                         " VALUES (?, ?, 'medium', 'todo')",
                         (title, due.isoformat() if due else None))
            conn.commit()

    def add_event(self, title: str, start: dt.datetime, category: str = "exam") -> None:
        from backend.app.database.db import get_db_connection

        with get_db_connection() as conn:
            conn.execute(
                "INSERT INTO calendar_events (title, start_time, end_time, category)"
                " VALUES (?, ?, ?, ?)",
                (title, start.isoformat(),
                 (start + dt.timedelta(hours=2)).isoformat(), category))
            conn.commit()


class TestYourWorldPicks(TempDb):
    def test_three_real_picks(self):
        self.save_session_with_focus("Finish the React notes revision")
        now = dt.datetime.now().astimezone()
        self.add_task("maths revision", now.replace(hour=23, minute=59))
        self.add_event("Physics exam", at(10, days=1))
        result = build_picks(now)
        self.assertEqual(len(result["picks"]), 3)
        sources = [p["source"] for p in result["picks"]]
        self.assertEqual(sources, ["memory", "tasks", "events"])
        self.assertIn("React notes revision", result["picks"][0]["line"])
        self.assertIn("maths revision", result["picks"][1]["line"])
        self.assertIn("Physics exam", result["picks"][2]["line"])
        self.assertEqual(result["mode"], "local")
        self.assertIsNone(result["note"])

    def test_overdue_task_gets_the_gentle_line(self):
        self.add_task("maths revision", at(7))
        result = build_picks(at(9))
        self.assertIn("slipped past its time", result["picks"][0]["line"])
        self.assertIn("no weight on it", result["picks"][0]["line"])

    def test_nothing_true_means_an_honest_note(self):
        result = build_picks(at(9))
        self.assertEqual(result["picks"], [])
        self.assertIn("Nothing to pick from yet", result["note"])

    def test_stale_memory_is_not_a_pick(self):
        self.save_session_with_focus("old topic")  # ~1h old is fine
        result = build_picks(at(9, base=dt.datetime.now().astimezone() + dt.timedelta(days=5)))
        self.assertFalse([p for p in result["picks"] if p["source"] == "memory"])

    def test_non_important_events_are_not_picks(self):
        self.add_event("lunch with Rohan", at(13), category="social")
        result = build_picks(at(9))
        self.assertFalse([p for p in result["picks"] if p["source"] == "events"])


if __name__ == "__main__":
    unittest.main()
