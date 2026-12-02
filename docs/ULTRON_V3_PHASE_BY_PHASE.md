# Ultron V3 — phase-by-phase execution guide

This guide turns our existing plan into clear steps you can request one at a time. It supplements `ULTRON_LIVING_MASTER_PLAN.md`, which records detailed status and test evidence. **A phase is not complete until its functionality and checks have actually been done.**

## How you can use this plan

Say **“Do Phase 1”**, **“Do Phases 2 and 3”**, or **“Continue to the next phase.”** I will change the actual project at `/home/user/ultron-v2/`, review the relevant existing code first, implement the requested phase, run appropriate tests, and update the living plan with what passed and what remains. I will not just create another plan or demo.

Phases are sequential where dependencies matter. If you request several, I will work through them in order; if a phase is blocked or cannot be fully verified in the current environment, I will say so rather than claim completion. Actual destructive operations, publishing, purchases, external account use, and push/deployment still require the appropriate specific approval.

## What must remain unchanged unless you ask

- The approved layout and Ultron identity, original Ultron and Zora voices, English responses, and existing working functions.
- Arch Linux/XFCE and lightweight, cloud-first operation; no mandatory local LLM or GPU.
- Personal files and settings; back up before risky changes, never blindly reset or delete.
- Camera and screen access off by default; no unrestricted unattended shell or silent external actions.
- Approval windows and widgets centered and readable without collapsing the dashboard; buttons remain available alongside voice.

## Audit update — 20 October 2026

The repository inventory identified 81 registered backend tool mappings and 22 registered widgets; existing functionality should be extended, not recreated. The audit is **not** a complete line-by-line or live-device verification. See `audit/V3_AUDIT_AND_COMPARISON.md` and `audit/CAPABILITY_INVENTORY.md` for findings, evidence and the complete registered lists.

Priority additions from the audit: verify the existing task-delete permission path; test approval persistence and failed disk writes across restart; classify side effects beyond permission level; check memory consent and project isolation; review every widget and browser bridge. Add lightweight onboarding, diagnostics, optional interest-based daily picks and feasible in-app push-to-talk without making heavy 3D, local models, camera or global hotkeys mandatory. Stonic's public descriptions are inspiration, not verified parity.

## Practical rule for V3: improve what exists first

This is a **practical upgrade plan**, not a plan to replace Ultron or add complexity for its own sake. First connect and repair existing tools; add a new feature only where there is a real gap. Keep cloud AI as the default and keep extra services, GPU requirements, elaborate animation and new dependencies out unless they are genuinely needed. The audit records what is present in source, not a promise that it works on your PC.

### Map from existing tools to V3 work

| Phase | Reuse and improve | Result to aim for |
|---|---|---|
| 1 | `pending_actions.py`, `tool_registry.py`, `action_journal.py`, `stop_signal.py`, existing approval card | Clear approvals and honest outcomes; no accidental repeats |
| 2 | `WidgetManager.js`, `WidgetContainer.jsx`, all 22 registered widgets | Existing widgets open and work clearly, with centered readable pop-ups |
| 3 | `DraftWorkspaces.jsx`, `file_read`, `file_write`, `semantic_code_graph` | Better editable diagrams and writing, with explicit safe save/open |
| 4 | `tavily_research`, web-search tools, `browser_page`, `read_current_page`, Chrome bridge | Sourced research and user-selected page-to-notes |
| 5 | `file_read`, `file_write`, `find_files`, `terminal_run`, Git and code tools | Project-aware coding with review and safe actions |
| 6 | `manage_memory`, memory console, existing app/file/system/research tools | Useful searchable skills and inspectable, scoped memory |
| 7 | `manage_task`, `manage_reminder`, `manage_calendar`, `daily_briefing`, existing bounded scheduler | Everyday tasks and safe, opt-in routines |
| 8 | Existing Ultron/Zora voices, `useVoice.js`, desktop diagnostics | Reliable voice, help and lightweight polish |
| 9 | Existing tests, launcher, bundled UI manifest, Arch/XFCE acceptance guide | Verified V3 delivery and clear remaining limitations |

**Do not mix up:** a tool appearing in the registry is evidence that its code is registered, not proof it works with the user's accounts or on the user's computer. The basic diagram and writing editors already exist; richer project-backed workflows do not yet exist.

## Phase 1 — Complete action safety and task visibility

**Improve:** existing approval card, Yes/No voice responses, Stop and task feedback.

**Build:**
- Clearly show waiting for approval, running, completed, failed, cancelled and unknown results; add other task states where evidence supports them.
- Show exact action, target and relevant command/folder/recipient and disclosure where available.
- Prevent repeated execution on duplicate approvals, reconnect or uncertain outcomes.
- Separate stopping speech, requesting work cancellation and disabling future routines; explain that Stop does not undo completed changes.
- Recover task state where the backend supports it without replaying actions.
- Inspect task deletion end to end and require appropriate confirmation if missing; test persisted approval claims, failed writes and restart recovery.
- Audit side effects for each tool, including action-dependent permissions and level-0 tools, before deciding whether retries are safe.

**Check:** approval, refusal, duplicate click/voice, timeout, disconnect, expiry and failure tests. Some safety work already exists; durable task recovery remains incomplete.

## Phase 2 — Polish and improve all existing widgets

**Improve:** current widget launcher, overlays and existing tools, not replacement demos.

**Build:**
- Audit each widget for real backend connection, missing dependencies, useful empty/loading/error states and honest results.
- Make popup positioning, scrolling, close controls, keyboard use, long content and small screens reliable.
- Keep the approved main layout; retain draggable widgets. Avoid duplicate or intrusive approval notifications.
- Preserve useful capabilities and fix identified regressions rather than advertising untested features.

**Check:** representative desktop/mobile and keyboard interactions for each affected widget; test real tool contracts where possible. Native device-dependent features are marked separately.

## Phase 3 — Writing and diagram workspace

**New and improved:**
- Expand the existing basic sequential-diagram draft into an editable diagram/flowchart workspace with safe SVG preview and export.
- Improve the existing writing draft for essays, documentation, README files and proposals.
- Add explicit save/open/export and destination handling, appropriate overwrite protection and clear error feedback; project-backed storage must use the existing security and approval path.
- Never execute scripts from generated diagrams or documents.

**Check:** editing, save/open/export, invalid input, overwrite/denial, safe rendering and offline behavior. The existing browser downloads are a starting point, not the finished workspace.

## Phase 4 — Research, sources and page-to-notes

**Improve:** existing research tool and source handling.

**Build:**
- Show returned source links, dates where available, limits and inaccessible pages honestly.
- Allow the user to select a supported page or returned material and save relevant notes with source information.
- Treat web content as untrusted; it cannot grant permissions or instruct Ultron to expose secrets.
- Ask before sending or publishing anything externally.

**Check:** valid/invalid URLs, inaccessible pages, unsafe links, denial, saved-note provenance and prompt-injection boundaries. Live external service availability is not guaranteed.

## Phase 5 — Projects and developer assistance

**Improve:** existing coding, terminal, file explorer and code-graph tools.

**Build:**
- Clear project/folder selection and project context without silently searching unrelated folders.
- Inspect and plan work, show proposed changes and outcomes, and use available tests.
- Require suitable review and exact approval for sensitive commands or file modifications; show working directory and preserve recovery options.
- Report real test and command outcomes, including uncertainty.

**Check:** project boundaries, approval/refusal, invalid folders, failed commands, recovery and no unapproved destructive action.

## Phase 6 — Skills, memory and continuity

**New and improved:**
- Searchable library of reviewed first-party capabilities showing purpose, example, availability, prerequisites and permissions.
- Prioritize useful existing paths: apps/folders, scoped file search, system metrics, research, coding setup and briefings.
- Improve existing memory controls with inspection, source/time/project where supported, edit, forget and pause.
- Ask before storing sensitive or inferred personal information; separate project information where feasible.

**Check:** supported and unavailable skill paths, dependency failure, memory deletion and project isolation. No unrestricted plugin marketplace.

## Phase 7 — Everyday tasks, notes and safe routines

**Improve:** existing tasks, reminders, notes and bounded scheduler.

**Build:**
- Useful task and reminder views and explicit routine draft/review/enable/disable controls.
- Show next run, timezone, history, disabled state and failures.
- Optional quiet hours and limited suggestions; suggestions are not permission to act.
- Improve the existing briefing with opt-in source choices and freshness/unavailable labels. Consider optional daily web picks using only explicitly chosen interests, with source links and cost/privacy disclosure.
- Keep unattended jobs disabled by default and within the existing safe allowlist.

**Check:** missed runs, restart, failure, disabling and no automatic replay of uncertain work. Do not expand unattended shell or external publishing permissions.

## Phase 8 — Voice reliability and final polish

**Improve:** both existing voice paths and in-app push-to-talk where feasible.

**Build/check:**
- Test microphone permission, wake/listen, spoken Yes/No, interruption and reconnection; preserve both original voices.
- Reduce unnecessary animation and resource use, respect reduced motion and keep statuses honest.
- Add lightweight onboarding, example commands and diagnostics distinguishing configured, reachable, authenticated, rate-limited and unavailable providers when evidence supports each state.
- Evaluate—not assume—whether global hotkeys or native tray support are feasible.
- Test the actual Arch/XFCE PC, configured providers and audio when available; distinguish those checks from sandbox tests.

## Phase 9 — Full regression and V3 delivery

- Run relevant frontend, backend, security and build tests; investigate failures and report skips and warnings.
- Verify voice/config protections and rebuild/verify bundled UI assets.
- Review all major workflows and popup positioning, measure performance on the owner device where possible, and write setup/recovery instructions.
- Produce a consolidated report of finished features, limitations and unverified items.
- Package or push only when you explicitly authorize that release action. No zero-error guarantee.

## What a phase delivery must include

For the requested phase: (1) inspect the existing code and preserve data; (2) make the actual changes in `/home/user/ultron-v2/`; (3) test success, failure and relevant permission paths; (4) update the living progress record; and (5) say clearly what was completed, what is blocked and what still needs owner-device testing. A screen that only says “planned” is not a completed feature. No application changes are made just by updating this plan.

## Present starting point

**Latest Phase 1–3 batch:** task deletion now uses exact approval; shared widgets have accessible collapse/expand controls and their launcher geometry was smoke-tested at desktop/mobile sizes; writing and diagram drafts can be saved/restored explicitly in browser storage. Full backend: 1130 passed, 7 skipped, 261 subtests; frontend: 126 passed; build passed. These phases remain **in progress**: durable task recovery, live functional checks for all widgets, and project-backed save/open and richer diagrams are not finished. See the living plan for exact evidence and limitations.

- Approved interface is implemented and preserved; some centered popup and voice approval improvements are in place.
- Basic local diagram and writing drafts exist, but richer project-backed workflows remain planned.
- Initial V3 safety batch suppresses retries for state-changing tools and handles uncertain confirmation outcomes more honestly.
- Latest recorded full regression for that batch: 1128 backend passed, 7 skipped, 261 subtests; 124 frontend tests passed; production build passed. See `ULTRON_LIVING_MASTER_PLAN.md` and `evidence/` for details and limitations.
- The full V3 roadmap is **not complete**. Real Arch/XFCE microphone, voice and owner-device acceptance remain pending.

**Next recommended command:** “Do Phase 1.”
