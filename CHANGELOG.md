# 3.2.2 — Smooth anti-flicker overlays, Watch permission prompt, and minimal monitoring pill

- Play the pop-in entrance animation only on initial mount (`reset` / `askPermission`) rather than replaying `popIn` on every question page navigation (`Page 2..N`).
- Replace full `dot.className` overwrites with incremental `classList.toggle` so the pulsing live status ring never restarts or blinks on progress ticks.
- Diff `.answers` and `.log` updates before mutating DOM children, keep default top-right anchoring stable across text updates without horizontal jitter, and reduce Chromium backdrop-blur compositor flashing during page loads.
- Ask for user confirmation (`Solve for me` / `Skip`) when Workspace **Automatic quiz detection** detects a quiz before sending questions to AI (`ask_before_solve`).
- Transition smoothly after MCQ completion into a minimal animated monitoring capsule pill (`Waiting for next`) across both Workspace Chrome and Chrome/Edge Companion.

# 3.2.1 — Minimal animated quiz-prompt overlay & auto-wait for next

- Hide the companion overlay completely during passive monitoring on non-quiz pages instead of leaving a static monitoring card on screen.
- Pop in a minimal, spring-animated frosted prompt card only when a quiz is detected, asking the user (`Solve for me`) before solving.
- Add animated live status dot, shimmer progress bar, collapsible answers drawer, and smooth 6-second auto-dismiss (`Wait for next`) after completing or stopping an MCQ so the screen clears automatically while waiting for the next quiz.
- Support SPA / same-tab next-quiz transitions via structural quiz digest tracking (`hashDigest`) and route listeners (`popstate` / `hashchange` / URL check) without reshowing already-solved quizzes.
- Upgrade the Workspace Chrome overlay (`styles.css` & `overlay.js`) with the matching minimal animated frosted glass card aesthetic.

# 3.2.0 — Smart quiz intelligence, already-solved detection, and zero-stuck engine

- Skip already-solved, read-only (`review.php` / disabled), and all-saved `summary.php` quizzes, and solve only unanswered questions on partially completed quizzes.
- Persist solved attempts across restarts (`solved_attempts.json` for Workspace, `chrome.storage.local` for Companion).
- Eliminate navigation and provider hangs: single-click Next + DOM fingerprint loop guards, sequential-navigation page-by-page solving, bounded timeouts, and post-click selection verification.
- Harden Gemini and Claude turn isolation (`initial_count`), fast-fail blocker detection (usage limits / login walls / human checks), and ChatGPT Thinking-mode guards.
- Add multi-select checkbox (`question_type: "multi"`) support, cross-provider second-opinion verification on `needs_review` answers, and live batch/verification telemetry.

# 3.1.2 — UX audit fixes, Workspace quick actions, and multi-monitor safety

- Fix `Approve & solve` button mnemonic (`&&`) and make the Manager setup card collapsible so nothing clips at `1160x780`.
- Auto-select awaiting-approval quiz sessions and surface a Workspace banner when Workspace Chrome is connected.
- Add distinct Manager vs Workspace icons, inline Workspace `Refresh` and `Copy answers` actions, and `Tab detected` status badges in Connections.
- Add off-screen window clamping on launch/restore, `Center window on main screen`, and AI configuration status in Settings.

# 3.1.1 — shadcn/ui visual polish across desktop, popup, and browser overlays

- Refine PyQt6 desktop palette, hairline slate borders, KPI Bento cards, data table spacing, focus rings, and destructive Stop styling in `dashboard_window.py` and `agent_manager.py`.
- Redesign browser companion `popup.html` / `popup.js` with a status badge pill, CSS switch toggle, card layout, and Lucide-style icons.
- Upgrade companion glass panel (`panel.js`) and workspace overlay (`styles.css`) with crisp borders, layered shadows, tabular numerals, and clean action hierarchy.

# 3.1.0 — Smart MCQ solving, ChatGPT 2026 support, and Windows app polish

- Update ChatGPT DOM turn/response detection and ProseMirror composer input across both the workspace session pool and the browser companion.
- Add reason-first MCQ prompting, 15-question smart batch chunking, and per-chunk fallback across active AI providers (`ChatGPT`, `Gemini`, `Claude`, API).
- Harden answer matching for curly quotes, dashes, option prefixes, and trailing punctuation while preserving strict ambiguity rejection.
- Fix `stripChoicePrefix()` so numeric/ratio/hyphenated choices (`2.5`, `0.05`, `1:2`, `3-tier`) remain intact, include image `alt` context in question prompts, and broaden universal checkbox/option detection.
- Auto-open `https://chatgpt.com/` when no provider tab is active.
- Improve Inno Setup Windows registration (`UninstallDisplayName`, `App Paths`, and `[UninstallDelete]` cleanup).

# 3.0.0 — Browser companion and native agent manager

- Make the native manager the primary view, with real per-tab counts and approval, pause/resume, and stop controls.
- Add an MV3 Chrome/Edge companion, authenticated native bridge, installer registration, extension assets, and companion ZIP.
- Automatically detect supported quizzes; ask approval before scanning/sending questions or selecting answers.
- Run independent tab agents, limited parallel API jobs, and queued browser AI jobs in separate conversations.
- Add a visible glass panel with phase transitions, reduced-motion support, explanations, copying, dragging, and collapse controls.
- Reject fuzzy/ambiguous matches, malformed/duplicate IDs, and uncertain answers; leave them for review.
- Bind work to the approved quiz scope and fresh option identities. Use Next to preserve multi-page form selections; never submit in companion mode.
- Save and restore everyday-browser tab/pin snapshots from the popup.
- Live provider compatibility/accuracy remain unverified. Browser setup requires loading the unpacked companion once.

# 2.3.0 — Visible interactive session overlay

- Keep the browser panel visible through harvesting, solving, selection, navigation, and completion.
- Add Pause/Resume, Stop, Show question, Copy answers, Collapse/Expand, dragging and keyboard positioning.
- Preserve panel state and selected answers across quiz pages; use generation-aware control bindings for restarted sessions.
- Protect automated option clicks from hitting the overlay, and keep controls reachable in small viewports.
- Synchronize paused state with the desktop and preserve shutdown cleanup during cancellation.

# 2.2.0 — Saved workspaces and automation

- Save and restore local web-tab snapshots while retaining the Chrome profile.
- Add manually started automatic quiz detection alongside selected-tab sessions.
- Detect supported question structures instead of relying only on URL keywords.
- Keep watching after a completed quiz; stop on terminal provider errors.
- Preserve quiz query/hash identities and show restore failures per tab.

# 2.1.0 — Windows desktop refresh

- Replace the decorative command centre with Workspace, Connections, and Settings.
- Add explicit tab selection, Start/Stop, real engine events, persistent window geometry, optional close-to-tray, and single-instance restoration.
- Share one app lifecycle across desktop and tray; leave Chrome open on exit.
- Add an authored multi-resolution icon, executable version metadata, and a bundled GUI entry point.
- Replace source-linked setup with a per-user standalone installer and reproducible Windows build.
- Require a trusted release checksum before launching updates; surface failures in the UI.
- Remove generated confidence percentages and first-option fallback; reject malformed vision coordinates and overlapping screenshot operations.
- Add offline regression checks. Live provider compatibility remains separately unverified.

---

# 📜 HyperSolve Changelog

All notable changes to the **HyperSolve** project will be documented in this file.
This project adheres to [Semantic Versioning](https://semver.org/).

---

## [2.0.0] - 2026-09-10

### 🚀 Highlights
- **Zero API Key Multi-Brain Harvester**: Eliminated mandatory developer API keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`). HyperSolve now harvests and queries active authenticated sessions and cookies from **ChatGPT**, **Google Gemini**, and **Claude** directly over Chrome DevTools Protocol without focus stealing.
- **Native Windows Dynamic Island HUD**: Built an OS-level top-level frosted-glass Dynamic Island pill (PyQt6) that floats above any browser or application.
- **100% Screen Share & Recording Invisibility**: Integrated Windows Display Affinity (`SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)`) making the overlay invisible to Zoom, MS Teams, Google Meet, Discord, and OBS.
- **Universal Multi-Strategy Question Parser**: Zero-selector engine supporting Moodle, Aspirations Institute, Google Forms, Canvas, and Blackboard via native Accessibility Trees (`aria-role`) and structural card heuristics.
- **Ghost Shield**: Neutralizes `visibilitychange`, `blur`, and `hidden` events, preventing LMS proctoring tools from flagging tab switches.
- **Humanized Bézier Mouse Pilot**: Smooth non-linear mouse trajectories for synthetic clicks.
- **Codebase Restructure**: Archived legacy monolithic scripts (`full_auto.py`, `start_all.bat`) to `archive/v1-legacy/` and established clean modular architecture.

---

## [1.0.0] - 2026-09-09

### Initial Release
- Initial proof-of-concept autonomous assessment solver.
- Basic CDP connection and tab switching.
- Prototype CSS selector matching for Moodle quizzes.
