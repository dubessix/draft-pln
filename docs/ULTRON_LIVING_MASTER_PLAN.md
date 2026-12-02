# Ultron — living master plan and execution tracker

**Updated:** 20 October 2026  
**Owner direction:** proceed through the plan step by step; preserve the approved UI; make approval and widget pop-ups centered, professional and usable by voice as well as by button; produce a consolidated review when work is ready.  
**Status:** active working plan, not a claim that the roadmap is complete.

## How to use and update this file

1. Work in order, one bounded phase at a time. Audit existing functionality first; extend it instead of duplicating it.
2. Mark each item **Done**, **In progress**, **Planned**, **Blocked**, or **Needs owner-device verification**. Never mark a phase done merely because its UI or tests exist.
3. For each completed batch, add the date, files changed, commands and results, evidence paths, known limitations, and next action to the progress log below. Record failures and reruns separately.
4. Keep the approved design and safety rules. Phase authorization does not authorize particular consequential actions, external account access, purchases, publishing, destructive changes, or a Git push.
5. Tests cannot prove zero defects. Clearly distinguish automated/mocked checks, browser checks, and live Arch/XFCE/device acceptance.

**Numbering:** This tracker follows the execution order in `START_HERE.md`. The older `planning/ULTRON_NEXT_VERSION_PLAN.md` uses a different phase numbering and remains useful background research. This file is the current source of truth for status; do not interpret a phase number from one document as the same phase in the other.

## Product and non-negotiable boundaries

- A useful, reliable personal assistant for Arch Linux + XFCE on a modest PC, using cloud AI by default. No mandatory GPU or local LLM.
- English UI, plans and responses. Preserve the original Ultron and Zora voice identities, settings and paths. Test both on the owner's actual device before claiming live voice acceptance.
- Preserve existing working capabilities, registry widgets and personal files; back up before risky changes. No destructive cleanup, blind resets, or unsolicited reinstall.
- Main layout remains the approved Ultron identity: System / Project / Today / Tools left; wired shortcuts and globe upper center; Diagram / Write / Sources / Code lower center; chat right; truthful status and Stop. Locked historical reference: `/home/user/ultron-ui-layout.svg`. Later refinement evidence: `evidence/refined-desktop.png`.
- Center action approval and newly opened widget windows without collapsing the main layout; support readable small screens, keyboard access, scrolling, close controls and reduced motion. Keep draggable widgets usable. Notifications are not necessarily modal dialogs and must not hide critical controls.
- Voice approval of a clear yes/no must apply only to the exact pending action. Buttons remain a fallback. Ambiguous speech requires clarification; never turn a single approval into blanket permission.
- Camera and screen capture off by default. Explain what leaves the device. No silent external messages, purchases, posting, destructive operations, unrestricted plugins, or unattended arbitrary shell.
- A timeout or lost connection is not success. Do not automatically replay consequential actions after an uncertain outcome. Stop is not undo; disclose cancellation limits.

## Current verified baseline

- **Source reconciliation and shell:** implemented. Prior full backend regression: 1126 passed, 7 skipped, 261 subtests. Phase 1–2 frontend: 111 passed; build passed. See `PHASES_1_2_REPORT.md` and its dated evidence.
- **Approval and popup improvements:** partially implemented. An exact-action approval card, narrow spoken yes/no handling, uncertain-result messaging, centered approval and centered initial widget positions are in place. Latest frontend suite: **118 passed / 17 files**; production build and `git diff --check` passed. Desktop/mobile simulated approval checks found no core resizing. One Day Planner widget was checked for centered placement at desktop and mobile sizes; this is not proof every widget has been visually reviewed.
- **Backend regression during approval work:** one full run had 1124 passed, 7 skipped, 261 subtests, and two failures: a source-inspection assertion after moving the approval card, and a live market quote request. Both passed in the targeted rerun (13 passed, 17 subtests). Do not present that full run as an all-pass run. External service stability is not guaranteed.
- **Not yet verified:** real Arch/XFCE login, microphone, live recognition and voices, provider accounts, external tools, performance on the owner's PC, and comprehensive popup accessibility. Static frontend preview is not a live backend.
- **Source control:** active checkout `/home/user/ultron-v2/`, HEAD `54f8284` with preserved prior and new working-tree changes. No new commit or push. Private backup `/home/user/Ultron/backups/before-phases-1-2.tar.gz` may contain sensitive config.

## Sequential phases and acceptance gates

### 0. Baseline, safety and inventory — **partly done; native verification pending**
- [x] Preserve a private backup and reconcile restored source against the prior delivery.
- [x] Capture baseline tests and protected voice/config hashes.
- [ ] Inventory hardware, screen, XFCE session, browser, live providers and enabled integrations on the owner's device.
- [ ] Verify startup, login, suspend/resume, microphone denial/recovery, both voices and Stop natively; record CPU/RAM and timings.
- **Gate:** documented rollback and honest blocker list; never silently enable autostart.

### 1. Approved UX and accessible shell — **implemented; further acceptance pending**
- [x] Implement approved layout and preserve working sidebar/registry access.
- [x] Add responsive behavior, visible states, reduced motion and original identity.
- [x] Refine restrained colours, globe wires behind the core, clipped shortcut corners, and center popup placement.
- [ ] Review every widget and dialog at representative desktop/mobile sizes, including keyboard focus, long text, drag/resize and overlap with Stop/mic; fix specific issues without unnecessary redesign.
- **Gate:** owner-approved layout remains intact; critical controls and popup content remain reachable.

### 2. Task lifecycle, approvals and control — **in progress**
- [x] Exact pending approval card; concise safe summary where the backend supplies it; no token or raw content shown.
- [x] Clear spoken yes/no and button handling for a visible pending action; first-party integration tests cover a spoken approval path.
- [x] Unknown outcome messaging after a lost approval/cancel response; avoid falsely saying cancellation succeeded.
- [ ] Verify exact target, resolved working directory, recipient, data disclosure and permission scope where applicable; explicitly label omitted/unavailable details rather than invent them.
- [ ] Add honest task states (queued, planning, needs approval, running, verifying, completed, partial, failed, cancelled, unknown), stable task IDs and ordered events where needed. Do not infer tool success from model prose.
- [ ] Recover status on reconnect without replay; verify duplicate clicks, voice/button races, denial, expiry, timeout and restart.
- [ ] Distinguish stop speech, request work cancellation and disable future schedules; show the limits of cancellation and verification.
- **Gate:** denial causes no side effect; no double execution on reconnect/duplicate approval; an uncertain outcome is never shown as success.

### 3. Diagram and writing workspaces — **in progress**
- [ ] Audit current diagram, coding and document tools and choose compatible project storage.
- [x] Add a local sequential diagram editor with escaped SVG preview and browser download. It does not generate project architecture or support general graphs.
- [x] Add a local text draft editor with explicit browser download. No automatic persistence or project destination; reload clears undownloaded drafts.
- [ ] Extend diagrams/flowcharts and writing to richer formats, project-scoped storage, visible destination and safe overwrite handling.
- [ ] Test editing, persistence, invalid inputs, offline/errors and export. Label unsupported formats.
- **Gate:** user can create, edit and save real artifacts; no simulated success.

### 4. Sourced research and page-to-notes — **planned**
- [ ] Audit existing research/browser/page extraction and selected-tab capabilities; request scoped user consent before reading.
- [ ] Return links, dates and uncertainty; show inaccessible sources honestly. Save selected content to explicit project/notes storage with provenance.
- [ ] Treat web content as untrusted data; no site may grant permissions, request secret exfiltration or override safety. Final sending/publishing always requires review and approval.
- **Gate:** tested supported page, inaccessible page, invalid URL, denial and untrusted instruction cases.

### 5. Project-aware developer workflows — **planned**
- [ ] Select an explicit project/root; inspect safely, show a plan and reviewable changes, and integrate existing code/research widgets.
- [ ] Require per-action authorization for consequential commands and filesystem changes; show exact command and resolved cwd. Preserve checkpoints and existing files.
- [ ] Run requested checks, record actual outcomes and limitations; no claim of verified work without a real result.
- **Gate:** approval, denial, invalid path, failed command and unknown-result flows tested.

### 6. Curated skills, memory and continuity — **planned**
- [ ] Audit existing storage and tool coverage; offer a searchable library of reviewed first-party skills with examples, availability, prerequisites, permissions and failure states.
- [ ] Prioritize open apps/folders, scoped file search, live system explanations, sourced research, coding preparation and enabled-source briefings. Do not advertise unavailable skills as working.
- [ ] Show memory source/time/project and provide edit, forget and pause controls. Separate explicit preference, project facts and temporary context. Ask before retaining sensitive/inferred personal data.
- [ ] Test deletion from retrieval and project isolation; avoid new mandatory vector/model infrastructure and unrestricted plugin marketplaces.
- **Gate:** each advertised path has success, missing-dependency and denial/failure coverage.

### 7. Daily tools and bounded routines — **planned**
- [ ] Improve existing tasks, reminders and notes without replacing working data; expose routine draft, frozen review, enable/disable, history and timezone/next run.
- [ ] Keep schedules disabled by default and preserve the existing unattended allowlist. No arbitrary shell, publishing, purchases or destructive actions in unattended routines.
- [ ] Optional opt-in suggestions: quiet hours, rate limits and clear source; never equate a suggestion with permission.
- **Gate:** no burst of missed jobs, no uncertain-action replay, recurrence failure is visible, and backend/timezone requirements are clear.

### 8. Voice reliability and feasible push-to-talk — **planned; partial approval integration already exists**
- [ ] Test Ultron and Zora voices, wake/mic, exact approval, barge-in and speech Stop on the owner's actual Arch/XFCE setup.
- [ ] Improve in-app push-to-talk and reconnection where supported, with microphone permission and error feedback.
- [ ] Treat global hotkeys, native tray and overlay as separate feasibility work; do not claim OS-level support until actually verified.
- **Gate:** voice replies never approve a different action; microphone denial/disconnect recovers honestly; original voice profiles unchanged.

### 9. Final verification, recovery and release — **planned**
- [ ] Run frontend, backend, build, relevant security and end-to-end tests; verify bundled source fingerprint and asset hashes, protected voices/config, safety boundaries and diff.
- [ ] Inspect all popups and key flows in actual browser and on the owner device; measure idle and interaction performance rather than promising a number without measurement.
- [ ] Document known failures, external dependencies, backup/restore, setup, and owner acceptance. Prepare source/patch package if requested.
- [ ] No commit/push/deployment without applicable owner authorization and working authentication. No unsupported promise of zero errors.
- **Gate:** consolidated report clearly separates passed, failed, skipped and not-tested items; owner-device blockers remain visible.

## Progress log

### V3 Phases 1–3 — durable approval and file interchange
- Pending-action consumption now fails closed if the pending store cannot be written: no approval execution or confirmed cancellation on failed persistence. Tests cover failed write, retry after storage recovery and no reclaim from a new registry after successful consume. This does not establish multi-process transactional safety or provide a durable task outcome ledger.
- Writing drafts and sequential diagrams can open a user-selected text file; diagram steps can also be downloaded as editable text. Loading a file does not overwrite the original. Existing SVG/text export and explicit browser-profile save remain. Project-backed save and rich diagrams remain unfinished.
- Browser tested actual text-file import and editable-steps export; protected voice/config hashes unchanged. Frontend 126/20 passed; production build and diff check passed; full backend 1132 passed, 7 skipped, 261 subtests, one warning. Logs: `evidence/v3-durable-approval.log`, `evidence/v3-phase3-file-tests.log`, `evidence/v3-durable-workspace-build.log`, `evidence/v3-durable-workspace-backend.log`.
- Phases 1–3 are still in progress: comprehensive task recovery/outcome ledger, live functionality of all widgets, general graph editing and protected project-backed saving are not complete.

### V3 Phases 1–3 — incremental implementation
- Task deletion now requests a one-time level-3 approval with task ID; task deletion cannot become a standing trust rule. The existing task widget uses the shared approval path. Tests cover approval, duplicate use and no standing trust. Other destructive tools and durable action recovery still require end-to-end audit.
- Shared widget containers gained explicit accessible Collapse/Expand buttons, preserving drag and Close. Offline browser smoke test opened and closed all 23 launcher entries at 1600×960 and 390×844 and verified window bounds/no page errors. This does not prove each tool's live backend behavior or full keyboard/screen-reader accessibility. Evidence: `evidence/v3-widget-geometry.json`.
- Writing and sequential diagram drafts now support explicit browser-profile save and restore, plus existing downloads. Local storage is not encrypted by Ultron, not a backup and not project storage; no automatic save. Replacing existing browser content asks for confirmation. Browser verified writing save/reload/restore. Rich diagrams, project file save/open and backend integration remain unfinished.
- Frontend **126 passed / 20 files**, backend **1130 passed, 7 skipped, 261 subtests**, one existing warning; build and diff check passed; protected voice/config hashes unchanged. Evidence: `evidence/v3-phase1-3-frontend.log`, `evidence/v3-phase1-3-backend.log`, `evidence/v3-phase1-3-build.log`, `evidence/v3-task-deletion.log`, `evidence/v3-drafts-browser.png`. Initial new backend test used a missing pytest async plugin; changed to existing unittest async support and reran successfully.
- Phases 1–3 are **not complete**: durable/reconnect action state, comprehensive widget functional verification, and richer project-backed writing/diagram features remain. Native voice/XFCE acceptance remains pending.

### 20 October 2026 — repository inventory and roadmap audit
- Read-only source inventory: 399 existing tracked/unignored non-generated files, 81 registered tool mappings and 22 widgets. See `audit/REPOSITORY_FILE_INVENTORY.txt`, `audit/CAPABILITY_INVENTORY.md`, `audit/V3_AUDIT_AND_COMPARISON.md` and reproducible `audit/make_inventory.py`. The audit covers selected important code paths; it is not a line-by-line review of every file, a security certification or native test.
- Flagged task-delete permission for end-to-end review, approval claim persistence/error handling, retry classification, memory consent and cross-project boundaries, browser/extension privacy, and incomplete widget/mobile coverage. Added these priorities and useful lightweight Stonic-inspired items to `ULTRON_V3_PHASE_BY_PHASE.md`.
- Stonic material consists of vendor claims; no independent parity/runtime assertion. No application source, configuration, full tests, or push during this audit. Existing historical verification remains unchanged.

### V3 start — exact-action safety
- Changed the existing backend registry so state-changing tools are not automatically retried after a crash/timeout even if a caller requests retries. A consumed approval now means only that it was used, not that the underlying action completed successfully.
- Confirmation timeout/crash now reports unknown outcome and does not resume the agent to attempt another action. Added regression tests for requested retry suppression and no agent resumption on timeout; the initial new timeout test used a token too short for request validation, fixed and rerun successfully.
- Full backend: **1128 passed, 7 skipped, 261 subtests**, one existing warning; frontend: **124 passed / 19 files**; production build, bundled manifest and `git diff --check` passed; protected voice/config hashes unchanged. Evidence: `evidence/v3-safety-backend.log`, `evidence/v3-safety-frontend.log`, `evidence/v3-safety-build.log`, `evidence/v3-unknown-outcome.log`.
- This is an initial V3 safety batch, not completion of all phases. Durable status/reconnect, richer project-backed workspaces and remaining roadmap work are still open.

### 20 October 2026 — task control and research hardening
- Added a separate Stop speech control that does not request cancellation of active work. The existing Stop still requests work cancellation and stops speech; no completed effects are undone. Terminal transport errors now warn that the outcome may be unknown.
- Research UI now rejects unsafe, malformed and credential-bearing URLs and clears old findings before starting a new query, preventing stale results from being mistaken for the new request. This does not independently verify sources or implement page-to-notes.
- Full backend regression: **1126 passed, 7 skipped, 261 subtests**, one existing warning; frontend **124 passed / 19 files**; production build and diff check passed; protected voice/config hashes unchanged. Prebuilt fingerprint regenerated. Logs: `evidence/phase2-stop-research-backend.log`, `evidence/phase2-stop-research-tests.log`, `evidence/phase2-stop-research-build.log`.
- Remaining: durable task lifecycle/reconnect, project-backed editing, page-to-notes, project workflows, curated skills, memory, routines, actual voice/device acceptance and release gate. No claim of roadmap completion.

### 20 October 2026 — local diagram and writing drafts
- Added simple sequential diagrams from up to 12 user-entered lines, preview and escaped SVG download; added a text editor and browser text download. Drafts persist while switching workspace tabs but not on page reload. These are local manual tools, not AI generation or project-backed saving.
- Corrected existing research widget wording from “Verified source URLs” to “Returned source URLs”; links have not been independently verified merely because the provider returned them. Page-to-notes remains unimplemented.
- Frontend: 121 passed / 18 files; production build and `git diff --check` passed. Targeted backend security/UI tests: 27 passed, 17 subtests; one existing warning. Chromium verified actual SVG/text download contents and draft retention across tabs; no page errors. Full backend suite and native device were not rerun for this batch.
- Evidence: `evidence/draft-workspaces-tests.log`, `evidence/draft-workspaces-build.log`, `evidence/draft-workspaces-backend.log`, `evidence/draft-workspaces-desktop.png`.
- Next: complete Phase 2 lifecycle/control work and richer project-scoped diagram/writing handling, then audited research and developer workflows. Do not mark four or five full phases complete.

### 20 October 2026 — master plan consolidated
- Consolidated the earlier research plan and execution handoff into this living tracker; preserved different historical phase-numbering context.
- Latest implementation: centered approval card and initial widget placement. Desktop/mobile browser checks confirmed centered approval without dashboard resizing; Day Planner widget centered at both viewports. `evidence/center-approval-desktop.png`, `evidence/center-approval-mobile.png`, `evidence/center-popups-tests-final.log`, `evidence/center-popups-build.log`.
- Frontend 118/17 passed; build passed; prebuilt manifest regenerated; `git diff --check` passed. One initial browser check used the wrong Calendar accessible name and timed out; a corrected Day Planner check exposed a small-screen positioning issue, which was fixed and rechecked.
- **Next:** complete Phase 2 task/control audit and tests, then proceed to diagram/writing. Review other widget/dialog layouts incrementally; do not imply all were reviewed.

## Useful paths

- App checkout: `/home/user/ultron-v2/`
- Approved original SVG: `/home/user/ultron-ui-layout.svg`
- UI acceptance: `FINAL_UI_APPROVAL.md`
- Phase 1–2 evidence report: `PHASES_1_2_REPORT.md`
- Prior detailed research and plan: `planning/ULTRON_NEXT_VERSION_PLAN.md`
- Feature inventory: `planning/ULTRON_MASTER_FEATURE_CHECKLIST.md` (historical; check dates and current implementation before relying on it)
- Verification logs and screenshots: `evidence/`
- Environment: `tooling/runtime-env/` (may need recreation after workspace restore)
