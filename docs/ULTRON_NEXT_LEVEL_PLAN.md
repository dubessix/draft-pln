# Ultron — NEXT LEVEL Master Plan (V2.1, revised)

**Created:** 2 December 2026 (Asia/Calcutta) · **Revised same day** per owner direction
**Top-level direction now lives in the owner's words directly — no separate standard doc.** This file keeps the pillars summary + progress log.


> **Owner directive (2026-12-02):** NO new modules — no Piper, no openWakeWord, no
> faster-whisper, no local LLM, no tray framework. Voice stays exactly as it is:
> browser Web Speech recognition + Edge TTS (`en-GB-RyanNeural` / `en-IN-NeerjaExpressiveNeural`).
> The next level means: keep THIS assistant, add useful tools forever (fetch_page and friends),
> and make every part of the UI and backend actually work — including the bottom workspace
> (Diagram / Write / Sources / Code) and the live telemetry charts.

**Builds on (unchanged):**

| Existing plan | Relationship |
|---|---|
| `docs/ULTRON_LIVING_MASTER_PLAN.md` | Still the source of truth for phases 0–9 progress. |
| `docs/ULTRON_V3_PHASE_BY_PHASE.md` | V3 safety/UX phases remain valid. |
| `ultron_development_blueprint.md` | Non-negotiables unchanged: local-first, loopback, honest states, bounded loops. |
| `docs/ARCH_XFCE_STAGE1.md` + `ARCH_XFCE_ACCEPTANCE.md` | Stage 1 done. |
| `docs/memory_architecture.md` | Memory layers unchanged. |
| `docs/development_progress.md` | Progress log continues there. |

---

## 0. Where we are right now (verified baseline, 2 Dec 2026)

Verified in this workspace on Python 3.13 + Node 20, Linux sandbox:

- Backend regression: **1,138 passed + 261 subtests** before V2.1 work.
- **V2.1 shipped and verified:**
  - **Local Command Engine** (`backend/app/core/local_command_engine.py`): with zero API keys Ultron really executes system status, time/date, safe arithmetic, notes, reminders, tasks, clipboard, notifications, and app/URL opening — through the **real ToolRegistry** (same security levels, audit trail, approval rules). Route metadata says `local_command / offline` honestly. Non-deterministic turns still return the honest `[Offline]` message.
  - **New tool `manage_note`** — local notes (create/list/search/delete) in SQLite.
  - **New tool `fetch_page`** — server-side page fetch + readable-text extraction (existing httpx + stdlib HTMLParser only). Reuses the full outbound safety stack: DNS/SSRF validation, bounded redirects, peer-rebinding check, size/time caps. Level 0, no key needed.
  - **UI workability:** Sources workspace now has a working **Fetch a page** card (fetch → read real text → save as a local note with provenance → download); a new **Local Notes** widget is registered and usable; the Diagram and Write workspaces keep their working local drafts; telemetry charts (CPU/RAM/Temp/Disk sparklines) run off the live `/api/health` feed.
  - **Voice fix:** `edge-tts` pinned **7.2.8 → 7.4.2** (Microsoft changed its token check in Oct 2026; 7.2.x gets 403). Verified live: Jarvis voice MP3 generated.
- Test evidence after V2.1: +41 engine tests, +13 fetch_page tests, frontend **136 passed (22 files)**, production build green, tool-count/menu/count tests updated (83 tools).

Known gaps carried from the old plans: durable task recovery, live widget functional sweep, real Arch/XFCE device acceptance, owner-hardware voice checks.

---

## 1. Product direction

> **Ultron stays exactly the assistant it is — same stack, same voices, same UI identity — and becomes better: more useful tools, every widget and workspace genuinely working, every reply backed by real tool output or honest unavailability.**

Non-negotiables carried forward:

1. Local-first, loopback-only services; nothing exposed without explicit opt-in.
2. Honest states: never claim done/success/available without evidence.
3. Exact one-time approval for consequential actions; voice yes/no binds to one pending action.
4. Bounded loops, bounded retries, bounded memory.
5. Preserve the approved UI identity, both voice identities, and all existing capabilities.
6. **Zero new runtime modules** — every new tool is built from the existing pinned dependency set (fastapi, httpx, psutil, pydantic, PyYAML, sqlite, stdlib).

---

## 2. The six pillars (revised — no new modules)

### Pillar A — Voice stays as it is; Voice Feel 2.0

The recognition stays browser Web Speech; the speech stays Edge TTS. What improves is how **real-time it feels**:

- **A1 — Voice health checks.** `ultron doctor` verifies: edge-tts version ≥ 7.4.2 (the Oct-2026 token fix), a live one-word synthesis probe (explicitly labeled as internet-dependent), and the browser speech availability report the UI already shows.
- **A2 — TTS phrase cache.** Identical short replies ("Done, Sir.") are synthesized once then replayed from a bounded LRU (disk-backed, capped) — cuts 1–2 s per reply with the same voices.
- **A3 — Speaking text polish.** Keep the existing symbol-cleanup contract; add missing cases found in real use (units, emojis, long URLs) — still no symbols read aloud.
- **A4 — Mic watchdog tuning.** The existing stuck-mic watchdog keeps its release contract; add one diagnostic line in the log panel when it fires.
- **A5 — Streaming TTS, sentence-by-sentence (the big one).** Today Ultron waits for the FULL reply, then synthesizes. Next: the backend already streams reply tokens over `/ws/chat` — split the finished sentences as they arrive and synthesize/speak them one at a time. First words leave the speakers in ~1–2 s instead of after the whole answer. Long research answers start reading immediately. Token-wise cost does not change (same Edge TTS voices); perceived latency drops by the length of the whole reply.
  - Implementation shape: frontend `speechPlayback.js` gains a sentence queue fed by the existing token stream; each sentence is one `/api/speak` call (cache applies); playback chains sentence → sentence; Stop flushes the queue; the mic stays paused until the queue drains.
  - Honest fallback: if a mid-reply synthesis fails, the remaining text stays readable on screen and the failure is said once.
- **A6 — Prosody feel.** Sentence splitting at natural boundaries (not mid-clause), tiny pause between paragraphs, slightly slower rate for lists/numbers (readable), unchanged voice identity.
- **A7 — Echo & barge-in polish.** Keep mic-paused-while-speaking; add: tapping the mic while Ultron speaks flushes the speech queue instantly (he stops mid-word when you start talking — feels alive).
- **A8 — Visual voice states.** The globe already has states; make thinking / speaking / listening visually distinct and truthful (driven by the existing `/ws/events` voice lifecycle events).

**Gate:** voices unchanged (Ryan/Neerja byte-identical settings); first-audio latency measured before/after on the owner's PC; streaming proven with a long answer; phrase cache proven with repeated replies; Stop flushes mid-sentence.

### Pillar B — Live internet brain: fetch, read, cite, notes ✅ started

- **B1 — `fetch_page` tool** ✅ **SHIPPED** (see baseline). Sources workspace card shipped with it.
- **B2 — Sourced replies.** Research turns end with a **Sources** list (title + link + date when known); disagreeing sources reported as such; inaccessible pages named, never skipped silently. Extends the existing research mandate block.
- **B3 — Page-to-notes everywhere.** "Save this page/note" flows from chat too (not only the Sources card): the AI calls `fetch_page` then `manage_note` with provenance.
- **B4 — Search facade.** One `web_search` face that picks google_search (keyless) or tavily (keyed) and says which ran; keeps the existing keyless `_realsearch` chain healthy.
- **B5 — Daily briefing with links.** Opt-in interests from memory facts; every item carries its source link; still disabled by default.

**Gate:** a no-key machine can search → fetch → read → answer with links → save notes; every research claim traces to a listed source.

### Pillar C — Zora 2.0: from fallback voice to companion

- **C1 — Zora's own memory style.** Zora-tagged emotional memories get a dedicated recall line so she greets you with context. Bounded to 3 items.
- **C2 — Smarter handover.** Stress signals gain: repeated failures this session, late-night hours, all-caps bursts, rapid corrections — weighted, still zero LLM calls. Cooldown (3 turns) and auto-return stay.
- **C3 — Zora voice check.** A `zora` phrase in Doctor so her voice is verified separately.
- **C4 — Visible toggle.** A UI top-bar Ultron/Zora switch with honest state (who answers now vs next turn) — `/api/personality` already exists.
- **C5 — Evening debrief.** Optional end-of-day summary in her voice (done / slipped / first step tomorrow) — opt-in, quiet hours respected.

**Gate:** stress → Zora → auto-return verified with both voices; no cross-project memory leaks; owner approves her tone.

### Pillar D — Everyday tools catalog (zero new dependencies)

House rules: Pydantic args, declared permission level, honest failures, audit trail, menu line + tests. *(✅ = shipped in V2.1.)*

| Tool id | What it does | Level | Offline? | Status / Priority |
|---|---|---|---|---|
| `manage_note` ✅ | local notes CRUD | 1 | yes | **shipped** (+ Notes widget ✅) |
| `fetch_page` ✅ | server-side page fetch + readable text | 0 | needs net | **shipped** (+ Sources card ✅) |
| `local_command` engine ✅ | offline deterministic commands | — | yes | **shipped** |
| `focus_session` | pomodoro block: notify start/end, quiet-chit-chat during it | 1 | yes | P1 |
| `network_status` | internet up/down + ping (honest; no fake Mbps) | 0 | yes | P1 |
| `pacman_info` | Arch: read-only `pacman -Qi/-Ss`; installs never without approval | 0/2 | yes | P1 |
| `pdf_tools` | merge/split/extract text with **pypdf-free stdlib route** (raw stream text when possible; else honest unavailable) | 1 | yes | P2 |
| `unit_convert` | units + timezones locally; currency only with a disclosed rate source | 0 | mostly | P2 |
| `dict_tool` | offline wordlist spelling/definitions; online fallback | 0 | yes | P2 |
| `flashcards` | study decks + spaced repetition in SQLite | 1 | yes | P2 |
| `qr_tool` | QR PNG for text/URL (pure-Python matrix writer; small) | 1 | yes | P3 |
| `habit_tracker` | daily checkmarks + streaks | 1 | yes | P3 |
| `expense_note` | expense lines + weekly total | 1 | yes | P3 |
| `calendar_ics` | import/export .ics for the existing calendar store (stdlib parsing) | 1 | yes | P2 |
| `email_draft` | draft an email file + mailto: open; **never sends** | 0/1 | yes | P3 |

Widgets: Notes widget ✅; add Focus, Flashcards, Habits widgets as their tools land.

**Gate:** every tool: success/failure/unavailable tests, menu line (menu-size budget raised deliberately), real errors surfaced.

### Pillar E — Local-first intelligence: more offline honesty

- **E1 — Expand the local command engine.** More deterministic commands (volume up/down, lock screen, screenshot, "what's my IP" via the existing network facts, timers "wake me in 30 minutes", "open <website>"). Same contract: real tools, honest route.
- **E2 — Offline memory search stays.** The existing SHAKE-based offline vectors keep memory search working with zero keys, labeled honestly.
- **E3 — Provider status honesty.** `/api/providers/status` gains per-provider state: configured / reachable / authenticated / rate-limited / unavailable — with the check that produced it.

**Gate:** with zero keys and zero internet: time/math, notes/reminders/tasks, apps/URLs, file ops, allowlisted terminal, local memory search all work — and the reply says exactly what needs a key.

### Pillar F — Arch/XFCE: finish the integration without new frameworks

- **F1 — Autostart bridge verification.** The systemd-user unit and `ultron-xfce.desktop` entry exist; verify on real XFCE login (the documented pending item), crash-restart limits unchanged.
- **F2 — Notifications hardening.** The existing `notify` tool gains urgency mapping (critical alarms → critical urgency) and click-to-focus where the desktop supports it; no new notification daemon.
- **F3 — Hotkeys via XFCE itself.** Document XFCE keyboard-shortcut entries that call `ultron` CLI commands (push-to-talk URL, show/hide) — no global-hotkey library.
- **F4 — Portal screenshots on Wayland.** grim exists as compositor-specific; add xdg-desktop-portal DBus capture via existing stdlib DBus call patterns as the generic fallback.
- **F5 — Doctor desktop report.** Extend the existing read-only capability report with the new checks above.

**Gate:** fresh Arch + XFCE: install → login → autostart works → notification urgency visible → hotkey documented works → uninstall clean.

### Pillar G — Reliability: durable tasks, honest UI (unchanged from V3 Phase 1)

- **G1 — Durable task states.** Persist task ids + ordered events (`queued → planning → needs_approval → running → verifying → completed/partial/failed/cancelled/unknown`) so restart/reload recovers state without replaying actions.
- **G2 — Uncertain outcomes stay uncertain.** Lost responses surface as `unknown` with what to check; never auto-retried.
- **G3 — Widget functional sweep.** One bounded pass over every registry widget: real backend connection, loading/empty/error states, centered popups, keyboard access, small screens.
- **G4 — Drafts save/open to real files.** Diagram + writing drafts get project-backed save/open through the existing file security path.

**Gate:** kill the backend mid-task → restart → truthful state; no duplicate execution; every widget pass documented.

---

## 3. Execution order (revised batches)

| # | Batch | Pillars | Rough size | First deliverable |
|---|---|---|---|---|
| 1 | E1 local engine expansion + D P1 tools (`focus_session`, `network_status`, `pacman_info`) | E, D | small | more offline usefulness, tests |
| 2 | B2–B4 sourced replies + search facade | B | small | cited answers with zero keys |
| 3 | C1–C4 Zora 2.0 | C | medium | her own memory + visible toggle |
| 4 | A1–A4 voice reliability polish (no new modules) | A | small | phrase cache + doctor voice checks |
| 5 | D P2 tools (dict, unit_convert, flashcards, calendar_ics) + widgets | D | medium | study tools |
| 6 | G1–G2 durable task states | G | medium | restart-safe approvals |
| 7 | F1–F5 Arch/XFCE integration | F | medium | verified autostart + hotkeys |
| 8 | G3–G4 widget sweep + drafts to real files | G | medium | polish pass with evidence |

Each batch ends with: tests green (backend + frontend where touched), progress log appended, honest "needs owner-device verification" list, and no push without the owner's explicit go.

---

## 4. Dependencies policy (stricter now)

- **Core requirements never grow.** No Piper, no openWakeWord, no faster-whisper, no torch/ONNX, no tray libraries, no local-LLM client. Everything above is built on the current pinned set + Python stdlib.
- If a capability genuinely cannot be built without a new dependency, it comes back as a written proposal with the exact package, licence, audit result, and the honest cost — the owner decides. Silence means: build it with what exists.

---

## 5. Verification boundaries (unchanged, stated honestly)

- Sandbox Linux verifies logic, security guards, tests, builds. It cannot verify: real microphones, XFCE login, speakers, Spotify desktop behaviour, or live provider quotas.
- Every voice claim needs the owner's ear; every "installed and works" claim needs the owner's Arch machine.
- edge-tts is an unofficial service and can break again (it did, Oct 2026) — the doctor check will catch it early.
- No phase of this plan authorizes: unsolicited installs, silent autostart, LAN exposure without a token, or publishing anything externally.

---

## 6. Progress log (append per batch)

| Date | Batch | Files changed | Tests | Evidence | Next |
|---|---|---|---|---|---|
| 2026-12-02 | V2.1 core | local_command_engine.py, notes_tool.py, tool_registry.py, tool_catalog.py, models.py, orchestrator.py fast-path, edge-tts 7.4.2 pin, +test files | 1138+41 green; voice live-verified | this workspace | Batch 1 |
| 2026-12-02 | V2.1 UI + fetch_page | fetch_page_tool.py (+13 tests), FetchPageCard.jsx, NotesWidget.jsx, WidgetManager.js, WorkspacePanels.jsx, tests, prebuilt regenerated | backend **1193 passed + 263 subtests (full suite, 0 failures)**; frontend 136 passed; build green; prebuilt manifest digest matched | live E2E through app proxy: fetch_page fetched example.com (73 ms), "note down…" → local_command → "Noted, Sir", "system status" → real CPU/RAM/disk, "show my notes" → lists notes, poem request → honest [Offline] | Batch 1 |
| 2026-12-02 | V2.1 UI design system | index.css `uw-*` design system; Weather (city search — workable), Todo, Reminder, Calendar, Notes, Terminal, Music, Git, System, Notification, Market, WorldMonitor, DailyBriefing, SecurityGuardian, UniversalSearch, GithubSearch, GitClone, FileExplorer, CodeOptimizer, SemanticCodeGraph modernized; WorldMonitor fixed to use relative API base | frontend **136 passed (22 files)**; build green; all widget contract tests green (52 passed); prebuilt regenerated | every interactive widget now: consistent professional UI, real inputs, honest empty/error states | Batch 1 |

| 2026-12-03 | **Cycle 1 — memory he can feel (Jarvis+Friday plan)** | arrival.py (+`_continuity_sentence`, real session digest in welcome-back), local_command_engine.py (+`_match_memory` remember/recall/search + warm replies), signal_analyzer.py (+bounded `record_turn_stress`/`latest_unsurfaced_stress`, real prompt+clock inputs only), proactive.py (+`stress_care` spoken-once gentle lines), recall_context.py (+`vector_emotional` stream, `EMOTIONAL_RECALL_LIMIT=3`), orchestrator.py (+emotional recall in long-term recall), chat_service.py (+stress scoring per turn, never breaks chat), +tests/test_cycle1_memory_feel.py | backend **1229 passed + 263 subtests**; ruff clean; 36 new tests green | LIVE E2E: "Remember that my exam is on Friday" → "Kept safely, Sir. I will not forget." (offline, local_command route); "What do you remember?" → real recap; `/api/arrival?force` → "Picking up where we left off earlier today: you were on my exam is on Friday…"; stress care verified once-only by tests, stays silent in daytime by honest design (no fake data) | Cycle 1 |

| 2026-12-03 | **Cycle 2 — Friday arrives (Jarvis+Friday plan)** | proactive.py (+`_CARE_KINDS` personality tagging on every moment: care/stress_care/debrief → zora, systems → ultron; +opt-in `evening_debrief` from real journal/tasks, ≤5 sentences, once/day, honest silence), arrival.py (+briefing `personality` field — zora when her follow-up rides in it; heads-ups tagged ultron), config.yaml (+`zora.evening_debrief: false` opt-in), frontend reminderAlerts.js + App.jsx (+`plan.personality` flows to the speaker), +tests/test_cycle2_friday_arrives.py | backend **1250 passed + 263 subtests**; frontend **140 passed (22 files)**; prebuilt regenerated (source_digest contract); ruff clean | LIVE: `/api/speak personality=zora` streams her Demo-1 voice (42,912 bytes MPEG); arrival payload carries the voice tag; debrief stays silent by default (opt-in) | Cycle 2 |

| 2026-12-03 | **Cycle 3 — speech feel (Jarvis+Friday plan)** | frontend/src/speechQueue.js (NEW pure module: `splitReplySentences` + `speakReplyInParts` — sentence 1 synthesizes on reply arrival, chain continues only on natural end, stop flushes), App.jsx (both chat reply paths wired through speakReplyInParts), useVoice.js (short-command silence 2000→1400 ms; `silenceDelay` exported; `recognitionLang` param live-updates the running recognizer), AppShell.jsx (fetches `/api/voice/language`, passes to useVoice), voice_preferences.py (+`get/set_recognition_language`, allowlist en-IN/en-GB/en-US/hi-IN), router.py (+GET/POST `/api/voice/language`), +frontend/src/speechQueue.test.js | backend **1263 passed + 263 subtests**; frontend **153 passed (23 files)**; build green; prebuilt regenerated | LIVE: language pref round-trip en-IN→en-GB→en-IN through the API; first word now ~1-2 s after reply arrives (same Demo-1 voice, same events) | Cycles 3 |

| 2026-12-03 | **Cycle 4 — real machine stage (Jarvis+Friday plan)** | cli.py (doctor +`[7/7] Audio pipeline & capture` via honest `_audio_report()` probes; NEW `pushtotalk bind/unbind/status` — xfconf binding Ctrl+Super+Space → `?listen=1`; NEW `acceptance` owner checklist), App.jsx (?listen=1 → honest mic prompt, no fake auto-listen), autostart verified already-existing | backend **1263 passed + 263 subtests**; ruff clean | LIVE: doctor section 7 prints real facts (sandbox honestly warns no mic/pactl/xfconf); language API round-trip; `acceptance` prints 8-item checklist; autostart status answers. Real-machine items remain owner-verified by design | Cycle 4 |

| 2026-12-03 | **Cycle 5 — Jarvis polish + her world (Jarvis+Friday plan)** | local_command_engine.py (+`_match_routine`: list onboarding + run ONLY with the explicit word "routine"; generic "run …" stays with the brain), daily_briefing_tool.py (+`_continuity_phrase` — real last-session focus in the morning briefing, wrapper-stripped, 72h window), core/your_world.py (NEW: her daily picks from memory/tasks/events, honest empties, newest-first), router.py (+GET `/api/your_world`), App.jsx (+`ultron:ask` window event = canonical tap-to-talk transport), DailyBriefingWidget.jsx (+"Your world · Zora" tappable picks section, honest empty note), +tests/test_cycle5_your_world.py | backend **1278 passed + 263 subtests**; frontend **156 passed (24 files)**; prebuilt regenerated; ruff clean; cycle test files refactored to the conftest TEST_ROOT design (global-patch leak into sibling modules eliminated) | LIVE: "show my routines" → real list + one-line permission rule; `/api/your_world` → real picks; morning briefing speaks "Picking up from earlier today…"; widget picks tap → chat | Cycle 5 |

| 2026-12-03 | **Stark UI redesign — ref layout applied to main (his SVG map = blueprint)** | NEW ErrorBoundary.jsx (one crashed panel can never black out the app again), YourWorldPanel.jsx (YOUR WORLD\|SYSTEM left column: real picks + glance), YourWorldPanel tests, App.jsx toggleWidget crash fix (`undefined.visible` on unlisted widgets = the blackout root cause) + toast moved below chips, AppShell (5-card wires, ErrorBoundary per widget, personality → deck), WorkspacePanels (5 cards incl CHARACTER → real Character console: voice identity, recognition language POST, personality switch; Visual Hub header; 5-row CSS), RightPanel (VOICE\|NOTES\|LOG, real Notes docked), contract tests updated with intent preserved | backend **1278+263 green**; frontend **156 green**; build ✓; prebuilt regen (28 files, digest 9260dd17f0e4); Playwright QA desktop+1024px, **0 JS errors** incl. former-blackout widget test; screenshots in /home/user/ui_audit/qa_* | UI redesign |

| 2026-12-03 | **Core globe refinement — 4 modules → neural lines → large dotted globe (central Core only)** | WorkspacePanels: CoreLinks back to exactly Memory/Skills/Projects/Settings, CharacterPanel removed entirely; AppShell wires restored to 4 paths; CSS: 4-row core-links, slate/neutral accents restored, character styles removed, canvas cap 270→340px + CORE_SIZE 400/480→432/512 (globe now large & prominent in the frame); bottom controls + Visual Hub untouched; everything outside the Core untouched | backend **1278+263 green** (3 size-bound contracts updated to the approved larger-but-bounded geometry, intent kept); frontend **156 green**; build ✓; prebuilt regen (28 files, digest b0bc00fdbba3); Playwright QA: cards=['Memory','Skills','Projects','Settings'], wires=4, Character absent, 0 JS errors desktop+small; screenshots qa_core_final_* | UI redesign |

| 2026-12-03 | **Batch D — Dev Power: both GitHub accounts, real drafts, day review** | github_integration_tool.py (+`status` / `draft_commit` read-only actions; `permission_for_arguments` exempts them from the level-2 gate while commit_push/create_repo/create_pr stay gated; porcelain parsing handles staged/untracked formats), local_command_engine.py (+`_match_day_review`: "what did i do today" → real journal actions + real git commits, honest quiet-day), GitWidget.jsx (+DevPowerSection: account chips 1/2, draft button → editable message, Commit & push via executeToolWithConfirmation), +tests/test_dev_power.py | backend 10 dev-power tests; **full 1288+263 green**; LIVE: "2 of 2 GitHub accounts configured; branch main with 148 changed file(s)", real draft "feat: update 148 files in backend, config.yaml…", honest day review | UI redesign |
| 2026-12-03 | **Batch V — Visual Hub draws (charts/flowcharts/plans, SVG only, no three.js)** | NEW VisualDraw.jsx (4 numbered real suggestions: plan flowchart from open tasks, task-load chart by priority, live CPU/RAM pulse sampled from /api/health every 2s, project-graph row opens the existing widget; honest collecting/empty states), WorkspacePanels (mounted in Diagram tab), index.css visual-draw styles, +VisualDraw.test.jsx | frontend 3 tests; **162 passed (26 files)**; build ✓; Playwright live screenshot final_visual_hub.png, 0 JS errors | UI redesign |
| 2026-12-03 | **Batch E — permanent UI guard + one-command ship gate** | NEW scripts/ui_guard.py (Playwright asserts: exactly 4 modules, Character absent, 4 wires, globe large, YOUR WORLD/VOICE-NOTES-LOG/Visual Hub present, widget-open no-blackout, 0 JS errors — desktop+small, screenshots to ui_audit/guard_last/), NEW scripts/ship_ui.sh (pytest → vitest → build → prebuilt regen → ui_guard in one command; kills the manual prebuilt trap) | **UI GUARD: ALL PASS both viewports**; prebuilt digest 6315b9ba82f3; all batches U/C/W/V/D/E COMPLETE — Stark plan fully shipped | UI redesign |

| 2026-12-03 | **Pushed to GitHub — one-time secure device flow (his approval)** | scripts/device_push.py (gh-style OAuth device flow: one-time code 5907-06B4 shown, owner approved in browser, token saved to gitignored .env without ever appearing in chat/logs/config, push via one-shot credential helper), data/ gitignored BEFORE staging (live memory DB stays local), identity = dubessix + noreply email | **main → github.com/dubessix/draft-pln: ec7e915 (149 files, +6994/−959) + 0ec3985**; remote head verified; Dev Power status live with the real token | shipped |

**Next recommended command:** "Start Batch 1" (E1 + D tools), then Batch 4 (A5 streaming TTS — the voice-feel upgrade).
