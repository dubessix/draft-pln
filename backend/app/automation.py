"""Opt-in, persisted, bounded automation for local read/status/notification routines.

No LLM, shell, installation, file mutation, publishing or external account action
is authorized by this scheduler. Owners create/enable frozen step snapshots via
CLI; editing routines.yaml later does not alter an existing schedule.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import json
import math
import time
import uuid
from typing import Any

from backend.app.database.db import get_db_connection

MAX_STEPS = 10
MAX_RUNTIME = 120
MAX_SCHEDULES = 100
POLL_SECONDS = 30
SAFE_ACTIONS = {
    "system_metrics": None,
    "notify": None,
    "pc_control": "status",
    "manage_task": "list",
    "manage_reminder": "list",
    "manage_calendar": "list",
}


def _schema(conn) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS automation_schedules (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, steps TEXT NOT NULL,
            steps_sha256 TEXT NOT NULL, next_run REAL NOT NULL, interval_seconds INTEGER,
            enabled INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL DEFAULT 'idle',
            cancel_requested INTEGER NOT NULL DEFAULT 0, run_id TEXT, started REAL,
            created REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS automation_runs (
            id TEXT PRIMARY KEY, schedule_id TEXT NOT NULL, started REAL NOT NULL,
            ended REAL, status TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '{}'
        );
    """)


def validate_steps(steps: Any) -> list[dict]:
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError(f"A schedule needs 1 to {MAX_STEPS} steps.")
    normalized = []
    for step in steps:
        if not isinstance(step, dict) or set(step) - {"tool", "args", "say"}:
            raise ValueError("Each scheduled step accepts only tool, args and say.")
        tool = step.get("tool")
        args = step.get("args", {})
        if not isinstance(tool, str) or tool not in SAFE_ACTIONS or not isinstance(args, dict):
            raise ValueError("Scheduled automation permits only local status/list/notification tools.")
        expected = SAFE_ACTIONS[tool]
        if expected is not None and args.get("action") != expected:
            raise ValueError(f"Scheduled {tool} permits action={expected} only.")
        if tool == "pc_control" and set(args) - {"action"}:
            raise ValueError("Scheduled PC status accepts no extra arguments.")
        label = str(step.get("say") or tool)[:80]
        normalized.append({"tool": tool, "args": args, "say": label})
    encoded = json.dumps(normalized, sort_keys=True, allow_nan=False)
    if len(encoded.encode()) > 32768:
        raise ValueError("Scheduled steps exceed 32 KB.")
    return normalized


def _snapshot(steps: Any) -> tuple[str, str]:
    encoded = json.dumps(validate_steps(steps), sort_keys=True, separators=(",", ":"), allow_nan=False)
    return encoded, hashlib.sha256(encoded.encode()).hexdigest()


def create(name: str, steps: list[dict], at: str, every_minutes: int | None = None) -> dict:
    if not isinstance(name, str) or not name.strip() or len(name) > 80:
        raise ValueError("Choose a schedule name of 1 to 80 characters.")
    moment = dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("Schedule time must include an explicit timezone offset.")
    timestamp = moment.timestamp()
    if not math.isfinite(timestamp):
        raise ValueError("Invalid schedule time.")
    if every_minutes is not None and (isinstance(every_minutes, bool) or not isinstance(every_minutes, int)
                                      or not 1 <= every_minutes <= 525600):
        raise ValueError("Repeat interval must be 1 to 525600 minutes.")
    encoded, digest = _snapshot(steps)
    ident = uuid.uuid4().hex[:12]
    with get_db_connection() as conn:
        _schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT COUNT(*) FROM automation_schedules").fetchone()[0] >= MAX_SCHEDULES:
            raise ValueError("Schedule limit reached; delete an unused schedule first.")
        conn.execute("""INSERT INTO automation_schedules
            (id,name,steps,steps_sha256,next_run,interval_seconds,created) VALUES (?,?,?,?,?,?,?)""",
                     (ident, name.strip(), encoded, digest, timestamp,
                      every_minutes * 60 if every_minutes else None, time.time()))
        conn.commit()
    return {"id": ident, "name": name.strip(), "enabled": False, "next_run": timestamp,
            "note": "Created disabled. Review the snapshot, then explicitly enable this schedule."}


def schedules() -> list[dict]:
    with get_db_connection() as conn:
        _schema(conn)
        rows = conn.execute("SELECT * FROM automation_schedules ORDER BY created DESC LIMIT ?", (MAX_SCHEDULES,)).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        item["steps"] = json.loads(item["steps"])
        item["enabled"] = bool(item["enabled"])
        items.append(item)
    return items


def set_enabled(ident: str, enabled: bool) -> None:
    with get_db_connection() as conn:
        _schema(conn)
        row = conn.execute("SELECT * FROM automation_schedules WHERE id=?", (ident,)).fetchone()
        if row is None:
            raise ValueError("Schedule not found.")
        if enabled:
            encoded, digest = _snapshot(json.loads(row["steps"]))
            if encoded != row["steps"] or digest != row["steps_sha256"]:
                raise ValueError("Schedule snapshot changed; create and review it again.")
            if row["state"] == "running":
                raise ValueError("Schedule is still running; inspect its current run first.")
        conn.execute("UPDATE automation_schedules SET enabled=?, cancel_requested=? WHERE id=?",
                     (int(enabled), int(not enabled), ident))
        conn.commit()


def delete(ident: str) -> None:
    with get_db_connection() as conn:
        _schema(conn)
        row = conn.execute("SELECT state FROM automation_schedules WHERE id=?", (ident,)).fetchone()
        if row is None:
            raise ValueError("Schedule not found.")
        if row["state"] == "running":
            raise ValueError("Disable the running schedule and wait for cancellation before deleting it.")
        conn.execute("DELETE FROM automation_schedules WHERE id=?", (ident,))
        conn.commit()


def history(limit: int = 20) -> list[dict]:
    with get_db_connection() as conn:
        _schema(conn)
        rows = conn.execute("SELECT * FROM automation_runs ORDER BY started DESC LIMIT ?",
                            (max(1, min(int(limit), 100)),)).fetchall()
    return [{**dict(row), "summary": json.loads(row["summary"])} for row in rows]


def _claim(now: float) -> dict | None:
    with get_db_connection() as conn:
        _schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        # Expired work is never silently replayed after a crash or restart.
        stale = conn.execute("SELECT run_id FROM automation_schedules WHERE state='running' AND started<?",
                             (now - MAX_RUNTIME - 60,)).fetchall()
        for row in stale:
            conn.execute("UPDATE automation_runs SET status='unknown_outcome',ended=? WHERE id=? AND status='running'",
                         (now, row["run_id"]))
            conn.execute("UPDATE automation_schedules SET state='idle',enabled=0,cancel_requested=1 WHERE run_id=?",
                         (row["run_id"],))
        row = conn.execute("""SELECT * FROM automation_schedules WHERE enabled=1
            AND state='idle' AND next_run<=? ORDER BY next_run LIMIT 1""", (now,)).fetchone()
        if row is None:
            conn.commit()
            return None
        item = dict(row)
        run_id = uuid.uuid4().hex
        interval = item["interval_seconds"]
        # Skip missed repetitions after sleep: execute once, not a catch-up burst.
        next_run = item["next_run"]
        if interval:
            next_run += (int((now - next_run) // interval) + 1) * interval
        conn.execute("""UPDATE automation_schedules SET state='running',cancel_requested=0,
            started=?,run_id=?,next_run=?,enabled=? WHERE id=?""",
                     (now, run_id, next_run, int(bool(interval)), item["id"]))
        conn.execute("INSERT INTO automation_runs(id,schedule_id,started,status) VALUES(?,?,?,'running')",
                     (run_id, item["id"], now))
        conn.commit()
        return {**item, "run_id": run_id}


def _cancelled(ident: str) -> bool:
    with get_db_connection() as conn:
        row = conn.execute("SELECT cancel_requested FROM automation_schedules WHERE id=?", (ident,)).fetchone()
        return row is None or bool(row[0])


def _finish(item: dict, status: str, summary: dict) -> None:
    with get_db_connection() as conn:
        conn.execute("UPDATE automation_runs SET status=?,ended=?,summary=? WHERE id=? AND status='running'",
                     (status, time.time(), json.dumps(summary), item["run_id"]))
        conn.execute("UPDATE automation_schedules SET state='idle' WHERE id=? AND run_id=?",
                     (item["id"], item["run_id"]))
        # Bounded audit retention; never remove an active run.
        conn.execute("""DELETE FROM automation_runs WHERE status!='running' AND id NOT IN
            (SELECT id FROM automation_runs ORDER BY started DESC LIMIT 500)""")
        conn.commit()


async def run_due_once(now: float | None = None) -> dict | None:
    from backend.app.core import stop_signal
    from backend.app.tools.tool_registry import ToolRegistry

    item = await asyncio.to_thread(_claim, time.time() if now is None else now)
    if item is None:
        return None
    stop_signal.begin()
    summary: dict[str, Any] = {"completed": [], "failed": [], "schedule_id": item["id"]}
    status = "failed"
    try:
        encoded, digest = _snapshot(json.loads(item["steps"]))
        if encoded != item["steps"] or digest != item["steps_sha256"]:
            raise ValueError("Schedule snapshot integrity check failed.")
        registry = ToolRegistry()
        async def execute_steps():
            nonlocal status
            for step in json.loads(encoded):
                if stop_signal.requested() or await asyncio.to_thread(_cancelled, item["id"]):
                    status = "cancelled"
                    break
                tool = registry.get_tool(step["tool"])
                if tool is None or tool.permission_for_arguments(step["args"]) >= 2:
                    raise ValueError("Scheduled action now requires interactive approval.")
                result = await registry.execute_tool(step["tool"], step["args"],
                                                     session_id="automation-" + item["run_id"],
                                                     owner_approved=False, max_retries=0, timeout=15)
                if result.get("success"):
                    summary["completed"].append(step["say"])
                else:
                    # No raw tool payloads/private data are persisted in the scheduler log.
                    summary["failed"].append(step["say"])
                    timed_out = str(result.get("error") or "").startswith("TimeoutError:")
                    status = "unknown_outcome" if timed_out else ("partial" if summary["completed"] else "failed")
                    await asyncio.to_thread(set_enabled, item["id"], False)
                    break
            else:
                status = "completed"

        await asyncio.wait_for(execute_steps(), timeout=MAX_RUNTIME)
    except asyncio.CancelledError:
        status = "cancelled"
        raise
    except asyncio.TimeoutError:
        status = "unknown_outcome"
        summary["reason"] = "Runtime budget exceeded; inspect before re-enabling."
        await asyncio.to_thread(set_enabled, item["id"], False)
    except Exception as exc:
        summary["reason"] = type(exc).__name__ + ": schedule stopped; inspect its snapshot and tool availability."
        await asyncio.to_thread(set_enabled, item["id"], False)
    finally:
        await asyncio.to_thread(_finish, item, status, summary)
    return {"type": "automation_run", "status": status, **summary}
