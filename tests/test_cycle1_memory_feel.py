"""Cycle 1 — memory he can feel.

PH 1.1 continuity greeting: the welcome-back briefing gains one line from the
real deterministic session digest (silence when there is nothing true to say).
PH 1.2 "remember that ..." by voice: real manage_memory through the real
ToolRegistry, offline, zero tokens; forgetting is deliberately NOT matched.
PH 1.3 stress records are real and bounded; care arrives ONCE, gently; the
emotional recall bound keeps feelings gentle instead of flooding the prompt.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import unittest
import uuid
from datetime import datetime as _dt, timedelta as _td
from unittest.mock import patch

from backend.app.core import arrival, proactive
from backend.app.core.local_command_engine import (
    _format_tool_reply,
    match_local_command,
    try_local_command,
)
from backend.app.emotion.signal_analyzer import (
    STRESS_RECORD_THRESHOLD,
    latest_unsurfaced_stress,
    record_turn_stress,
)
from backend.app.memory.recall_context import (
    EMOTIONAL_RECALL_LIMIT,
    build_recall_context,
)
from backend.app.memory.session_summary import refresh_session_summary


def dt_local_now() -> _dt:
    return _dt.now().astimezone()


def _local(year: int, month: int, day: int, hour: int, minute: int = 0) -> _dt:
    return _dt(year, month, day, hour, minute).astimezone()


class IsolatedRuntime(unittest.TestCase):
    """Owns the runtime state files this suite uses (conftest redirects all
    runtime paths to TEST_ROOT, so no global patching is needed or wanted)."""

    STATE_FILES = ("stress_signals.json", "presence.json", "proactive.json")

    def setUp(self) -> None:
        self._clear_state()
        self.addCleanup(self._clear_state)

    def _clear_state(self) -> None:
        from backend.app.runtime_paths import runtime_data_path

        for name in self.STATE_FILES:
            try:
                runtime_data_path(name).unlink()
            except OSError:
                pass


# ---------------------------------------------------------------------------
# PH 1.1 — continuity greeting
# ---------------------------------------------------------------------------
class TestContinuitySentence(IsolatedRuntime):
    def _summary(self, hours_ago: float, focus=None, intent: str = "Conversation") -> dict:
        stamp = (_dt.now().astimezone() - _td(hours=hours_ago)).isoformat()
        return {
            "last_activity_at": stamp,
            "recent_focus": focus or [],
            "latest": {"timestamp": stamp, "intent": intent, "user": ""},
        }

    def test_line_from_real_focus(self):
        line = arrival._continuity_sentence(
            self._summary(30, focus=[{"user": "React notes revision"},
                                     {"user": "maths revision plan"}]),
            _dt.now().astimezone(),
        )
        self.assertIn("Picking up where we left off last time", line)
        self.assertIn("React notes revision", line)
        self.assertIn("maths revision plan", line)

    def test_same_day_says_earlier_today(self):
        line = arrival._continuity_sentence(
            self._summary(3, focus=[{"user": "the Flask API"}]), _dt.now().astimezone()
        )
        self.assertIn("earlier today", line)

    def test_stale_summary_stays_silent(self):
        self.assertEqual(arrival._continuity_sentence(self._summary(80), _dt.now().astimezone()), "")

    def test_empty_summary_stays_silent(self):
        self.assertEqual(arrival._continuity_sentence(None, _dt.now().astimezone()), "")
        self.assertEqual(arrival._continuity_sentence({}, _dt.now().astimezone()), "")

    def test_intent_only_fallback(self):
        line = arrival._continuity_sentence(
            self._summary(6, intent="Coding"), _dt.now().astimezone()
        )
        self.assertIn("you were on coding", line)

    def test_plain_conversation_intent_stays_silent(self):
        self.assertEqual(
            arrival._continuity_sentence(
                self._summary(6, intent="Conversation"), _dt.now().astimezone()
            ),
            "",
        )

    def test_compose_places_continuity_after_greeting(self):
        now = _local(2026, 12, 3, 19, 0)
        data = {
            "missed": [], "tasks": [], "next_event": None, "goals": [], "followup": None,
            "plan": ["Your exam starts at 4 PM."],
            "last_session": {
                "last_activity_at": (now - _td(hours=4)).isoformat(),
                "recent_focus": [{"user": "React notes revision"}],
                "latest": {"timestamp": (now - _td(hours=4)).isoformat(),
                           "intent": "Conversation", "user": ""},
            },
        }
        text = arrival.compose(data, now)
        sentences = text.split(". ")
        self.assertEqual(len(sentences) >= 4, True)
        # greeting -> continuity -> plan (continuity is the first thing after hello)
        self.assertEqual(sentences[1], "Welcome back")
        self.assertIn("Picking up where we left off", sentences[2])
        self.assertIn("4 PM", text)


class TestGatherAttachesRealSummary(IsolatedRuntime):
    """End-to-end: a real saved session digest reaches the arrival briefing.

    Uses the conftest-isolated TEST_ROOT database directly (no global patches)."""

    TABLES = ("sessions", "conversations", "reminder_inbox",
              "project_tasks", "calendar_events")

    def setUp(self):
        IsolatedRuntime.setUp(self)
        self.addCleanup(self._clear)
        self._clear()

    def _clear(self):
        from backend.app.database.db import get_db_connection

        with get_db_connection() as conn:
            for table in self.TABLES:
                conn.execute(f"DELETE FROM {table}")
            conn.commit()

    def _save_session(self, session_id: str) -> None:
        from backend.app.database.db import get_db_connection

        stamp = (dt_local_now() - _td(hours=1)).isoformat()
        with get_db_connection() as conn:
            conn.execute(
                "INSERT INTO sessions (id, active_project, summary, started_at, ended_at, personality)"
                " VALUES (?, 'personal', NULL, ?, NULL, 'ultron')",
                (session_id, stamp))
            conn.execute(
                "INSERT INTO conversations (id, session_id, timestamp, user_message,"
                " ai_response, intent, personality, tools_used, widget_shown, response_ms)"
                " VALUES ('t1', ?, ?, ?, 'Sure.', 'Conversation', 'ultron', '[]', NULL, 0)",
                (session_id,
                 (dt_local_now() - _td(minutes=30)).isoformat(),
                 "Finish the React notes revision"))
            conn.commit()
            refresh_session_summary(conn, session_id)
            conn.commit()

    def test_briefing_carries_continuity_from_real_data(self):
        session_id = f"c1-{uuid.uuid4().hex[:8]}"
        self._save_session(session_id)
        now = _dt.now().astimezone()
        data = arrival._gather(now - _td(hours=3), now)
        self.assertIsNotNone(data.get("last_session"))
        focus = [f.get("user", "") for f in (data["last_session"].get("recent_focus") or [])]
        self.assertTrue(any("React notes revision" in f for f in focus))
        text = arrival.compose(data, now)
        self.assertIn("Picking up where we left off", text)
        self.assertIn("React notes revision", text)


# ---------------------------------------------------------------------------
# PH 1.2 — "remember that ..." by voice
# ---------------------------------------------------------------------------
class TestRememberIntent(unittest.TestCase):
    def test_remember_that_maps_to_real_memory_tool(self):
        plan = match_local_command("Remember that my exam is on Friday")
        self.assertEqual(plan["tool_id"], "manage_memory")
        self.assertEqual(plan["arguments"]["action"], "remember")
        self.assertEqual(plan["arguments"]["content"], "my exam is on Friday")

    def test_original_case_is_preserved(self):
        plan = match_local_command("Remember that My Exam IS on Friday")
        self.assertEqual(plan["arguments"]["content"], "My Exam IS on Friday")

    def test_never_forget_variant(self):
        plan = match_local_command("don't forget to call Ravi tomorrow")
        self.assertEqual(plan["arguments"]["action"], "remember")
        self.assertEqual(plan["arguments"]["content"], "to call Ravi tomorrow")

    def test_recall_list_and_search(self):
        plan = match_local_command("what do you remember")
        self.assertEqual(plan["arguments"]["action"], "list")
        plan = match_local_command("What do you remember about my exam?")
        self.assertEqual(plan["arguments"]["action"], "search")
        self.assertEqual(plan["arguments"]["content"], "my exam")

    def test_note_down_still_creates_a_note(self):
        plan = match_local_command("note down buy milk")
        self.assertEqual(plan["tool_id"], "manage_note")

    def test_forget_is_never_matched_by_voice(self):
        # Deleting memories keeps its explicit confirmation flow. One spoken
        # sentence must never trigger a manage_memory forget/correct.
        for phrase in ("forget my exam memory", "delete what you remember",
                       "forget everything I told you"):
            plan = match_local_command(phrase)
            self.assertFalse(
                plan and plan.get("tool_id") == "manage_memory"
                and plan.get("arguments", {}).get("action") in {"forget", "correct"},
                phrase,
            )

    def test_remember_with_content_still_reaches_memory(self):
        plan = match_local_command("remember the tune he played")
        self.assertEqual(plan["arguments"]["action"], "remember")
        self.assertEqual(plan["arguments"]["content"], "the tune he played")

    def test_bare_remember_needs_content(self):
        self.assertIsNone(match_local_command("remember"))
        self.assertIsNone(match_local_command("remember that"))

    def test_unrelated_sentence_falls_through(self):
        self.assertIsNone(match_local_command("what is the weather like"))


class TestMemoryReplyFormat(unittest.TestCase):
    def _plan(self, action: str) -> dict:
        return {"tool_id": "manage_memory", "arguments": {"action": action}}

    def test_remember_success_is_warm(self):
        reply = _format_tool_reply(
            "manage_memory", {"success": True, "data": {"message": "Remembered."}},
            self._plan("remember"),
        )
        self.assertEqual(reply, "Kept safely, Sir. I will not forget.")

    def test_already_saved_is_honest(self):
        reply = _format_tool_reply(
            "manage_memory", {"success": True, "data": {"message": "Already remembered."}},
            self._plan("remember"),
        )
        self.assertEqual(reply, "That one is already safe with me, Sir.")

    def test_list_recap(self):
        reply = _format_tool_reply(
            "manage_memory",
            {"success": True, "data": {"memories": [{"content": "My exam is on Friday"}]}},
            self._plan("list"),
        )
        self.assertIn("Here is what I remember, Sir", reply)
        self.assertIn("My exam is on Friday", reply)

    def test_search_recap_uses_hits(self):
        reply = _format_tool_reply(
            "manage_memory",
            {"success": True, "data": {"results": [{"text": "Exam on Friday"}]}},
            self._plan("search"),
        )
        self.assertIn("Exam on Friday", reply)

    def test_empty_memory_is_honest(self):
        reply = _format_tool_reply(
            "manage_memory", {"success": True, "data": {"memories": []}}, self._plan("list")
        )
        self.assertEqual(reply, "Nothing saved under that yet, Sir.")


class TestRememberEndToEnd(IsolatedRuntime):
    """Real ToolRegistry + real memory storage: offline, zero tokens.

    Uses the conftest-isolated TEST_ROOT database (the vector store creates its
    own table there); no global patches."""

    def setUp(self):
        IsolatedRuntime.setUp(self)
        self.addCleanup(self._clear)
        self._clear()

    def _clear(self):
        from backend.app.database.db import get_db_connection

        with get_db_connection() as conn:
            for table in ("sessions", "conversations"):
                conn.execute(f"DELETE FROM {table}")
            try:
                conn.execute("DELETE FROM vector_memories")
            except Exception:
                pass  # the vector store creates its table on first use
            conn.commit()

    def test_remember_then_recall_offline(self):
        from backend.app.tools.tool_registry import ToolRegistry

        saved = asyncio.run(try_local_command(
            "Remember that my exam is on Friday", session_id="c1-e2e",
            registry=ToolRegistry(),
        ))
        self.assertIsNotNone(saved)
        self.assertEqual(saved["tool_id"], "manage_memory")
        self.assertEqual(saved["content"], "Kept safely, Sir. I will not forget.")

        recalled = asyncio.run(try_local_command(
            "What do you remember?", session_id="c1-e2e",
            registry=ToolRegistry(),
        ))
        self.assertIn("Here is what I remember, Sir", recalled["content"])
        self.assertIn("exam is on Friday", recalled["content"])


# ---------------------------------------------------------------------------
# PH 1.3 — real stress records; care arrives ONCE
# ---------------------------------------------------------------------------
class TestStressRecords(IsolatedRuntime):
    def test_high_stress_turn_is_recorded(self):
        record = record_turn_stress(
            "this is broken, nothing works, I give up",
            now=_local(2026, 12, 3, 2, 30),
        )
        self.assertIsNotNone(record)
        self.assertGreaterEqual(record["score"], STRESS_RECORD_THRESHOLD)
        self.assertIn("frustration", record["kinds"])
        self.assertIn("late_night", record["kinds"])

    def test_calm_daytime_turn_records_nothing(self):
        self.assertIsNone(record_turn_stress("what is the weather like", now=_local(2026, 12, 3, 13, 0)))

    def test_cooldown_prevents_a_burst(self):
        first = record_turn_stress("nothing works, I hate this, it is broken", now=_local(2026, 12, 3, 2, 0))
        self.assertIsNotNone(first)
        second = record_turn_stress("still broken, garbage, give up", now=_local(2026, 12, 3, 2, 10))
        self.assertIsNone(second)
        later = record_turn_stress("still broken, garbage, give up", now=_local(2026, 12, 3, 23, 1))
        self.assertIsNotNone(later)

    def test_history_is_bounded(self):
        for day in range(1, 12):  # 11 records with >2h gaps
            record_turn_stress("broken, nothing works, give up", now=_local(2026, 12, day, 2, 0))
        from backend.app.runtime_paths import runtime_data_path

        state = json.loads(runtime_data_path("stress_signals.json").read_text())
        self.assertLessEqual(len(state["records"]), 10)

    def test_surface_window(self):
        record = record_turn_stress("nothing works, I hate this, it is broken", now=_local(2026, 12, 3, 2, 0))
        self.assertIsNotNone(latest_unsurfaced_stress(now=_local(2026, 12, 3, 4, 0)))
        self.assertIsNone(latest_unsurfaced_stress(now=_local(2026, 12, 3, 9, 0)))


class TestCareArrivesOnce(IsolatedRuntime):
    def _record(self):
        return record_turn_stress(
            "nothing works, I hate this, it is broken", now=_local(2026, 12, 3, 2, 0)
        )

    def test_care_speaks_exactly_once(self):
        record = self._record()
        self.assertIsNotNone(record)
        state = {}
        moments = proactive.stress_care(_local(2026, 12, 3, 2, 1), state, "Sir", active=True)
        self.assertEqual(len(moments), 1)
        self.assertEqual(moments[0]["kind"], "stress_care")
        self.assertIn("Sir", moments[0]["speech"])
        self.assertTrue(moments[0]["speech"])
        self.assertIn("stress|" + record["id"], state["said"])
        again = proactive.stress_care(_local(2026, 12, 3, 2, 2), state, "Sir", active=True)
        self.assertEqual(again, [])

    def test_quiet_hours_stay_quiet(self):
        self._record()
        state = {}
        moments = proactive.stress_care(_local(2026, 12, 3, 2, 1), state, "Sir", active=False)
        self.assertEqual(moments, [])

    def test_no_record_no_care(self):
        moments = proactive.stress_care(_local(2026, 12, 3, 2, 1), {}, "Sir", active=True)
        self.assertEqual(moments, [])

    def test_late_night_care_words(self):
        line = proactive._stress_line({"kinds": ["late_night"]}, "Sir")
        self.assertIn("into the night", line)
        self.assertIn("one small step", line)

    def test_frustration_care_words(self):
        line = proactive._stress_line({"kinds": ["frustration"]}, "Sir")
        self.assertIn("rough day", line)
        self.assertIn("not on you", line)

    def test_chat_turn_feeds_the_recorder(self):
        from backend.app.services.chat_service import process_chat_message

        class FakeOrchestrator:
            async def process_request(self, **_kwargs):
                raise RuntimeError("cycle-1 wiring probe stops here")

        with patch("backend.app.emotion.signal_analyzer.record_turn_stress") as spy:
            with contextlib.suppress(Exception):
                asyncio.run(process_chat_message(
                    FakeOrchestrator(), "remember my exam is Friday",
                    session_id="c1-wiring", project_id="personal",
                ))
        spy.assert_called_once_with("remember my exam is Friday")


# ---------------------------------------------------------------------------
# PH 1.3 — emotional recall stays bounded (gentle, never flooding)
# ---------------------------------------------------------------------------
def _emotional_row(index: int) -> dict:
    """A vector-store row as recall returns it (id/content/similarity/metadata)."""
    return {
        "id": f"c1-{index}",
        "content": f"feeling number {index}",
        "similarity": 0.7,
        "metadata": {"project_id": "personal", "category": "session_event",
                     "updated_at": f"2026-12-0{index}T10:00:00+00:00"},
        "created_at": f"2026-12-0{index}T10:00:00+00:00",
    }


class TestEmotionalRecallBound(unittest.TestCase):
    def test_at_most_three_emotional_items(self):
        result = build_recall_context(
            project_id="personal",
            exact_documents=[],
            vector_emotional=[_emotional_row(i) for i in range(1, 6)],
        )
        emotional = [p for p in result["provenance"] if p.get("source_id", "").startswith("c1-")]
        self.assertLessEqual(len(emotional), EMOTIONAL_RECALL_LIMIT)
        self.assertGreater(len(emotional), 0)
        # newest three kept, oldest two bounded away
        self.assertIn("feeling number 5", result["context"])
        self.assertIn("feeling number 3", result["context"])
        self.assertNotIn("feeling number 1", result["context"])
        self.assertNotIn("feeling number 2", result["context"])


if __name__ == "__main__":
    unittest.main()


class TestContinuityFocusWords(IsolatedRuntime):
    def test_command_wrapper_is_stripped_from_focus(self):
        summary = {
            "last_activity_at": (_dt.now().astimezone() - _td(hours=30)).isoformat(),
            "recent_focus": [{"user": "Remember that my exam is on Friday"},
                             {"user": "note down buy milk"}],
            "latest": {"intent": "Conversation", "user": ""},
        }
        line = arrival._continuity_sentence(summary, _dt.now().astimezone())
        self.assertIn("you were on my exam is on Friday", line)
        self.assertIn("buy milk", line)
        self.assertNotIn("Remember that", line)
        self.assertNotIn("note down", line)
