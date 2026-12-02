# Arch Linux + XFCE: integrated acceptance and recovery

This document supersedes the Stage 1 status/pending list in ARCH_XFCE_STAGE1.md. Base: 54f8284fa7187d19011a100e5f48a1967b8f18d7. This is a bounded hardening release, not a claim that every optional roadmap feature or real-device check is complete.

## Implemented and verified in sandbox
- Stage 1 XFCE application/terminal/file-reveal/screenshot/lock adapters, PipeWire/WirePlumber volume fallbacks, protected desktop processes and Doctor capability checks.
- XFCE login bridge imports only graphical-session environment variables to the systemd user manager, then starts the user service. Managed XDG entries are identifiable; unrelated owner entries are not overwritten. Enabling does not start the service immediately. No sudo, system service, package installation or API-key import.
- Desktop helper subprocesses are killed as a process group and reaped on timeout/cancellation on POSIX. Real subprocess tests cover timeout and cancellation; this does not promise rollback of actions already completed or processes deliberately detached by applications.
- Routine invocation no longer implicitly authorizes permission-level 2+ steps. These steps are reported in `needs_your_yes` and must be requested interactively; there is deliberately no unattended shell authorization or automatic replay of pending steps. Fresh routine defaults prefer XFCE Terminal/xfconf; existing owner YAML is preserved.
- Terminal trust is exact command plus explicitly resolved working directory, rather than executable-wide permission. Old broad terminal rules no longer match. An exact command signature does not pin the contents of scripts or executables: revoke trust if project code changes or is untrusted. Existing registry hard blocks/path policy still run before trust.
- Disabled-by-default persistent scheduling, immutable reviewed snapshots, explicit timezone and enable, atomic claims, missed-interval coalescing, bounded history and no automatic retries. Only local metrics, notification, PC status and task/reminder/calendar lists are eligible. No shell, LLM, install, file mutation or account publishing. Failures/unknown outcomes disable recurrence pending owner review.
- Visible Stop button, Escape during interactive work/speech, truthful backend-delivery feedback and quiet automation result notifications. Stop requests cancellation; it cannot undo completed actions. Disabling a schedule/Stop is checked between steps; one in-flight step may take up to its timeout. Rebuilt, checksummed bundled UI avoids requiring Node for normal launcher use.
- Existing planner/memory, research/browser/coding workflows and voice tests regressed, not replaced. No mandatory local model or GPU dependency added.

## Voice/language
Ultron defaults to English (only an explicit language request changes that). Both original configured profiles, rate/pitch, backend voice files, Zora prompt, frontend recognition hook and playback helper match the base byte-for-byte. UI wiring explicitly stops current playback on Stop; it does not replace either voice. Live cloud speech and microphone/audio hardware remain untested here.

## Verification
- Backend: **1126 passed, 7 skipped, 261 subtests passed** (Python 3.13, 65.17 seconds).
- Frontend: **107 passed, 14 test files**; production Vite build passed.
- Ruff correctness (`F,E9,B,PLE`) and whitespace checks passed.
- One existing Starlette/httpx TestClient deprecation warning remains; no dependency pin was changed merely to suppress it.
- Sandbox is not Arch/XFCE. Desktop mocks and subprocess tests are not proof of native desktop permissions, login ordering, browser accounts, audible speech or device performance.

## Owner setup and opt-in operation
Back up existing configuration/data before updating. Keep the service local; do not publicly expose this PC-control assistant. Use the existing project virtual environment, not sudo pip.

```bash
python -m backend.app.linux_desktop
python -m backend.app.cli doctor
python -m backend.app.cli autostart --help
python -m backend.app.cli automation --help
```

Review autostart help/status before enabling on the actual XFCE login. The user service and desktop entry are not installed/enabled by this release itself. Do not enable user lingering as a workaround for missing graphical environment.

Example `status-steps.json` (create outside secrets/config folders):

```json
[{"tool":"system_metrics","args":{},"say":"local system status"}]
```

```bash
python -m backend.app.cli automation add --name "Morning status" --at "2026-11-01T09:00:00+05:30" --steps-file status-steps.json
python -m backend.app.cli automation list
# Review the snapshot and replace SCHEDULE_ID with the returned id:
python -m backend.app.cli automation enable SCHEDULE_ID
python -m backend.app.cli automation history
python -m backend.app.cli automation disable SCHEDULE_ID
python -m backend.app.cli automation delete SCHEDULE_ID
```

Schedules require the backend to run; they do not wake a powered-off PC. Polling is every 30 seconds, not an exact alarm guarantee. Repeat requires `--every-minutes`; missed repeats run at most once rather than bursting. Maximum 100 schedules, 10 steps, 32 KB snapshot, 120-second run budget, 15-second tool timeout, 500 retained runs. History stores labels/status, not raw tool payloads; owner-provided schedule arguments/labels are stored locally, so do not put secrets in them.

## Native acceptance still required before declaring production-ready
1. Confirm XFCE/session detection and missing-helper diagnostics on Arch; install only helpers actually required, using the owner's normal package workflow.
2. Test Thunar reveal and project paths with spaces/quotes, optional screenshot, volume and app opening. Check panel/session processes remain protected.
3. Confirm both original voices audibly; test English responses, microphone permission denied, reconnect, mute, spoken Stop and visible Stop. No live provider credentials were exercised here.
4. Opt in to autostart; log out/in, suspend/resume and restart the user service. Inspect `systemctl --user status ultron.service` and `journalctl --user -u ultron.service`. Verify GUI environment, one running instance and truthful disable/status.
5. Create a one-shot future status schedule; review/enable, inspect history, then disable/delete. Test backend restart, sleep across an interval and Stop during multiple safe steps. Never use destructive actions for acceptance.
6. Try an interactive shell request: confirmation must remain required; a different command or folder must not inherit previous command trust.
7. Test existing project-memory, coding/browser/research flows with non-sensitive examples and the owner's explicitly connected accounts; confirm external actions require the existing permissions. No new account integrations were silently connected.
8. Measure idle CPU/RAM and response latency on the owner's low-power PC. Cloud AI remains default; no local model performance claims.

## Recovery / rollback
Disable schedules first and wait for any running step to stop; inspect history for unknown outcomes before re-enabling. Disable autostart through the CLI and check that disable succeeds. Stop the backend normally before restoring backed-up data/config. Reverting source does not remove user data, previously created schedules or owner custom routines. Do not delete runtime databases just to roll code back. Keep backups private.

Optional phone remote, local speech/models, cinematic UI/tray additions, generic Wayland portal screenshots and further third-party integrations remain out of this release. Native/live acceptance remains open, not silently marked complete. See the delivery report for actual commit/push outcome.
