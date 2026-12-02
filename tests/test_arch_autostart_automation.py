"""Opt-in Arch/XFCE automation; isolated storage, no real desktop/system changes."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import sys
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from click.testing import CliRunner

from backend.app import automation, autostart, autostart_session
from backend.app.cli import main
from backend.app.database.db import get_db_connection
from backend.app.tools import pc_tools
from backend.app.tools.tool_registry import ToolRegistry


@pytest.fixture(autouse=True)
def isolated_schedules():
    automation.schedules()
    with get_db_connection() as conn:
        conn.execute("DELETE FROM automation_runs")
        conn.execute("DELETE FROM automation_schedules")
        conn.commit()
    yield
    with get_db_connection() as conn:
        conn.execute("DELETE FROM automation_runs")
        conn.execute("DELETE FROM automation_schedules")
        conn.commit()


def new_schedule(every=None, steps=None):
    return automation.create("Status check", steps or [{"tool": "system_metrics"}],
                             "2026-01-01T00:00:00+00:00", every)


def test_xfce_autostart_adds_managed_login_bridge(tmp_path):
    env = {"XDG_CURRENT_DESKTOP": "XFCE", "XDG_CONFIG_HOME": str(tmp_path)}
    with patch.dict(os.environ, env, clear=True), \
         patch.object(autostart.platform, "system", return_value="Linux"), \
         patch.object(autostart, "_systemctl", return_value=(True, "enabled")) as systemctl:
        assert autostart.enable()["success"]
        entry = autostart.xfce_entry_path()
        text = entry.read_text()
        assert "OnlyShowIn=XFCE;" in text
        assert autostart.XFCE_MARKER in text
        assert "autostart_session.py" in text
        assert autostart.status()["enabled"]
        assert autostart.disable()["success"]
        assert not entry.exists()
        assert all("--now" not in call.args for call in systemctl.call_args_list)


def test_xfce_does_not_overwrite_an_unmanaged_entry(tmp_path):
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE", "XDG_CONFIG_HOME": str(tmp_path)}, clear=True), \
         patch.object(autostart.platform, "system", return_value="Linux"), \
         patch.object(autostart, "_systemctl") as systemctl:
        path = autostart.xfce_entry_path()
        path.parent.mkdir(parents=True)
        path.write_text("[Desktop Entry]\nName=My own launcher\n")
        assert not autostart.enable()["success"]
        assert "My own launcher" in path.read_text()
        systemctl.assert_not_called()


def test_disable_reports_systemd_failure_and_preserves_entry(tmp_path):
    with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(tmp_path)}, clear=True), \
         patch.object(autostart.platform, "system", return_value="Linux"), \
         patch.object(autostart, "_systemctl", return_value=(False, "bus unavailable")):
        path = autostart.linux_unit_path()
        path.parent.mkdir(parents=True)
        path.write_text("existing service")
        assert not autostart.disable()["success"]
        assert path.exists()


def test_session_bridge_imports_only_whitelisted_variables():
    env = {"DISPLAY": ":77", "XDG_CURRENT_DESKTOP": "XFCE", "GROQ_API_KEY_1": "not-an-actual-key"}
    with patch.dict(os.environ, env, clear=True), \
         patch.object(autostart_session.shutil, "which", return_value="/usr/bin/systemctl"), \
         patch.object(autostart_session.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
        assert autostart_session.main() == 0
    first = run.call_args_list[0].args[0]
    assert first == ["/usr/bin/systemctl", "--user", "import-environment", "DISPLAY", "XDG_CURRENT_DESKTOP"]
    assert "GROQ_API_KEY_1" not in str(run.call_args_list)
    assert run.call_args_list[1].args[0][-2:] == ["start", "ultron.service"]


def test_session_bridge_does_not_start_after_failed_environment_import():
    with patch.dict(os.environ, {"DISPLAY": ":1"}, clear=True), \
         patch.object(autostart_session.shutil, "which", return_value="/bin/systemctl"), \
         patch.object(autostart_session.subprocess, "run", return_value=SimpleNamespace(returncode=1)) as run:
        assert autostart_session.main() == 1
    assert run.call_count == 1


def test_headless_bridge_never_launches_service():
    with patch.dict(os.environ, {}, clear=True), \
         patch.object(autostart_session.shutil, "which", return_value="/bin/systemctl"), \
         patch.object(autostart_session.subprocess, "run") as run:
        assert autostart_session.main() == 1
        run.assert_not_called()


def test_service_and_desktop_paths_escape_percent_and_reject_newlines():
    assert "100%%" in autostart._unit_quote("/home/a 100%/python")
    assert "100%%" in autostart._desktop_quote("/home/a 100%/python")
    for quote in (autostart._unit_quote, autostart._desktop_quote):
        with pytest.raises(ValueError):
            quote("/tmp/python\nExecStart=bad")


@pytest.mark.parametrize("step", [
    {"tool": "terminal_run", "args": {"command": "echo unsafe"}},
    {"tool": "pc_control", "args": {"action": "shutdown"}},
    {"tool": "manage_task", "args": {"action": "delete"}},
    {"tool": "file_write", "args": {}},
    {"tool": "routine", "args": {}},
    {"tool": "notify", "args": {}, "os": "linux"},
])
def test_unsafe_scheduled_steps_are_rejected(step):
    with pytest.raises(ValueError):
        automation.validate_steps([step])


def test_schedule_needs_timezone_and_valid_interval():
    with pytest.raises(ValueError, match="timezone"):
        automation.create("x", [{"tool": "system_metrics"}], "2026-01-01T00:00:00")
    with pytest.raises(ValueError, match="interval"):
        new_schedule(every=0)
    assert new_schedule()["enabled"] is False


def test_disabled_schedule_never_runs():
    new_schedule()
    with patch.object(ToolRegistry, "execute_tool", new_callable=AsyncMock) as execute:
        assert asyncio.run(automation.run_due_once()) is None
        execute.assert_not_called()


def test_real_status_tool_runs_once_and_persists_only_summary():
    schedule = new_schedule()
    automation.set_enabled(schedule["id"], True)
    result = asyncio.run(automation.run_due_once())
    assert result["status"] == "completed"
    assert result["completed"] == ["system_metrics"]
    assert asyncio.run(automation.run_due_once()) is None
    row = automation.history()[0]
    assert row["status"] == "completed"
    assert "cpu_percent" not in json.dumps(row)
    assert automation.schedules()[0]["state"] == "idle"


def test_skips_missed_intervals_and_keeps_one_active_claim():
    schedule = new_schedule(every=5)
    automation.set_enabled(schedule["id"], True)
    now = time.time()
    item = automation._claim(now)
    assert item is not None
    assert automation._claim(now) is None
    assert automation.schedules()[0]["next_run"] > now


def test_stale_run_is_disabled_and_never_replayed():
    schedule = new_schedule(every=5)
    automation.set_enabled(schedule["id"], True)
    now = time.time()
    assert automation._claim(now)
    assert automation._claim(now + automation.MAX_RUNTIME + 61) is None
    assert automation.history()[0]["status"] == "unknown_outcome"
    assert automation.schedules()[0]["enabled"] is False


def test_snapshot_tampering_is_rejected_even_for_safe_replacement():
    schedule = new_schedule()
    with get_db_connection() as conn:
        conn.execute("UPDATE automation_schedules SET steps=? WHERE id=?",
                     ('[{"tool":"notify","args":{"message":"changed"}}]', schedule["id"]))
        conn.commit()
    with pytest.raises(ValueError, match="changed"):
        automation.set_enabled(schedule["id"], True)


def test_schedule_can_be_paused_deleted_and_not_found_is_clear():
    schedule = new_schedule()
    automation.set_enabled(schedule["id"], True)
    automation.set_enabled(schedule["id"], False)
    assert asyncio.run(automation.run_due_once()) is None
    automation.delete(schedule["id"])
    assert automation.schedules() == []
    with pytest.raises(ValueError):
        automation.set_enabled(schedule["id"], True)


def test_failure_does_not_retry_or_start_next_step():
    schedule = new_schedule(steps=[{"tool": "system_metrics"}, {"tool": "notify"}])
    automation.set_enabled(schedule["id"], True)
    with patch.object(ToolRegistry, "execute_tool", new_callable=AsyncMock,
                      return_value={"success": False, "error": "private detail"}) as execute:
        event = asyncio.run(automation.run_due_once())
    assert event["status"] == "failed"
    assert execute.call_count == 1
    assert execute.call_args.kwargs["owner_approved"] is False
    assert execute.call_args.kwargs["max_retries"] == 0
    assert "private detail" not in json.dumps(automation.history())


def test_global_stop_prevents_remaining_schedule_steps():
    from backend.app.core import stop_signal

    schedule = new_schedule(steps=[{"tool": "system_metrics"}, {"tool": "notify"}])
    automation.set_enabled(schedule["id"], True)

    async def first(*args, **kwargs):
        stop_signal.request()
        return {"success": True}

    with patch.object(ToolRegistry, "execute_tool", side_effect=first) as execute:
        event = asyncio.run(automation.run_due_once())
    assert execute.call_count == 1
    assert event["status"] == "cancelled"


def test_scheduler_timeout_is_unknown_and_disables_future_runs():
    schedule = new_schedule(every=5)
    automation.set_enabled(schedule["id"], True)

    async def hang(*args, **kwargs):
        await asyncio.sleep(10)

    with patch.object(automation, "MAX_RUNTIME", 0.02), \
         patch.object(ToolRegistry, "execute_tool", side_effect=hang):
        event = asyncio.run(automation.run_due_once())
    assert event["status"] == "unknown_outcome"
    assert not automation.schedules()[0]["enabled"]


def test_cli_add_review_enable_history_disable_delete(tmp_path):
    path = tmp_path / "steps.json"
    path.write_text('[{"tool":"system_metrics"}]')
    runner = CliRunner()
    at = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)).isoformat()
    result = runner.invoke(main, ["automation", "add", "--name", "Status", "--at", at, "--steps-file", str(path)])
    assert result.exit_code == 0, result.output
    ident = json.loads(result.output)["id"]
    for command in ("list", "history"):
        assert runner.invoke(main, ["automation", command]).exit_code == 0
    for command in ("enable", "disable", "delete"):
        result = runner.invoke(main, ["automation", command, ident])
        assert result.exit_code == 0, result.output


@pytest.mark.skipif(os.name == "nt", reason="POSIX process-group cleanup")
def test_helper_timeout_kills_the_spawned_process(tmp_path):
    pid_file = tmp_path / "pid"
    script = "import os,time,pathlib; pathlib.Path(" + repr(str(pid_file)) + ").write_text(str(os.getpid())); time.sleep(30)"
    code, _, error = asyncio.run(pc_tools._run([sys.executable, "-c", script], timeout=0.3))
    assert code == 124
    assert "verify its outcome" in error
    assert pid_file.exists()
    import psutil

    assert not psutil.pid_exists(int(pid_file.read_text()))


@pytest.mark.skipif(os.name == "nt", reason="POSIX process-group cleanup")
def test_helper_cancellation_reaps_its_process(tmp_path):
    pid_file = tmp_path / "pid"
    script = "import os,time,pathlib; pathlib.Path(" + repr(str(pid_file)) + ").write_text(str(os.getpid())); time.sleep(30)"

    async def scenario():
        task = asyncio.create_task(pc_tools._run([sys.executable, "-c", script]))
        for _ in range(100):
            if pid_file.exists():
                break
            await asyncio.sleep(0.01)
        assert pid_file.exists()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    import psutil

    assert not psutil.pid_exists(int(pid_file.read_text()))


@pytest.mark.parametrize("error,expected", [("TimeoutError: Execution exceeded limit of 15s.", "unknown_outcome"),
                                          ("ExecutionCrash: unavailable", "failed")])
def test_recurring_failure_requires_owner_review(error, expected):
    item = new_schedule(every=1)
    automation.set_enabled(item["id"], True)
    with patch.object(ToolRegistry, "execute_tool", new_callable=AsyncMock,
                      return_value={"success": False, "error": error}):
        event = asyncio.run(automation.run_due_once())
    assert event["status"] == expected
    assert not automation.schedules()[0]["enabled"]
    assert automation.history()[0]["status"] == expected


def test_terminal_trust_never_expands_to_interpreter_or_other_directory(tmp_path):
    from backend.app.core import trust_rules

    store = tmp_path / "trust.json"
    first = {"command": "python report.py", "cwd": str(tmp_path / "project-a")}
    other_command = {**first, "command": "python erase.py"}
    other_folder = {**first, "cwd": str(tmp_path / "project-b")}
    with patch.object(trust_rules, "_store", return_value=store), \
         patch("backend.app.security.path_guard.check_path", return_value={"safe": True}):
        scope = trust_rules.scope_for("terminal_run", first)
        trust_rules.allow(scope)
        assert trust_rules.allows("terminal_run", first)
        assert trust_rules.allows("terminal_run", other_command) is None
        assert trust_rules.allows("terminal_run", other_folder) is None
        assert trust_rules.scope_for("terminal_run", {"command": "python report.py"}) is None
        with pytest.raises(ValueError):
            trust_rules.allow({"tool_id": "terminal_run", "kind": "command", "value": "python"})
        with pytest.raises(ValueError):
            trust_rules.allow({"tool_id": "terminal_run", "kind": "folder", "value": str(tmp_path)})
        store.write_text(json.dumps({"rules": [{"id": "legacy", "tool_id": "terminal_run",
                                                "kind": "command", "value": "python"}]}))
        assert trust_rules.allows("terminal_run", first) is None


def test_fresh_xfce_routines_prefer_native_tools_but_preserve_owner_yaml(tmp_path):
    from backend.app.tools.routine_tool import load_routines

    path = tmp_path / "routines.yaml"
    with patch("backend.app.linux_desktop.is_xfce", return_value=True):
        load_routines(path)
        generated = path.read_text()
        assert "xfce4-terminal --working-directory=." in generated
        assert "xfconf-query -c xfce4-notifyd" in generated
        assert "gsettings set org.gnome.desktop.notifications" not in generated
        custom = "my routine:\n  - tool: system_metrics\n"
        path.write_text(custom)
        load_routines(path)
        assert path.read_text() == custom
