"""Small, dependency-free Linux desktop adapters.

Detection never installs software, changes settings, captures the screen, or
starts a process. Unknown sessions remain unknown rather than assumed X11.
Run ``python -m backend.app.linux_desktop`` for read-only capability diagnostics.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from collections.abc import Mapping


def is_xfce(env: Mapping[str, str] | None = None) -> bool:
    env = os.environ if env is None else env
    labels = ":".join(env.get(key, "") for key in (
        "XDG_CURRENT_DESKTOP", "XDG_SESSION_DESKTOP", "DESKTOP_SESSION",
    ))
    return any(part.startswith("xfce") for part in re.split(r"[:;\s]+", labels.lower()))


def session_type(env: Mapping[str, str] | None = None) -> str:
    env = os.environ if env is None else env
    declared = env.get("XDG_SESSION_TYPE", "").lower().strip()
    if declared in {"x11", "wayland"}:
        return declared
    if env.get("WAYLAND_DISPLAY"):
        return "wayland"
    if env.get("DISPLAY"):
        return "x11"
    return "unknown"


def app_alias(name: str, fallback: str) -> str:
    """Prefer installed XFCE apps for generic names; keep exact names intact."""
    if not is_xfce():
        return fallback
    preferred = {
        "files": "thunar",
        "file manager": "thunar",
        "terminal": "xfce4-terminal",
        "settings": "xfce4-settings-manager",
    }.get(name.lower().strip())
    return preferred if preferred and shutil.which(preferred) else fallback


def screenshot_plans(target: str) -> list[list[str]]:
    # Wayland has no universal screenshot command: grim requires a compatible
    # compositor. If it fails, the caller reports unavailable, never runs an
    # X11 tool against the wrong session. Portal capture is a future adapter.
    if session_type() == "wayland":
        return [["grim", target]]
    plans = [
        ["gnome-screenshot", "-f", target],
        ["spectacle", "-b", "-n", "-o", target],
        ["scrot", target],
        ["import", "-window", "root", target],
    ]
    xfce = ["xfce4-screenshooter", "--fullscreen", "--save", target]
    if is_xfce():
        plans.insert(0, xfce)
    else:
        plans.append(xfce)
    return plans


def terminal_candidates() -> tuple[str, ...]:
    common = ("x-terminal-emulator", "gnome-terminal", "konsole", "xterm")
    return (("xfce4-terminal", *common) if is_xfce()
            else (*common, "xfce4-terminal"))


def capabilities() -> dict:
    """Report executable availability, not proof of working desktop access."""
    commands = (
        "thunar", "xfce4-terminal", "xfce4-settings-manager", "xfce4-screenshooter",
        "xflock4", "wpctl", "pactl", "amixer", "gdbus", "notify-send",
        "brightnessctl", "xclip", "wl-copy", "grim", "scrot", "systemctl",
    )
    return {
        "desktop": "xfce" if is_xfce() else "other-or-unknown",
        "session_type": session_type(),
        "display_available": bool(os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")),
        "session_bus_available": bool(os.getenv("DBUS_SESSION_BUS_ADDRESS")),
        "commands": {name: bool(shutil.which(name)) for name in commands},
        "note": "Availability only; actual desktop, audio and permission checks are still required.",
    }


if __name__ == "__main__":
    print(json.dumps(capabilities(), indent=2))
