<div align="center">

# HyperSolve

**Native Windows quiz assistant with a minimal animated browser prompt, per-tab Chrome/Edge agents, and multi-provider AI routing.**

[![Release](https://img.shields.io/badge/Release-v3.2.2-3759dc?style=flat-square)](https://github.com/bipin-vishwakarma/HyperSolve/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64-0f172a?style=flat-square)](https://github.com/bipin-vishwakarma/HyperSolve/releases)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776ab?style=flat-square)](https://www.python.org/)
[![UI](https://img.shields.io/badge/Desktop-PyQt6-41cd52?style=flat-square)](https://riverbankcomputing.com/software/pyqt/)
[![Extension](https://img.shields.io/badge/Browser-MV3%20Companion-2563eb?style=flat-square)](#everyday-chrome-and-edge-companion)
[![License](https://img.shields.io/badge/License-MIT-64748b?style=flat-square)](LICENSE)

</div>

---

## Overview

HyperSolve combines a native **PyQt6 Windows Manager**, an **MV3 Chrome/Edge Browser Companion**, and a **Dedicated Playwright Workspace Browser** to detect supported assessments, ask your permission before sending anything to AI, verify exact answer choices, and leave results cleanly ready for review.

---

## Key Features

### Two Solving Workflows
- **Everyday Chrome & Edge Companion (MV3 + Native Bridge):** Runs in your regular browser via an authenticated loopback endpoint and Windows Native Messaging allowlist. Every tab runs its own independent agent with Pause, Resume, Stop, and saved tab/pin workspace snapshots. Companion mode never clicks Finish or Submit.
- **Dedicated Workspace Chrome (CDP + Playwright):** Launches an isolated Chrome profile from **Connections → Open workspace browser** with **Selected tab** and **Automatic quiz detection** (Watch) modes, live question/answer cards, activity logs, **Copy answers**, and local `workspace.json` tab snapshots.

### Minimal Animated Quiz Prompt & `Waiting for next` Pill
- **Permission-first pop-in:** Silent on ordinary pages; pops in a frosted-glass card when a quiz is detected asking **“Found N question(s). Want me to solve this quiz for you?”** with **`Solve for me`**, **`Skip` / `Ignore`**, and **`Later`**. Works in both **Chrome/Edge Companion** and **Workspace Watch mode**.
- **Smooth & flicker-free:** Plays entrance animations only on initial detection rather than re-animating across multi-page **Next** loads (`Page 2..N`), updates status indicators incrementally, and avoids layout jitter.
- **Auto standby after completion:** After finishing a quiz, displays **`Completed` / `Ready to review`** briefly (pausing while you hover or inspect answers) before collapsing into a compact animated **`Waiting for next`** pill so you can jump straight into your next quiz.

### Smart Quiz Detection & Anti-Stall Engine
- **Already-solved, review & read-only skipping:** Automatically skips Moodle review pages (`/mod/quiz/review.php`), disabled/read-only quiz inputs, all-saved Moodle `summary.php` tables, single-page quizzes where every question is already answered, and previously completed attempts persisted locally (`solved_attempts.json` / `chrome.storage.local` `solvedScopes`).
- **Partial-quiz resume:** Detects answered items on partially completed quizzes and sends only the remaining unanswered questions to AI.
- **Anti-stall pagination & sequential solving:** Supports sequential one-way Moodle quizzes, single-click **Next** advancement with DOM-fingerprint loop guards (`seen_page_sigs`), SPA route listeners (`popstate` / `hashchange`), and bounded timeouts so navigation never hangs.
- **Single & multi-select matching:** Universal adapters for QCard, Moodle, Google Forms, and DOM/ARIA fallbacks preserving numeric/ratio/hyphenated options (`2.5`, `1:2`, `3-tier`), image `alt` context, checkbox multi-select (`question_type: "multi"`), and post-click checked-state verification.

### Multi-Provider AI Routing & Verification
- **API keys or signed-in browser tabs:** Uses `OPENAI_API_KEY` / `GEMINI_API_KEY` when configured (up to 3 concurrent companion slots), or routes through your signed-in **ChatGPT**, **Google Gemini**, and **Claude** tabs in separate isolated conversations—no API key required.
- **Reason-first chunking & second-opinion checks:** Splits large assessments into 15-question structured JSON batches with per-chunk provider fallback, strict ambiguity rejection (leaving uncertain items flagged for review instead of guessing), and cross-provider second-opinion verification on uncertain answers.
- **Provider session guards:** Enforces turn-count isolation (`initial_count`) so stale responses are never read, ChatGPT Thinking-mode waits, and fast-fail detection for rate limits, login walls, or human verification checks.

### Native Windows Manager & OTA Updates
- **Manager, Workspace, Connections & Settings:** Live KPI counters (*Working*, *Awaiting approval*, *Answers selected*, *Needs review*), one-click **Open extension folder** and **Repair browser connection**, multi-monitor window clamping, optional close-to-tray (`--tray`), and SHA-256 verified OTA updates via GitHub Releases (`latest.json`).

---

## Quick Start

### 1. Install on Windows
Download and run **`HyperSolve-Setup-v3.2.2.exe`** from the [Releases](https://github.com/bipin-vishwakarma/HyperSolve/releases/latest) page (`per-user`, no administrator privileges required). Python, the native messaging bridge, and the unpacked companion extension are bundled.

### 2. Everyday Chrome and Edge Companion (Recommended)
1. Open **HyperSolve** (`Manager` registers the native messaging bridge automatically).
2. Click **Companion setup → Open extension folder**.
3. Open `chrome://extensions` or `edge://extensions`, enable **Developer mode**, click **Load unpacked**, and select `browser-extension`. Keep the unpacked folder in its installed location.
4. Click the HyperSolve extension icon and choose **Connect Windows manager** (reload open quiz/provider tabs once if needed).
5. Open any supported quiz—a glass card pops up asking **`Solve for me`**. Sign in to ChatGPT, Gemini, or Claude first (or configure `OPENAI_API_KEY` / `GEMINI_API_KEY`).

### 3. Dedicated Workspace Browser (Alternative)
1. Open **Connections → Open workspace browser** (requires Google Chrome).
2. Sign in to **ChatGPT**, **Gemini**, or **Claude**, then open your quiz in the same browser.
3. In **Workspace**, choose **Selected tab — run once** (and click **Start session**) or **Automatic quiz detection — watch open tabs** (and click **Start automation**).

---

## In-Page Overlay Controls

- **`Solve for me` / `Skip` / `Later`:** Approves, skips, or tucks away a detected quiz prompt before any questions leave the page.
- **`Pause` / `Resume`:** Holds the next page action (in-flight AI requests finish safely).
- **`Stop`:** Cancels the active session on that tab (or stops Watch mode).
- **`Show question` & `Copy answers`:** Scrolls to the active question or copies selected answers and explanations.
- **`Collapse` / `Expand` & `Wait for next`:** Minimizes between the full card and the pulsing **`Waiting for next`** capsule pill. Drag the header (or focus it and use arrow keys) to reposition.

---

## Run from Source & Configuration

Requirements: **Windows x64** and **Python 3.12+**.

```powershell
python -m pip install -r requirements.txt
python main.py
```

- **Convenience launchers:** `run_dashboard.bat` and `run_tray.bat`. Engine CLI mode: `python main.py --engine`. Legacy desktop HUD entry point: `desktop_main.py`.
- **Optional API keys:** Set `GEMINI_API_KEY` and/or `OPENAI_API_KEY` (and optional `HYPERSOLVE_GEMINI_MODEL` / `HYPERSOLVE_OPENAI_MODEL` overrides) in your environment and restart HyperSolve. API keys are never stored in the browser extension or app config.
- **Data directory:** Profiles, workspace snapshots (`workspace.json`), solved attempt history (`solved_attempts.json`), and logs live under `%LOCALAPPDATA%\HyperSolve` (updates and uninstall preserve user data).

---

## Build Standalone Installer

Requires Python dependencies above plus **PyInstaller** and **Inno Setup 6**:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1
```

This runs the unit test suite, renders the app icon, builds `dist/HyperSolve/`, verifies startup via `smoke_packaged.py`, packages `HyperSolve-Setup-v3.2.2.exe` and the companion ZIP into `dist_installer/`, and generates `dist_installer/latest.json` with SHA-256 checksums.

---

## Verify

```powershell
python -m unittest discover -s tests -v
python scripts/smoke_companion.py
python scripts/smoke_overlay.py
python scripts/smoke_browser.py
```

Browser smokes require `python -m playwright install chromium` (plus a built `dist/HyperSolve/` for `smoke_companion.py` and Google Chrome for `smoke_overlay.py` / `smoke_browser.py`).

---

## Notes & Limitations

- Compatibility and answer accuracy depend on the quiz DOM and AI provider; no accuracy percentage, universal site compatibility, or stealth/undetectability claim is made.
- Internal browser pages, incognito tabs, and cross-origin embedded quiz iframes are excluded from companion monitoring.
- Detection alone does not verify provider sign-in; rate limits or login prompts still require user attention.
- The Windows installer (`HyperSolve-Setup-v3.2.2.exe`) is currently unsigned (no Authenticode certificate configured).
