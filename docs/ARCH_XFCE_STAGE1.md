# Ultron Arch + XFCE — Stage 1 Implementation

## Status
Implemented in the workspace, based on commit `54f8284fa7187d19011a100e5f48a1967b8f18d7`.
This is the first compatibility batch, not the complete assistant roadmap.
No changes were pushed to GitHub or installed on the owner's PC.

## Your English voice requirement
Ultron's reply instruction now defaults to English even when the input is Hinglish/Bengali; it changes language only on an explicit request.

The existing voice profiles remain exactly:

| Personality | Voice | Rate | Pitch |
| --- | --- | --- | --- |
| Ultron | en-GB-RyanNeural | -4% | -2Hz |
| Zora | en-IN-NeerjaExpressiveNeural | -2% | +1Hz |

No changes to config.yaml, backend voice implementation, frontend recognition/playback implementation, or Zora's personality prompt. SHA-256 comparison against the base commit confirms these eight files are unchanged. Regression tests check both voice profiles and the exact arguments forwarded to a mocked speech provider. Live audible speech has not been tested here.

## Implemented
- Desktop/session detection without assuming that every Linux session is X11.
- XFCE-aware generic application aliases for Thunar, XFCE Terminal, and Settings Manager when installed; explicit application names remain intact.
- Installer terminal selection prefers XFCE Terminal in XFCE.
- Thunar file reveal, including paths containing spaces.
- XFCE screenshot command preference; output existence is checked by the existing capture flow.
- Wayland screenshot routing avoids X11 fallbacks. grim is attempted only as a compositor-specific option; generic portal capture is NOT implemented.
- WirePlumber wpctl volume/mute/unmute plans, with existing pactl/amixer fallbacks.
- xflock4 preference on XFCE.
- Protected XFCE session/window-manager/panel/power-manager processes.
- Read-only desktop capability report and additional Linux checks in the existing Doctor flow.
- Restored the existing start_ultron.sh executable permission in this workspace.

No automatic package installation, system setting changes, autostart activation, or network account connection is performed by these additions.

## Changed source
- backend/app/linux_desktop.py (new)
- backend/app/tools/pc_tools.py
- backend/app/installer.py
- backend/app/health_checks.py
- backend/app/personalities/ultron.md (English instruction only)
- tests/test_arch_xfce_compatibility.py (new)

## Verification performed
- Existing PC-tool baseline before implementation: 19 passed, 3 subtests passed.
- Final full backend test suite: **1,095 passed, 8 skipped, 261 subtests passed**.
- One warning: Starlette's httpx TestClient adapter is deprecated in favor of httpx2. This batch does not change dependency pins to silence it.
- Ruff correctness checks on changed Python files: passed (`F,E9,B,PLE`).
- git diff whitespace check: passed.
- Syntax compilation for modified modules: passed.
- Read-only capability command in this sandbox correctly reports no graphical session.

Tests ran on sandbox Linux with Python 3.13 and repository-pinned runtime dependencies installed into a test virtual environment with access to existing system packages. This is not a clean Arch installation or a real XFCE desktop. Backend tests mostly mock desktop actions. No real screenshot, power command, microphone, speaker, Bluetooth, or desktop session was exercised. Frontend files were unchanged; frontend/browser tests were not run in this batch.

## Applying the patch to your checkout
First back up your existing configuration and data. Do not overwrite local modifications blindly.

From a compatible checkout at the base commit:

```bash
git apply --check /path/to/ultron-arch-xfce-stage1.patch
git apply /path/to/ultron-arch-xfce-stage1.patch
chmod +x start_ultron.sh
```

If the check fails, stop and reconcile the differences instead of forcing the patch.
The download also includes a full source archive without .git, personal data, secrets, dependency folders, or test runtime files. Do not replace your personal data/configuration with a fresh archive.

With your existing project virtual environment active, the read-only check is:

```bash
python -m backend.app.linux_desktop
```

The existing Doctor command now also includes desktop prerequisite warnings:

```bash
python -m backend.app.cli doctor
```

Doctor is an existing broader diagnostic command; the standalone linux_desktop report only reads environment variables and executable availability. Availability does not prove a command will work with your session permissions.

For regression testing, use the project's development environment with pytest available:

```bash
python -m pytest tests/test_arch_xfce_compatibility.py tests/test_pc_tools_step6.py tests/test_phase7_voice.py tests/test_jarvis_voice.py -q
```

## Owner-device checklist
1. Run the capability report from an XFCE terminal; confirm desktop and X11/Wayland detection.
2. Type an English request and verify Ultron's normal English reply.
3. Send a Hinglish request and verify Ultron still defaults to English.
4. Listen to both Ultron and Zora and confirm the original voices.
5. Test app opening, Thunar reveal, volume, and a deliberately requested screenshot.
6. Check missing-helper messages rather than installing every optional dependency.
7. Test screen lock only when ready; shutdown/restart are not needed for this compatibility check.

## Still pending
- Arch/XFCE-specific autostart session bridge and real login/restart/suspend checks. Existing systemd user autostart was preserved, not newly validated for XFCE.
- General task lifecycle/cancellation hardening and persisted scheduling improvements.
- Scoped permissions/onboarding changes from the larger roadmap.
- Additional online integrations, optional local wake engine, UI/tray refinements, and phone remote.
- Actual owner-hardware performance and audible voice acceptance.

The existing broad filesystem/terminal defaults are NOT changed by this batch. Review them before enabling unattended actions. Do not expose this local-control assistant publicly.
