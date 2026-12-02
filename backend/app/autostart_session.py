"""XFCE login bridge: import only desktop-session variables, then start Ultron.

Invoked by an opt-in XDG autostart entry. It does not enable services, run a
shell, import the entire environment (which may contain keys), or use sudo.
"""
from __future__ import annotations

import os
import shutil
import subprocess

SESSION_VARIABLES = (
    "DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "DBUS_SESSION_BUS_ADDRESS",
    "XDG_CURRENT_DESKTOP", "XDG_SESSION_DESKTOP", "DESKTOP_SESSION", "XDG_SESSION_TYPE",
    "XDG_RUNTIME_DIR",
)


def main() -> int:
    executable = shutil.which("systemctl")
    if not executable:
        print("Ultron autostart: systemctl is unavailable. Start Ultron manually.")
        return 1
    if not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        print("Ultron autostart: no graphical session; desktop startup was skipped.")
        return 1
    variables = [name for name in SESSION_VARIABLES if os.getenv(name)]
    commands = [
        [executable, "--user", "import-environment", *variables],
        [executable, "--user", "start", "ultron.service"],
    ]
    for command in commands:
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"Ultron autostart failed: {type(exc).__name__}. Run ultron doctor.")
            return 1
        if result.returncode:
            # Do not echo arbitrary environment values or service diagnostics.
            print("Ultron autostart: user service failed. Check journalctl --user -u ultron.service.")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
