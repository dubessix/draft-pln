"""
V2.1 Local Command Engine tests.

Covers: deterministic command matching, safe arithmetic, honest fall-through
(no fabricated answers), tool execution through the real ToolRegistry, route
honesty ("local_command"), and the orchestrator offline fast-path integration.
"""

import asyncio
import pytest

from backend.app.core import local_command_engine as engine
from backend.app.core.orchestrator import CognitiveOrchestrator


def _match(text):
    plan = engine.match_local_command(text)
    return plan


class TestMatchers:
    def test_time(self):
        plan = _match("what time is it")
        assert plan and plan["reply"].endswith(", Sir.")

    def test_date(self):
        plan = _match("what day is it today")
        assert plan and "reply" in plan

    def test_math_basic(self):
        plan = _match("calculate 45*12")
        assert plan["reply"].startswith("That comes to 540")

    def test_math_percent(self):
        plan = _match("what is 15% of 200")
        assert plan["reply"] == "That comes to 30, Sir."

    def test_math_power(self):
        plan = _match("calculate 2^10")
        assert plan["reply"] == "That comes to 1024, Sir."

    def test_math_rejects_injection(self):
        assert _match("calculate __import__('os').system('rm -rf /')") is None
        assert _match("what is (lambda: 1)()") is None

    def test_math_rejects_division_by_zero(self):
        plan = _match("calculate 5/0")
        assert plan and "error_reply" in plan

    def test_system_status_full(self):
        plan = _match("system status")
        assert plan["tool_id"] == "system_metrics"

    def test_system_status_cpu(self):
        plan = _match("how much cpu is being used?")
        assert plan["tool_id"] == "system_metrics" and plan["focus"] == ["cpu"]

    def test_system_action_not_matched(self):
        assert _match("free up ram right now") is None
        assert _match("kill the process using cpu") is None

    def test_reminder_create_relative(self):
        plan = _match("remind me in 20 minutes to drink water")
        assert plan["tool_id"] == "manage_reminder"
        assert plan["arguments"]["title"] == "drink water"
        assert plan["arguments"]["target_time"] == "20 minutes"

    def test_reminder_without_time_is_honest(self):
        plan = _match("remind me to drink water")
        assert plan and "error_reply" in plan
        assert "When should that remind you" in plan["error_reply"]

    def test_reminder_list(self):
        plan = _match("show my reminders")
        assert plan["arguments"]["action"] == "list"

    def test_reminder_delete(self):
        plan = _match("delete reminder drink water")
        assert plan["arguments"]["action"] == "delete"

    def test_task_add(self):
        plan = _match("add task finish project docs")
        assert plan["tool_id"] == "manage_task"
        assert plan["arguments"]["title"] == "finish project docs"

    def test_task_list(self):
        plan = _match("show tasks")
        assert plan["arguments"]["action"] == "list"

    def test_note_create(self):
        plan = _match("note down the exam is on Friday")
        assert plan["tool_id"] == "manage_note"
        assert plan["arguments"]["action"] == "create"
        assert "exam is on Friday" in plan["arguments"]["content"]

    def test_note_list_and_search(self):
        assert _match("show my notes")["arguments"]["action"] == "list"
        plan = _match("find note exam")
        assert plan["arguments"]["action"] == "search"

    def test_clipboard_write_and_read(self):
        plan = _match("copy hello world to clipboard")
        assert plan["tool_id"] == "clipboard"
        assert plan["arguments"]["text"] == "hello world"
        assert _match("what did i copy")["tool_id"] == "clipboard"

    def test_notify(self):
        plan = _match("notify me that the build finished")
        assert plan["tool_id"] == "notify"
        assert "build finished" in plan["arguments"]["message"].lower()

    def test_open_apps(self):
        assert _match("open calculator")["tool_id"] == "open_calculator"
        assert _match("open chrome")["tool_id"] == "open_chrome"
        assert _match("open vscode")["tool_id"] == "open_vscode"

    def test_open_url(self):
        plan = _match("open python.org")
        assert plan["tool_id"] == "open_url"
        assert plan["arguments"]["url"].startswith("https://")

    def test_open_folder_falls_through(self):
        # Path resolution belongs to the AI brain, not the deterministic engine.
        assert _match("open my Desktop and show what's there") is None
        assert _match("open resume folder") is None

    def test_help(self):
        plan = _match("help")
        assert "Offline" in plan["reply"] and "Groq" in plan["reply"]

    def test_conversation_falls_through(self):
        assert _match("hey Ultron, how are you doing today?") is None
        assert _match("write me a poem about the sea") is None
        assert _match("") is None

    def test_dangerous_requests_fall_through(self):
        assert _match("delete all my files") is None
        assert _match("format the disk") is None


class TestSafety:
    def test_safe_math_blocks_names_and_calls(self):
        with pytest.raises(Exception):
            engine._safe_math("__import__('os')")
        with pytest.raises(Exception):
            engine._safe_math("().__class__")

    def test_long_prompt_falls_through(self):
        assert engine.match_local_command("a" * 400) is None


class _StubKeyManager:
    def __init__(self, configured):
        self._configured = configured

    def has_real_key(self, provider):
        return self._configured


class _StubRouter:
    def __init__(self, configured):
        self.key_manager = _StubKeyManager(configured)


class TestProviderDetection:
    def test_no_keys(self):
        assert engine.any_provider_configured(_StubRouter(False)) is False

    def test_any_key(self):
        assert engine.any_provider_configured(_StubRouter(True)) is True

    def test_unknown_router_never_hijacks(self):
        class Weird:
            pass

        assert engine.any_provider_configured(Weird()) is True


class TestFormatting:
    def test_metrics_reply(self):
        reply = engine._format_metrics(
            {"cpu": "12.0%", "ram": "26.3%", "disk": "18.7%"}, []
        )
        assert "CPU" in reply and "RAM" in reply and reply.endswith(", Sir.")

    def test_metrics_unavailable_honest(self):
        reply = engine._format_metrics({}, ["battery"])
        assert "unavailable" in reply

    def test_tool_failure_honest(self):
        reply = engine._format_tool_reply(
            "system_metrics", {"success": False, "error": "sensor missing"}, {"focus": []}
        )
        assert "did not work" in reply and "sensor missing" in reply


class TestTryLocalCommand:
    def test_non_command_returns_none(self):
        result = asyncio.run(
            engine.try_local_command("write me a sonnet", "sess1")
        )
        assert result is None

    def test_direct_reply(self):
        result = asyncio.run(engine.try_local_command("what time is it", "sess1"))
        assert result["content"].endswith(", Sir.")
        assert result["tool_id"] is None

    def test_tool_reply_via_registry(self):
        result = asyncio.run(engine.try_local_command("system status", "sess1"))
        assert result["tool_id"] == "system_metrics"
        assert result["tool_result"]["success"] is True
        assert "CPU" in result["content"]


class TestOrchestratorIntegration:
    def test_offline_turn_uses_local_path(self):
        orchestrator = CognitiveOrchestrator()
        result = asyncio.run(
            orchestrator.process_request("what time is it", session_id="local-test-1")
        )
        assert result["provider_route"]["provider"] == "local_command"
        assert result["provider_route"]["offline"] is True
        assert result["content"].endswith(", Sir.")
        assert result["pending_confirmation"] is None

    def test_offline_turn_runs_real_tool(self):
        orchestrator = CognitiveOrchestrator()
        result = asyncio.run(
            orchestrator.process_request("system status", session_id="local-test-2")
        )
        assert result["tools_used"] == ["system_metrics"]
        assert result["provider_route"]["provider"] == "local_command"
        assert "%" in result["content"]

    def test_offline_note_persists_and_lists(self):
        orchestrator = CognitiveOrchestrator()
        first = asyncio.run(
            orchestrator.process_request(
                "note down the arch upgrade is scheduled", session_id="local-test-3"
            )
        )
        assert first["tools_used"] == ["manage_note"]
        assert "Noted" in first["content"]
        second = asyncio.run(
            orchestrator.process_request("show my notes", session_id="local-test-3")
        )
        assert "arch upgrade" in second["content"]

    def test_offline_chat_still_honest(self):
        orchestrator = CognitiveOrchestrator()
        result = asyncio.run(
            orchestrator.process_request(
                "explain quantum entanglement to me", session_id="local-test-4"
            )
        )
        # Non-deterministic turn: the honest offline message, not a fake answer.
        assert "[Offline]" in result["content"]
