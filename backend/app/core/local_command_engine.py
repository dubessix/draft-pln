"""
Ultron Local Command Engine (V2.1)

A deterministic, offline fast-path that runs BEFORE the LLM when no provider
key is configured. High-frequency owner commands (system status, time, math,
notes, reminders, tasks, open apps, help) are executed through the REAL
ToolRegistry — same security levels, same audit trail, same approval flow —
so Ultron stays a genuinely useful assistant with zero API keys.

Honesty contract (mirrors the project's truthfulness rules):
- Route metadata reports provider "local_command"; the UI never mistakes it
  for a cloud AI answer.
- Every reply is derived from real tool data or the machine clock. A failed
  tool produces an honest failure line, never a fabricated result.
- Anything the engine cannot match deterministically falls through to the
  explicit offline message instead of guessing.
"""

import ast
import datetime
import re
from typing import Any, Dict, Optional, Tuple

from backend.app.tools.tool_registry import ToolRegistry


_LOCAL_ROUTE: Dict[str, Any] = {
    "provider": "local_command",
    "model": None,
    "cached": False,
    "offline": True,
}

# Providers checked in the router's normal order.
_PROVIDERS = ("groq", "gemini", "nvidia")


def any_provider_configured(router: Any) -> bool:
    """True when at least one real LLM key exists (then the AI brain handles turns)."""
    key_manager = getattr(router, "key_manager", None)
    if key_manager is None:
        return True  # unknown router shape: never hijack the normal path
    return any(key_manager.has_real_key(provider) for provider in _PROVIDERS)


class _MathSyntax(SyntaxError):
    pass


def _safe_math(expression: str) -> Optional[float]:
    """Evaluate a strictly arithmetic expression. No names, no calls, no attributes."""
    allowed_binops = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)
    allowed_unary = (ast.UAdd, ast.USub)

    def visit(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and isinstance(node.op, allowed_binops):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise _MathSyntax("exponent too large")
            return {
                ast.Add: lambda a, b: a + b,
                ast.Sub: lambda a, b: a - b,
                ast.Mult: lambda a, b: a * b,
                ast.Div: lambda a, b: a / b,
                ast.FloorDiv: lambda a, b: a // b,
                ast.Mod: lambda a, b: a % b,
                ast.Pow: lambda a, b: a ** b,
            }[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, allowed_unary):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        raise _MathSyntax("unsupported element")

    tree = ast.parse(expression, mode="eval")
    return visit(tree)


def _fmt_number(value: float) -> str:
    if value == int(value) and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.6g}"


_TIME_WORDS = (
    r"(?:\d+\s*(?:seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d)"
    r"|\d{1,2}:\d{2}(?:\s*[ap]\.?m\.?)?"
    r"|\d{1,2}\s*[ap]\.?m\.?"
    r"|(?:today|tomorrow|tonight|monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
    r"(?:\s+at\s+\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?)?)"
)


def _tail(original: str, matched_group: str) -> str:
    """Recover the original-case suffix of `original` for a group matched on the
    lowered copy. Lengths can diverge on rare Unicode folds; fall back safely."""
    original = original.strip().rstrip("?.!")
    if len(original) >= len(matched_group):
        candidate = original[len(original) - len(matched_group):]
        if candidate.lower() == matched_group:
            return candidate
    return matched_group


def _match_system_status(text: str) -> Optional[dict]:
    lowered = text.strip().lower().rstrip("?.!")
    metric_words = {
        "cpu": "cpu",
        "processor": "cpu",
        "ram": "ram",
        "memory": "ram",
        "disk": "disk",
        "storage": "disk",
        "battery": "battery",
        "temperature": "temperature",
        "temp": "temperature",
        "uptime": "uptime",
        "network": "network",
        "internet": "network",
    }
    status_trigger = (
        "status", "usage", "how much", "level", "health", "report",
        "state", "load", "using", "consumption",
    )
    action_words = (
        "boost", "clean", "free up", "kill", "reduce", "lower", "format",
        "wipe", "erase", "delete", "destroy", "shred", "clear", "optimise", "optimize",
    )
    words = lowered.split()
    metrics = [canonical for word, canonical in metric_words.items() if f" {word} " in f" {lowered} "]
    asked_status = any(trigger in lowered for trigger in status_trigger)
    if lowered in {"system status", "pc status", "system health", "system report", "status"}:
        return {"tool_id": "system_metrics", "arguments": {}, "focus": []}
    if not (metrics and (asked_status or len(words) <= 6)):
        return None
    if any(word in lowered for word in action_words):
        return None  # an action request, not a status question
    return {"tool_id": "system_metrics", "arguments": {}, "focus": list(dict.fromkeys(metrics))}


def _match_time_date(text: str) -> Optional[str]:
    lowered = text.strip().lower().rstrip("?.!")
    if lowered in {"time", "what time is it", "what's the time", "current time", "tell me the time", "the time"}:
        return "time"
    if lowered in {
        "date", "what's the date", "what is the date", "what day is it", "what day is it today",
        "today's date", "which day is it", "what is today", "today",
    }:
        return "date"
    return None


_MATH_TRIGGER = re.compile(
    r"^(?:calculate|compute|solve|what(?:'s| is)|whats)\s+(.+)$",
    re.IGNORECASE,
)
_MATH_BODY = re.compile(r"^[\d\s+\-*/().%^]+$")
_SQRT_BODY = re.compile(r"^[\d\s+\-*/().%^sqrt]+$")


def _match_math(text: str) -> Optional[Tuple[str, str]]:
    lowered = text.strip()
    match = _MATH_TRIGGER.match(lowered.rstrip("?.!"))
    if not match:
        return None
    body = match.group(1).strip()
    body = body.replace("^", "**")
    body = re.sub(r"[,](?=\d{3}\b)", "", body)  # strip thousand separators
    # "15% of 200" -> percentage
    percent = re.fullmatch(r"([\d.]+)\s*%\s*of\s*([\d.]+)", body)
    if percent:
        value = float(percent.group(1)) / 100.0 * float(percent.group(2))
        return ("percent", _fmt_number(value))
    body = body.replace("x", "*").replace("×", "*").replace("÷", "/")
    if not (any(op in body for op in "+-*/%") or "**" in body):
        return None
    if not _MATH_BODY.fullmatch(body) and not _SQRT_BODY.fullmatch(body):
        return None
    return ("expression", body)


_APP_LAUNCHERS = {
    "calculator": ("open_calculator", {}),
    "chrome": ("open_chrome", {}),
    "browser": ("open_chrome", {}),
    "google chrome": ("open_chrome", {}),
    "vscode": ("open_vscode", {}),
    "vs code": ("open_vscode", {}),
    "code": ("open_vscode", {}),
    "visual studio code": ("open_vscode", {}),
    "spotify": ("open_spotify", {}),
}

_URL_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?[a-z0-9\-]+(?:\.[a-z]{2,})+(?:/\S*)?$",
    re.IGNORECASE,
)


def _match_open(text: str) -> Optional[dict]:
    match = re.fullmatch(r"(?:please\s+)?open\s+(?:the\s+|my\s+)?([a-z0-9 .:/\-]+)", text.strip().lower())
    if not match:
        return None
    target = match.group(1).strip().rstrip(".")
    if target in _APP_LAUNCHERS:
        tool_id, arguments = _APP_LAUNCHERS[target]
        return {"tool_id": tool_id, "arguments": arguments}
    if _URL_RE.fullmatch(target) and " " not in target:
        return {"tool_id": "open_url", "arguments": {"url": target if "//" in target else f"https://{target}"}}
    return None  # folders/documents stay with the AI brain (path resolution)


def _match_reminder(text: str) -> Optional[dict]:
    lowered = text.strip().lower().rstrip("?.!")
    # create: remind me in 20 minutes to drink water / remind me at 6 pm to call
    create = re.fullmatch(
        rf"remind me\s+(?:in|after)\s+({_TIME_WORDS})\s+(?:to|about|that)\s+(.+)", lowered
    ) or re.fullmatch(rf"remind me\s+(?:at\s+)({_TIME_WORDS})\s+(?:to|about|that)\s+(.+)", lowered)
    if create:
        return {
            "tool_id": "manage_reminder",
            "arguments": {
                "action": "create",
                "type": "reminder",
                "title": _tail(text, create.group(2).strip()),
                "target_time": create.group(1).strip(),
            },
        }
    # create without time: honest fallback — never invent a deadline
    vague = re.fullmatch(r"remind me\s+(?:to|about|that)\s+(.+)", lowered)
    if vague:
        return {"error_reply": "When should that remind you, Sir? Try: 'remind me in 20 minutes to drink water'."}
    # list / dismiss
    if re.fullmatch(r"(?:show|list|what are|any)(?: my)? reminders?(?: now| today)?", lowered):
        return {"tool_id": "manage_reminder", "arguments": {"action": "list"}}
    delete = re.fullmatch(r"(?:dismiss|delete|cancel|remove)\s+(?:the\s+)?reminder\s+(?:about\s+|to\s+|for\s+)?(.+)", lowered)
    if delete:
        return {
            "tool_id": "manage_reminder",
            "arguments": {"action": "delete", "reminder_id": _tail(text, delete.group(1).strip())},
        }
    return None


def _match_task(text: str) -> Optional[dict]:
    lowered = text.strip().lower().rstrip("?.!")
    add = re.fullmatch(r"(?:add|create|make|new)\s+(?:a\s+)?task[:\s]+(.+)", lowered)
    if add:
        return {
            "tool_id": "manage_task",
            "arguments": {"action": "create", "title": _tail(text, add.group(1).strip())},
        }
    if re.fullmatch(r"(?:show|list|what are)(?: my)? tasks?(?: now| today)?", lowered):
        return {"tool_id": "manage_task", "arguments": {"action": "list"}}
    done = re.fullmatch(r"(?:mark\s+)?(?:task\s+)?(.+?)\s+as\s+(done|complete|completed|in progress|todo)", lowered)
    if done and done.group(1) not in {"it", "this"}:
        status_map = {"done": "done", "complete": "done", "completed": "done",
                      "in progress": "in_progress", "todo": "todo"}
        return {
            "tool_id": "manage_task",
            "arguments": {
                "action": "update_status",
                "task_id": _tail(text, done.group(1).strip()),
                "status": status_map[done.group(2)],
            },
        }
    return None


def _match_note(text: str) -> Optional[dict]:
    lowered = text.strip().lower().rstrip("?.!")
    create = re.fullmatch(r"(?:make|take|note|write)\s+(?:a\s+)?note(?:\s+down)?(?:\s+(?:that|about|:))?\s+(.+)", lowered)
    if not create:
        create = re.fullmatch(r"note\s+(?:down\s+)?(?:that\s+)?(.+)", lowered)
    if create:
        body = _tail(text, create.group(1).strip())
        return {
            "tool_id": "manage_note",
            "arguments": {"action": "create", "content": body},
        }
    if re.fullmatch(r"(?:show|list|what are|any)(?: my)? notes?", lowered):
        return {"tool_id": "manage_note", "arguments": {"action": "list"}}
    search = re.fullmatch(r"(?:find|search)(?: my)? notes?(?: for| about| with)?\s+(.+)", lowered)
    if search:
        return {"tool_id": "manage_note", "arguments": {"action": "search", "query": _tail(text, search.group(1).strip())}}
    return None


def _match_memory(text: str) -> Optional[dict]:
    """Cycle 1 PH 1.2: 'remember that ...' by voice -> real memory, offline.

    Safety: only remember / list / search are matched here. Forgetting and
    correcting saved memories keep their explicit confirmation flow through the
    chat path and are never triggered by one spoken sentence.
    """
    lowered = text.strip().lower().rstrip("?.!")
    # The lookahead blocks a dangling "that/this/it" so "remember that" alone
    # never saves a meaningless memory.
    remember = re.fullmatch(r"(?:please\s+)?remember(?:\s+that)?\s+(?!that\b|this\b|it\b)(.+)", lowered)
    if remember:
        body = _tail(text, remember.group(1).strip())
        if body:
            return {"tool_id": "manage_memory", "arguments": {"action": "remember", "content": body}}
    never = re.fullmatch(r"(?:don't|dont|do not|never)\s+forget\s+(?:that\s+)?(?!that\b|this\b|it\b)(.+)", lowered)
    if never:
        body = _tail(text, never.group(1).strip())
        if body:
            return {"tool_id": "manage_memory", "arguments": {"action": "remember", "content": body}}
    recall = re.fullmatch(r"(?:what|show)(?:\s+do\s+you)?\s+remember(?:\s+about\s+(.+))?", lowered)
    if recall:
        if recall.group(1):
            topic = _tail(text, recall.group(1).strip())
            if topic:
                return {"tool_id": "manage_memory", "arguments": {"action": "search", "content": topic}}
        return {"tool_id": "manage_memory", "arguments": {"action": "list"}}
    return None


def _match_routine(text: str) -> Optional[dict]:
    """Cycle 5 PH 5.1: routines onboarding by voice — list first, then run.

    Listing is safe and self-explaining (the reply carries the one-line
    permission rule). Running needs the owner's explicit verb ("run/start")."""
    lowered = text.strip().lower().rstrip("?.!")
    # Running needs the owner's explicit verb AND the explicit word "routine":
    # "run rm junk.txt" is a terminal ask, never a routine name. Anything the
    # engine cannot pin down deterministically belongs to the brain.
    run = re.fullmatch(r"(?:run|start|activate)\s+(?:the\s+)?(.+?)\s+routine", lowered)
    if run:
        name = _tail(text, run.group(1).strip())
        if name:
            return {"tool_id": "routine", "arguments": {"action": "run", "name": name}}
    if re.fullmatch(r"(?:show |list |what are |which )?(?:my |the )?routines?", lowered) \
            or lowered in {"show routines", "list routines", "what routines do i have",
                           "what can routines do", "how do routines work"}:
        return {"tool_id": "routine", "arguments": {"action": "list"}}
    return None


def _match_clipboard(text: str) -> Optional[dict]:
    lowered = text.strip().lower()
    write = re.fullmatch(r"(?:copy|put)\s+(.+?)\s+to\s+(?:the\s+|my\s+)?clipboard", lowered.rstrip("?.!"))
    if write:
        return {"tool_id": "clipboard", "arguments": {"action": "write", "text": _tail(text, write.group(1))}}
    if lowered.rstrip("?.!") in {"what did i copy", "read my clipboard", "what's on my clipboard", "whats on my clipboard"}:
        return {"tool_id": "clipboard", "arguments": {"action": "read"}}
    return None


def _match_notify(text: str) -> Optional[dict]:
    lowered = text.strip().lower().rstrip("?.!")
    notify = re.fullmatch(r"(?:notify me|send (?:me )?a? ?notification)(?:\s+(?:that|about))?\s+(.+)", lowered)
    if notify:
        return {
            "tool_id": "notify",
            "arguments": {"message": _tail(text, notify.group(1).strip()).capitalize(), "title": "Ultron"},
        }
    return None


def _match_help(text: str) -> bool:
    lowered = text.strip().lower().rstrip("?.!")
    return lowered in {
        "help", "what can you do", "what can you do offline", "commands", "offline commands",
        "what do you work without keys", "capabilities", "what are your commands",
    }


def _match_day_review(text: str) -> Optional[dict]:
    """Dev Power D4: 'what did I do today' — a REAL day review, offline.

    Sources: the undo journal (real machine actions recorded today) and today's
    real git commits. Honest quiet-day answer when both are empty."""
    lowered = text.strip().lower().rstrip("?.!")
    if lowered not in {
        "what did i do today", "what did i do", "what have i done today",
        "day review", "show my day", "recap my day", "whats my day review",
        "what did i do so far today",
    }:
        return None
    return {"reply": _day_review_reply()}


def _day_review_reply() -> str:
    import subprocess
    from pathlib import Path

    from backend.app.core import action_journal

    now = datetime.datetime.now()
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    actions = [
        entry for entry in action_journal.recent(50)
        if isinstance(entry.get("at"), (int, float)) and entry["at"] >= midnight.timestamp()
    ]
    commits: list[str] = []
    try:
        root = Path(__file__).resolve().parents[2]
        out = subprocess.run(
            ["git", "-C", str(root), "log", "--oneline", f"--since={midnight.isoformat()}"],
            capture_output=True, text=True, timeout=5,
        )
        if out.returncode == 0:
            commits = [line.strip() for line in out.stdout.splitlines() if line.strip()]
    except Exception:
        commits = []

    if not actions and not commits:
        return ("A quiet day so far, Sir — no machine actions and no commits "
                "since midnight. Give me something and we will make it count.")
    parts = []
    if actions:
        parts.append(f"{len(actions)} machine action{'' if len(actions) == 1 else 's'} — latest: {actions[0].get('summary', '')}")
    if commits:
        parts.append(f"{len(commits)} commit{'' if len(commits) == 1 else 's'} today — last one: {commits[0]}")
    return "Today, Sir: " + "; ".join(parts) + "."


def match_local_command(text: str) -> Optional[dict]:
    """Return a deterministic command plan, or None when the turn needs the AI brain."""
    if not text or len(text) > 300:
        return None
    plan: Optional[dict] = None
    for matcher in (_match_time_date_probe,):
        plan = matcher(text)
        if plan:
            break
    if plan:
        return plan
    for matcher in (
        _match_system_status,
        _match_reminder,
        _match_task,
        _match_note,
        _match_memory,
        _match_routine,
        _match_day_review,
        _match_clipboard,
        _match_notify,
        _match_open,
    ):
        plan = matcher(text)
        if plan:
            break
    if plan:
        return plan
    if _match_help(text):
        return {"reply": _HELP_TEXT}
    math = _match_math(text)
    if math:
        kind, body = math
        if kind == "percent":
            return {"reply": f"That comes to {body}, Sir."}
        try:
            return {"reply": f"That comes to {_fmt_number(_safe_math(body))}, Sir."}
        except (_MathSyntax, ZeroDivisionError, SyntaxError, ValueError, OverflowError):
            return {"error_reply": "That expression is beyond my safe arithmetic, Sir."}
    time_or_date = _match_time_date(text)
    if time_or_date:
        return {"reply": _clock_reply(time_or_date)}
    return None


def _match_time_date_probe(text: str) -> Optional[dict]:
    kind = _match_time_date(text)
    if kind:
        return {"reply": _clock_reply(kind)}
    return None


def _clock_reply(kind: str) -> str:
    now = datetime.datetime.now()
    if kind == "time":
        return f"It is {now.strftime('%I:%M %p').lstrip('0')}, Sir."
    return f"Today is {now.strftime('%A, %d %B %Y')}, Sir."


_HELP_TEXT = (
    "Offline, Sir, I can still run real commands: system status (\"CPU status\", \"system status\"), "
    "time and date, arithmetic (\"calculate 45*12\"), notes (\"note down ...\", \"show my notes\"), "
    "reminders (\"remind me in 20 minutes to ...\", \"show reminders\"), tasks (\"add task ...\", \"show tasks\"), "
    "clipboard copy and read, desktop notifications, and opening Calculator, Chrome, VS Code or Spotify "
    "or a website. Give me a Groq or Gemini key in .env and the full brain wakes up: research, coding, "
    "file work, weather, memory and everything else."
)


def _format_metrics(data: Dict[str, Any], focus: list) -> str:
    parts = []
    wanted = focus or ["cpu", "ram", "disk", "battery", "uptime"]

    def has(key: str) -> bool:
        return key in data and data.get(key) is not None

    for metric in wanted:
        if metric == "cpu" and has("cpu"):
            parts.append(f"CPU at {data['cpu']}")
        elif metric == "ram" and has("ram"):
            parts.append(f"RAM at {data['ram']}")
        elif metric == "disk" and has("disk"):
            parts.append(f"disk {data['disk']}")
        elif metric == "battery" and has("battery_display"):
            parts.append(f"battery: {data['battery_display']}")
        elif metric == "temperature" and has("temperature_display"):
            parts.append(f"temperature: {data['temperature_display']}")
        elif metric == "uptime" and has("uptime_seconds"):
            seconds = int(data["uptime_seconds"])
            days, rem = divmod(seconds, 86400)
            hours, rem2 = divmod(rem, 3600)
            minutes = rem2 // 60
            span = (f"{days}d " if days else "") + (f"{hours}h " if hours else "") + f"{minutes}m"
            parts.append(f"up {span.strip()}")
        elif metric == "network" and has("network_display"):
            parts.append(str(data["network_display"]))
    if not parts:
        return "That reading is unavailable on this machine right now, Sir."
    return ", ".join(parts) + ", Sir."


def _format_reminders(data: Dict[str, Any]) -> str:
    items = data.get("reminders") or data.get("items") or []
    if not items:
        return "No pending reminders, Sir."
    lines = []
    for item in items[:10]:
        title = item.get("title") or item.get("text") or "reminder"
        when = item.get("local_time") or item.get("target_time") or item.get("time") or ""
        lines.append(f"- {title} ({when})" if when else f"- {title}")
    return "Pending reminders, Sir:\n" + "\n".join(lines)


def _format_tasks(data: Dict[str, Any]) -> str:
    items = data.get("tasks") or []
    if not items:
        return "No tasks on the board, Sir."
    lines = []
    for item in items[:12]:
        title = item.get("title") or "task"
        status = item.get("status") or "todo"
        due = item.get("due_date") or ""
        lines.append(f"- [{status}] {title}" + (f" (due {due})" if due else ""))
    return "Current tasks, Sir:\n" + "\n".join(lines)


def _format_notes(data: Dict[str, Any]) -> str:
    message = data.get("message")
    notes = data.get("notes") or []
    if not notes:
        return str(message or "No notes yet, Sir.")
    lines = [f"- {note.get('title', '')}" for note in notes[:12]]
    return str(message) + "\n" + "\n".join(lines)


def _format_memories(data: Dict[str, Any]) -> str:
    """Cycle 1 PH 1.2: spoken recap of what he asked her to remember."""
    rows = []
    for key in ("memories", "results", "hits"):
        if isinstance(data.get(key), list):
            rows = data[key]
            break
    lines = []
    for row in rows[:3]:
        text = str(row.get("content") or row.get("text") or "").strip()
        if text:
            lines.append(text[:100])
    if not lines:
        return "Nothing saved under that yet, Sir."
    return "Here is what I remember, Sir: " + "; ".join(lines) + "."


def _format_tool_reply(tool_id: str, result: Dict[str, Any], plan: Dict[str, Any]) -> str:
    data = result.get("data") or {}
    if result.get("success"):
        if tool_id == "system_metrics":
            return _format_metrics(data, plan.get("focus") or [])
        if tool_id == "manage_reminder":
            action = (plan.get("arguments") or {}).get("action")
            if action in {"list"}:
                return _format_reminders(data)
            return str(data.get("message") or "Done, Sir.")
        if tool_id == "manage_task":
            action = (plan.get("arguments") or {}).get("action")
            if action == "list":
                return _format_tasks(data)
            return str(data.get("message") or "Done, Sir.")
        if tool_id == "manage_note":
            action = (plan.get("arguments") or {}).get("action")
            if action in {"list", "search"}:
                return _format_notes(data)
            return str(data.get("message") or "Done, Sir.")
        if tool_id == "routine":
            # PH 5.1: listing routines IS the onboarding — one look, one rule.
            names = data.get("routines") if isinstance(data.get("routines"), dict) else {}
            if names:
                listing = ", ".join(f"{name} ({count} step{'s' if count != 1 else ''})"
                                    for name, count in list(names.items())[:5])
                return (f"Your routines, Sir: {listing}. Say a name and I run it, "
                        "step by step — anything risky always waits for your yes first.")
            return ("No routines saved yet, Sir. They live in routines.yaml — each step is "
                    "one of my tools. Say the name and I run it; anything risky waits for your yes.")
        if tool_id == "manage_memory":
            action = (plan.get("arguments") or {}).get("action")
            if action == "remember":
                message = str(data.get("message") or "")
                if "already" in message.lower():
                    return "That one is already safe with me, Sir."
                return "Kept safely, Sir. I will not forget."
            if action in {"list", "search"}:
                return _format_memories(data)
        if tool_id == "clipboard":
            if (plan.get("arguments") or {}).get("action") == "read":
                text_value = data.get("text") or data.get("content") or ""
                return f"Your clipboard says, Sir: {text_value}" if text_value else "The clipboard is empty, Sir."
            return "Copied to your clipboard, Sir."
        if tool_id == "notify":
            return "The notification is on your screen, Sir."
        message = data.get("message")
        if isinstance(message, str) and message.strip():
            return message
        return "Done, Sir."
    error = str(result.get("error") or "That did not go through.")
    return f"That did not work, Sir: {error}"


async def try_local_command(
    user_prompt: str,
    session_id: str,
    project_id: str = "personal",
    registry: Optional[ToolRegistry] = None,
) -> Optional[Dict[str, Any]]:
    """Execute a deterministic offline command.

    Returns None when the prompt is not a deterministic command (the caller
    then shows the honest offline message). Returns a dict with:
    - content: the spoken reply (real data or an honest failure line)
    - tool_id / tool_result: what actually ran (for audit + UI)
    - error_reply: True when the reply explains how to phrase a request.
    """
    plan = match_local_command(user_prompt)
    if plan is None:
        return None

    if "error_reply" in plan:
        return {"content": plan["error_reply"], "tool_id": None, "tool_result": None, "error_reply": True}
    if "reply" in plan:
        return {"content": plan["reply"], "tool_id": None, "tool_result": None, "error_reply": False}

    tool_id = plan["tool_id"]
    arguments = plan.get("arguments") or {}
    registry = registry or ToolRegistry()
    result = await registry.execute_tool(
        tool_id,
        arguments,
        session_id=session_id,
    )
    content = _format_tool_reply(tool_id, result, plan)
    return {
        "content": content,
        "tool_id": tool_id,
        "tool_result": result,
        "error_reply": False,
    }
