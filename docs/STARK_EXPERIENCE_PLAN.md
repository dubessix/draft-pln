# The Stark Experience — Final Plan (UI + Dev Power)

**Created:** 3 December 2026 (Asia/Calcutta) · **Owner:** Debjeet (`dubessix`)
**Built from:** 27 Playwright screenshots of the LIVE app (`/home/user/ui_audit/`) + his reference images (his UI + the Stonic layout, image-2) + his words. **Re-pointed 3 Dec 2026** to the three-column ref contract: his sphere stays, Visual Hub added, everything from the first draft retained.
**Visual proof of understanding:** `docs/STARK_LAYOUT_MAP.svg` — the full final layout drawn zone-by-zone (his rail, YOUR WORLD, sphere, 5 cards, Visual Hub, VOICE|NOTES, toast fix, legend). If the drawing is right, the plan is right.
**Locked from earlier cycles:** Demo-1 voice law · no fake data · no API keys · existing stack · **NO three.js, NO new runtime deps** (Playwright is a DEV-ONLY audit tool, never shipped).

---

## 1. What the screenshots proved (evidence, not guesses)

### Works and looks right (keep)
- Main frame: ULTRON header, top status chips (Stop / AI provider / Backend), left rail (23 widget icons), left System panel (CPU/RAM/Disk + Network + live values), center hex cards + particle sphere, bottom workspace (Diagram/Write/Sources/Code), right chat with briefing + CHAT/LOG tabs.
- Todo widget: real data ("Try the new widget UI", high), clean form, priority chip.
- Briefing → chat → voice pipeline, Log tab, Sources tab, `?listen=1` push-to-talk prompt.

### Broken / ugly (the fix list, with screenshot names)
| # | Finding | Evidence |
|---|---|---|
| A1 | **Widget = fullscreen modal with black backdrop**; stack of opens turns the whole app BLACK | `rail_03_notes.png` is 100% black |
| A2 | Notification toast **overlaps the top-right chips** | `00_main.png` top-right |
| A3 | TEMP tile shows "Unavailable" + squished "NO SENSOR" | `00_main.png` left panel |
| A4 | CPU/RAM shown **twice** (System Overview + bottom tiles) — wasted prime space | `00_main.png` |
| A5 | Center cards (Memory/Skills/Projects/Settings) are **decorative only** — not one is clickable; his rule: "ALL MEANS ALL … action-able" | click sweep: no handlers |
| A6 | Right column lacks the Stonic feel: no VOICE/NOTES-style tab pair, chat not visually split | ref image |
| A7 | No "YOUR WORLD" left column like the reference — even though `/api/your_world` already exists | ref image |
| A8 | No dev-power surface: commits, push, two GitHub accounts (his ask) | — |


## 1.5 The layout contract (reference image-2, 3 Dec 2026)

The window becomes three columns, his design language, per the ref:

| Column | Ref shows | HIS version (law) |
|---|---|---|
| **LEFT** | YOUR WORLD: dotted globe + "Three things for you today" + three tappable picks, "Tap one to talk about it" | **YOUR WORLD**: her real picks (`/api/your_world` — already built) as tappable cards + refresh; same honest empties. His live System panel stays reachable as a tab beside it |
| **CENTER-TOP** | MEMORY / SKILLS / CHARACTER / SETTING cards wired to a visual (girl shadow) | **His four cards + Zora**: MEMORY, SKILLS, CHARACTER (new — Zora: persona/voice/opt-ins), PROJECTS, SETTING — all real & clickable. The visual stays **HIS round particle sphere — never a girl shadow**; it already reacts to voice states |
| **CENTER-BOTTOM** | VISUAL HUB: "What do you want to see?" numbered list; Stonic draws as it explains | **VISUAL HUB (new)**: his AI draws **charts, flowcharts and plans** there as it explains — SVG only (no three.js): flowchart from his plan/steps, chart from real system metrics, plan diagram from goals/tasks, code graph (exists). Numbered real suggestions, each opens the right drawing |
| **RIGHT** | VOICE \| NOTES tabs + voice-channel overlay + "Type to Stonic Voice..." input | **VOICE \| NOTES tabs**: VOICE = his chat + voice (globe states kept, LOG sub-tab kept), NOTES = his real notes docked; input placeholder becomes "Type to Ultron…"; voice-channel overlay for speaking states |
| **TOP** | new \| classic toggle, settings gear | His top chips stay (Stop / AI provider / Backend) + notification fix from Batch U |

Everything from the previous batches is re-pointed to this contract; nothing is dropped.

## 2. The plan — 6 batches, each ends Playwright-verified + tests green

### Batch U — Fix what's broken (A1–A4)
- **U1 · Docked panels, not blackout modals.** Widgets dock into the RIGHT column as panels (ref-style): the app never dims; the dock holds opened widgets with tab strip (like ref's VOICE/NOTES pair); at most 2 panels visible, rest stay in the rail. `WidgetContainer.jsx` becomes a docked panel host; modal mode removed. Escape/Stop unchanged.
- **U2 · Top bar order.** Toasts drop BELOW the chip row (z-index + offset), never cover Stop/Provider/Backend.
- **U3 · Temp tile honesty.** "Unavailable" becomes a clean muted "No sensor" state (no squished text, no fake number).
- **U4 · De-duplicate tiles.** Bottom CPU/RAM tiles become **Goals / Projects quick-glance** (real open projects + tasks due — data exists) so no information repeats.
- Playwright re-sweep must show: open 5 widgets → app still fully visible behind dock.

### Batch C — Center comes alive (A5 + his "ALL MEANS ALL")
All four hex cards become REAL, wired, action-able (his own look kept):
- **C1 · Memory card** → opens the Memory docked panel (real `manage_memory` lists/recall).
- **C2 · Skills card** → opens a new **Skills panel**: the real 83-tool catalog grouped in 6 domains, each row shows its real permission level; tap = example usage filled in chat input.
- **C3 · Projects card** → opens **Projects panel**: real project tasks (`manage_task`), recent folders, last session focus.
- **C4 · Settings card** → opens **Settings panel**: voice language (the real `/api/voice/language`), Zora opt-ins (`zora.evening_debrief`), personality switch — real GET/POST, saving states truthful.
- **C5 · CHARACTER card (new, ref-style)** — the fifth card is **Zora**: opens her panel (persona summary, locked Demo-1 voice info, evening-debrief opt-in switch, her latest picks). Real config GET/POST behind it.
- **C6 · Core status line** mirrors the voice lifecycle (IDLE/LISTENING/SPEAKING) — already exists, verified in screenshots (SPEAKING shown during briefing).
- Playwright: click each card → correct panel opens with real backend data.

### Batch W — The ref layout, his look (per the layout contract)
- **W1 · Three-column shell.** LEFT: YOUR WORLD column (her picks + System tab) · CENTER: cards + his sphere + Visual Hub · RIGHT: VOICE/NOTES. Grid per ref proportions; his colors, hex cards, fonts — nothing cloned, only arranged.
- **W2 · YOUR WORLD left column.** Her real picks as three tappable cards ("Tap one to talk about it" footer, refresh icon — real `/api/your_world`), System panel becomes the column's second tab.
- **W3 · Right column pair.** VOICE (chat + voice + LOG sub-tab) | NOTES (docked real notes); placeholder "Type to Ultron…"; speaking = voice-channel-style overlay line under the sphere.
- **W4 · Personality-aware theming.** Zora selected → her rose accent on cards/dock/picks (extends the existing theme).
- Playwright: three columns render, picks show real data, tabs switch, Zora theme applies.

### Batch V — Visual Hub: charts, flowcharts, plans (his ask)
- **V1 · Visual Hub panel** replaces the bottom workspace's shell (his Diagram/Write/Sources/Code tabs stay inside it): header "VISUAL HUB · Ready", numbered real suggestions like the ref.
- **V2 · He explains, it draws (SVG, no three.js).** Real drawings from real data:
  - **Flowchart** from his plan/steps (plan_context, routine steps, his typed steps — the Diagram workspace engine extended to flowchart shapes),
  - **Chart** from real system metrics history (`system_metrics` sampled over time; honest "collecting" state until enough samples),
  - **Plan diagram** from goals/tasks (goal → subtasks tree),
  - **Code graph** already exists (semantic_code_graph) — linked in as a suggestion row.
- **V3 · "What do you want to see?" rows** are REAL numbered actions: "Draw today's plan", "Chart this week's task load", "Flowchart my coding mode routine", "Look inside my project graph" — each sends the real structured action; the drawing renders in-hub; download kept.
- **V4 · Voice-driven.** "draw a flowchart of my morning routine" mid-conversation → hub draws while she explains — wired through the existing structured_action path.
- Playwright: each suggestion renders a real SVG from real data; empty states honest.

### Batch D — Dev power: commits, push, TWO GitHub accounts (his ask)
- **D1 · GitHub account profiles.** Config `github_accounts:` list (name + email + which credential/gh-auth to use). New local routes: list/switch active account (reads real `git config`, `gh auth status` when present). All local, zero keys stored by us.
- **D2 · Commit assistant.** From the REAL action journal + `git_status` (changed files, branch) + recent diff stats, he drafts a **good commit message** (conventional-commit style, offline templates + LLM when keys exist); owner approves → `github_integration commit_push` with the chosen account.
- **D3 · Push/PR flow with the right account.** "push this to my work account" → account switch check → confirm card → real push; PR body drafted from today's journal.
- **D4 · "What did I do today?"** — one voice command: journal + commits + tasks closed, spoken briefly (data exists in action_journal + git).
- All through the existing registry path, approval levels unchanged.
- Playwright + backend tests: account switch reflects in the commit command; approval card still gates level-2.

### Batch E — Permanent Playwright guard
- **E1 · `ui_audit/sweep.py` becomes `frontend/e2e/` suite**: main view, every rail widget opens docked (no blackout), every center card opens its panel, Your World renders real data, top-bar never overlapped, push-to-talk prompt appears. Run with one command (`npm run e2e`); failures = screenshots saved.
- **E2 · CI-style gate**: backend pytest + vitest + e2e sweep must all pass before any UI change ships (replaces the manual "prebuilt regen" trap with a script `scripts/ship_ui.sh`).

## 3. Order & promise
**U → C → W → V → D → E.** (U first: the blackout dies; W+V give the ref layout; D is his dev power; E guards it forever.) Each batch: code + tests + Playwright sweep screenshots posted to `/home/user/ui_audit/` + full suites green + prebuilt regenerated (by E2's script once it exists). No new runtime dependencies; no three.js; the sphere stays exactly as it is (he loves it). Voice law untouched.

**Next command:** "Start Batch U" (the blackout dies first), then the ref layout rises on clean ground.
