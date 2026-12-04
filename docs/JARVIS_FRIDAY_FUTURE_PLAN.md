# JARVIS + FRIDAY — The Future Plan

**Created:** 3 December 2026 (Asia/Calcutta) · **Owner:** Debjeet (`dubessix`)
**The dream, in his words:** *"Make it Jarvis + Friday"* — two living characters on **Arch Linux + XFCE**:
**Ultron = JARVIS** — the butler: systems, commands, precision, "Done, Sir."
**Zora = FRIDAY** — the one who *watches over him*: warm, remembers, comes on her own when something matters.

**Locked decisions this plan must respect:**
- **Voice: Demo 1 is law.** Zora stays `en-IN-NeerjaExpressiveNeural` (-2%, +1Hz), Ultron stays `en-GB-RyanNeural`. Any future change to an audible voice happens ONLY as: demo file first → owner's ear decides → then code. Never the reverse.
- No API keys from the owner; offline-first. Existing stack; any addition is explained before it's made.
- Every UI change must be workable with real backend wiring; tests green before anything ships.

---

## 1. What the deep watch found (3 Dec 2026)

### Already strong — build on this, don't rebuild
| Area | What exists |
|---|---|
| **Tools** | **83 tools, 6 domains** — Files 17 (locate/find/organize/zip/download), PC & apps 15 (apps, pc_control, screenshot*with question*, terminal, notify, widgets), Day 7 (reminders, tasks, notes, calendar, briefing, memory, weather), Web 20 (search, fetch, browser hands, world monitor), Music 17 (Spotify + local), Code 7 (git, optimize, semantic graph, security) |
| **Memory** | 5 layers: short-term → SQLite sessions → project facts → vector (episodic/semantic/**emotional**) + deterministic session summaries (no LLM) + `manage_memory` (search/remember/list/forget/correct) |
| **Feelings** | `signal_analyzer` (compile stress 0.3, late-night 0.2, delete-ratio 0.2, sentiment 0.3), emotional memory + stress-trigger recall |
| **Proactive** | Arrival briefing after ≥2h away (zero tokens, local data), heads-up warnings (deadline 1h / event 15 min, spoken once), PC strain, quiet hours 23–08 |
| **Arch+XFCE** | Stage-1 verified: XFCE app/terminal/file-reveal/screenshot/lock adapters, PipeWire/WirePlumber volume fallbacks, login bridge (no sudo), routines with per-step permission gating, Stop button, `doctor` |
| **Voice pipeline** | Streaming MP3 (first chunk before 200), barge-in interrupter, echo handling, wake words for BOTH personalities, mic pause/restart machinery |

### The gaps — what "Jarvis + Friday" still lacks
1. **Memory is built but not FELT** — she never opens with "you left X half-done yesterday"; emotional recall never surfaces naturally in conversation; saying "remember that…" by voice isn't wired to intent.
2. **Friday never auto-comes** — `proactive._item()` has NO personality field: every care moment (evening, late-night, follow-up) speaks in **Ultron's** voice. Friday exists in files, not on air.
3. **Speech waits for the full reply** — first word comes only after the whole answer exists; capture uses a fixed silence window and fixed language.
4. **XFCE deep integration is unproven on the real machine** — Doctor checks capabilities, but real mic, real speakers, real login ordering were never tested in the sandbox (honest: cannot be).
5. **Routines sleep by default** — permission-gated scheduling exists but is disabled-by-default; onboarding to enable it safely is missing.

---

## 2. The specs

### M — Memory he can FEEL (Friday's side of the dream)
- **M1 · Continuity greeting.** When he opens the app (or after ≥2h away), the first chat message is assembled from REAL local data — last session summary + open tasks + next event — as one warm line in the active personality's voice-text. Nothing true to say → stay quiet. Zero LLM tokens (session_summary is deterministic).
- **M2 · "Remember that…" by voice.** `voice_intent` gains a memory intent: "remember that my exam is on Friday" → `manage_memory(action=remember)` + a spoken confirmation ("Kept safely, Sir." / "Noted. I won't forget."). Works offline (local memory always writes).
- **M3 · Emotional recall, once.** When the signal analyzer logs a stress pattern (late night + deletes + low sentiment), the NEXT conversation may reference it once — gently, never clinically. Bounded: max 3 emotional recalls in recall_context, never re-raised after he moves on (her persona's no-nagging rule, now enforced by bounds).
- **M4 · "Your world" picks (Friday's ritual).** Once a day, opt-in: three short chat cards built from what she remembers + open tasks + (if online) one sourced web pick per topic he cares about. Tap one → talk about it. Offline: three picks from local memory only, labelled honestly.

### F — Friday arrives (auto-come, in HER voice — Demo-1 law)
- **F1 · Personality tag on proactive moments.** `_item()` gains `personality`: care moments (evening debrief, late-night care, event follow-up) → `zora`; PC strain → `ultron`. The frontend speak path uses the event's tag. **This one change makes Friday real.**
- **F2 · Care follow-ups are hers.** "How did the exam go?" (`briefing_followup`) speaks as Zora — arrival.py passes the tag through.
- **F3 · Daily check-in (opt-in, config).** Once a day, only when he's actively at the PC, quiet-hours respected: one real observation + one genuine question. Nothing true to ask → silence. Never twice without new information.
- **F4 · Evening debrief (opt-in).** What got done (action_journal), what slipped, one tiny first step for tomorrow — ≤5 sentences, her voice, her tone.

### V — Voice polish: hearing him better + hearing her sooner (voice character UNCHANGED — Demo 1 law)
- **V1 · Capture quality.** Adaptive silence window in `useVoice.js` (short command → quick cut ~1.2s; long sentence → up to ~2.5s; low-confidence interim extends once). Listening language follows the personality (Settings→voice preferences already persist); both wake-word sets work in either mode.
- **V2 · Streaming speech (first word fast).** Split the reply at sentence boundaries as tokens arrive; speak sentence 1 while the rest still generates; Stop flushes; mic stays paused till drained. **No voice change — same Demo-1 sound, sooner.**
- **V3 · One voice lifecycle.** Every spoken moment (chat, briefing, proactive) publishes the same speaking_started/idle events so mic state is always truthful — no echo from a hot mic.
- **V4 · XFCE push-to-talk (Stonic-style).** A small desktop command (no new Python deps): xfce4-keyboard-shortcuts binding → focuses the app and triggers listening. Doctor reports whether the binding exists. Owner enables it himself.
- **V5 · Doctor audio check.** `doctor` gains a plain-language audio report: mic visible? speaker/PipeWire visible? push-to-talk bound? — so on the REAL Arch machine, setup problems are visible without guessing.

### X — Arch + XFCE deep (the real-machine stage)
- **X1 · Autostart option** (XDG user entry, same pattern as the existing login bridge — explicit enable, never automatic).
- **X2 · Real-device acceptance script** — a checklist command printing exactly what to test by hand (mic, speakers, login, hotkey), with pass/fail checkboxes the owner fills. Sandbox can't verify these; the plan says so honestly.
- **X3 · XFCE notification polish** — `notify` already exists; proactive results use quiet, non-spammy desktop notifications (visible Stop/disable always).

### J — Jarvis side polish (the butler, sharper)
- **J1 · Routines onboarding.** First-run path: list routines → explain permission gating in one line → owner enables what he wants (scheduling stays explicit, immutable snapshots stay).
- **J2 · Morning briefing, spoken naturally.** Daily briefing already builds local data; the spoken version stays short and human (already true) — add: yesterday's last line of context (M1 machinery) so it feels continuous, not a cold report.
- **J3 · Heads-up stays butler-grade** — deadline/event warnings already exist; add task-due today rollup to the morning briefing.

---

## 3. Execution order — five cycles, each ends test-green

| # | Cycle | Specs | What he gets |
|---|---|---|---|
| 1 | **Memory he can feel** | M1, M2, M3 | She greets with continuity, remembers what he says by voice, references feelings gently — offline, zero tokens |
| 2 | **Friday arrives** | F1, F2, F4 | Care moments finally speak as Zora in the locked Demo-1 voice; evening debrief |
| 3 | **Speech feel** | V1, V2, V3 | First word in ~1–2s, adaptive capture, truthful mic states — same voice, sooner |
| 4 | **Real-machine stage** | V5, X1, X2, V4, X3 | Doctor audio report, autostart, push-to-talk, owner-run acceptance checklist |
| 5 | **Jarvis polish** | J1, J2, J3, M4 | Routines onboarding, continuous briefing, her daily "your world" picks |

Every cycle: backend + frontend tests green → progress-log row → honest list of what only the owner's real machine can verify.

## 4. Honest boundaries
- The sandbox is not Arch+XFCE: mic, speakers, login ordering, XFCE hotkeys are owner-verified (X2 makes that a checklist, not a hope).
- Voice character is FROZEN by the owner's ear (Demo 1). Streaming/capture changes touch timing, never her sound.
- She never invents memories, feelings, or facts. Empty data → silence (honesty rule, enforced by tests).
- Friday's care is bounded: opt-ins, quiet hours, presence-aware, spoken-once — watching over him, never nagging him.

**Next command:** "Start Cycle 1" (memory he can feel).
