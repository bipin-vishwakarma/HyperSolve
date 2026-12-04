import os
import re
import asyncio
import logging
import sys
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from typing import Dict, List, Optional, Set, Callable, Tuple
from playwright.async_api import Page

# Force UTF-8 on Windows terminal to prevent UnicodeEncodeError
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from hypersolve.core.attempt_store import SolvedAttemptStore
from hypersolve.core.browser import BrowserManager
from hypersolve.parser.a11y_engine import UniversalA11yParser, QuizQuestion, QuizOption
from hypersolve.hud.injector import HUDInjector
from hypersolve.hud.controls import OverlayControls
from hypersolve.stealth.ghost_shield import GhostShield
from hypersolve.injector.synthetic_events import SyntheticInjector
from hypersolve.router.heartbeat import HeartbeatDaemon
from hypersolve.router.brain_router import BrainRouter

class HyperSolveDaemon:
    """
    HyperSolve Central Autonomous Orchestrator.
    Features:
    - Dual-Mode Engine: Interactive Step-by-Step Mode & Multi-Question Batch Mode
    - Ghost Shield: 100% Anti-Proctoring & Tab Switch Neutralizer
    - Closed Shadow-DOM Cyberpunk HUD with Panic Vanish (Ctrl+Shift+X)
    - Background Neural Routing (Zero Tab-Bouncing)
    """

    def __init__(
        self,
        cdp_url: str = "http://127.0.0.1:9222",
        on_status_change: Optional[Callable[[str], None]] = None,
        on_target_attached: Optional[Callable[[str], None]] = None,
        on_solved: Optional[Callable[[int, int, str], None]] = None,
        target_url: Optional[str] = None,
        target_id: Optional[str] = None,
        on_event: Optional[Callable[[str, object], None]] = None,
        ask_before_solve: bool = False,
    ):
        self.browser_manager = BrowserManager(cdp_url)
        self.heartbeat: Optional[HeartbeatDaemon] = None
        self.brain_router: Optional[BrainRouter] = None
        self.attempt_store = SolvedAttemptStore()
        self.completed_attempts: Set[str] = set()
        self.skipped_attempts: Set[str] = set()
        self.ask_before_solve = ask_before_solve
        self._monitoring_announced: bool = False
        self.on_status_change = on_status_change
        self.on_target_attached = on_target_attached
        self.on_solved = on_solved
        self.target_url = target_url
        self.target_id = target_id
        self.on_event = on_event
        self.overlay_controls = OverlayControls(self._emit)

    def _emit(self, kind, payload):
        if kind == "error":
            self.overlay_controls.last_error = payload
        if self.on_event:
            self.on_event(kind, payload)
        if kind == "status" and self.on_status_change:
            self.on_status_change(payload)

    async def start(self):
        """Supervise the selected tab; cancellation always releases resources."""
        self.overlay_controls.owner = asyncio.current_task()
        try:
            while True:
                try:
                    self._emit("status", "Connecting to Chrome…")
                    browser = await self.browser_manager.connect()
                    self.heartbeat = HeartbeatDaemon(browser)
                    await self.heartbeat.start()
                    self.brain_router = BrainRouter(browser)
                    break
                except Exception as exc:
                    self._emit("status", "Browser unavailable. Retrying in 3 seconds.")
                    logging.warning("Browser connection failed: %s", exc)
                    await asyncio.sleep(3)
            while True:
                try:
                    await self._supervisory_cycle()
                    if self.target_url:
                        return
                except Exception:
                    logging.exception("Session cycle failed")
                    self._emit("error", "Session failed. Stop and check the page and AI connection before retrying.")
                    if self.target_url:
                        return
                    await asyncio.sleep(3)
        finally:
            async def cleanup():
                try:
                    await self.overlay_controls.finish()
                finally:
                    try:
                        if self.heartbeat:
                            await self.heartbeat.stop()
                    finally:
                        await self.browser_manager.disconnect()
            cleanup_task = asyncio.create_task(cleanup())
            try:
                await asyncio.shield(cleanup_task)
            except asyncio.CancelledError:
                await cleanup_task
                raise

    async def _supervisory_cycle(self):
        if not self._monitoring_announced:
            self._emit("status", "Watching Chrome for supported questions…")
            print(">>> [MONITORING] Standing by for active assessments...")
            self._monitoring_announced = True

        while True:
            await self.overlay_controls.checkpoint()
            if self.target_url:
                target = await self.browser_manager.find_target_page(self.target_url, self.target_id)
                quiz_tabs = [target] if target else []
                if not quiz_tabs:
                    self._emit("error", "The selected tab moved or closed. Choose the tab again.")
                    return
            else:
                tabs = await self.browser_manager.scan_tabs()
                quiz_tabs = tabs["quiz"]
            # Filter for uncompleted quizzes only (skip persisted solved attempts in watch mode)
            active_quizzes = [
                p for p in quiz_tabs
                if not p.is_closed()
                and self._get_attempt_id(p.url) not in self.completed_attempts
                and self._get_attempt_id(p.url) not in self.skipped_attempts
                and (self.target_url is not None or not self.attempt_store.is_solved(self._get_attempt_id(p.url)))
            ]
            if active_quizzes:
                quiz_tabs = active_quizzes
                break
            await asyncio.sleep(2.5)

        # Active assessment detected
        self._monitoring_announced = False

        # Check AI provider availability (auto-open ChatGPT in the workspace browser if none is open)
        providers = await self.brain_router.session_pool.get_active_providers() if self.brain_router and self.brain_router.session_pool else {}
        has_ai = any(len(p) > 0 for p in providers.values())
        has_api_key = bool(os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY"))

        if not has_ai and not has_api_key and self.brain_router and self.brain_router.session_pool:
            await self.brain_router.session_pool.ensure_default_provider()
            providers = await self.brain_router.session_pool.get_active_providers()
            has_ai = any(len(p) > 0 for p in providers.values())

        if not has_ai and not has_api_key:
            self._emit("error", "No AI provider available. Open and sign in to ChatGPT, Gemini, or Claude.")
            print("\n" + "=" * 65)
            print("  ⚠️  [ATTENTION] No AI provider tab (ChatGPT / Gemini) detected!")
            print("  Please make sure you are LOGGED IN to at least one:")
            print("    - ChatGPT: https://chatgpt.com (Sign in and keep tab open)")
            print("    - Google Gemini: https://gemini.google.com")
            print("=" * 65 + "\n")
            await asyncio.sleep(3)
            return

        # Process each detected quiz tab
        for quiz_page in quiz_tabs:
            await self.overlay_controls.checkpoint()
            if quiz_page.is_closed():
                continue
            attempt_id = self._get_attempt_id(quiz_page.url)
            if attempt_id and (attempt_id in self.completed_attempts or attempt_id in self.skipped_attempts):
                continue
            if self.ask_before_solve and self.target_url is None:
                preview_questions = await self._safe_parse(quiz_page)
                if not preview_questions:
                    continue
                self._emit("status", f"Quiz detected ({len(preview_questions)} visible) — waiting for your approval…")
                decision = await self.overlay_controls.request_approval(quiz_page, len(preview_questions))
                if decision == "ignore":
                    if attempt_id:
                        self.skipped_attempts.add(attempt_id)
                    await HUDInjector.enter_monitoring(quiz_page, "Waiting for next")
                    continue
                if decision != "approve":
                    continue
            await self._solve_quiz_tab(quiz_page)
            if self.target_url:
                return

        print("[STANDBY] Assessment cycle complete. Standing by for next quiz...\n")
        self._monitoring_announced = False

    def _get_attempt_id(self, url: str) -> Optional[str]:
        m = re.search(r'attempt=(\d+)', url)
        if m:
            return url.split("?")[0] + "?attempt=" + m.group(1)
        parsed = urlparse(url)
        query = parse_qs(parsed.query, keep_blank_values=True)
        query.pop("page", None)
        fragment = parsed.fragment if parsed.fragment.startswith(("/", "!")) else ""
        return urlunparse(parsed._replace(query=urlencode(sorted(query.items()), doseq=True), fragment=fragment))

    def _match_option(self, target_answer: str, options: List[QuizOption]) -> Optional[QuizOption]:
        from hypersolve.companion.answers import match_choice
        index = match_choice(target_answer, [option.text for option in options])
        return options[index] if index is not None else None

    @staticmethod
    def _match_options(target_answer, options: List[QuizOption], is_multi: bool = False) -> List[QuizOption]:
        from hypersolve.companion.answers import match_choice, match_choices
        texts = [option.text for option in options]
        if is_multi:
            indices = match_choices(target_answer, texts)
            return [options[i] for i in indices] if indices else []
        if isinstance(target_answer, list) and target_answer:
            target_answer = target_answer[0]
        idx = match_choice(target_answer, texts)
        return [options[idx]] if idx is not None else []

    @staticmethod
    def _page_signature(questions: List[QuizQuestion]) -> str:
        return "|".join(
            f"{q.text.strip().lower()}::{'~'.join(o.text.strip().lower() for o in q.options)}"
            for q in questions
        )

    async def _safe_parse(self, page: Page) -> List[QuizQuestion]:
        return await asyncio.wait_for(UniversalA11yParser.parse_page(page), timeout=8)

    async def _advance_next_page(self, page: Page, next_btn, before_sig: str) -> bool:
        """Click Next once (never double-click) and wait for URL or DOM question change."""
        try:
            if not await next_btn.is_enabled():
                return False
        except Exception:
            return False
        before_url = page.url
        await self.overlay_controls.checkpoint()
        try:
            await next_btn.click(timeout=5000)
        except Exception:
            return False
        deadline = asyncio.get_running_loop().time() + 10.0
        while asyncio.get_running_loop().time() < deadline:
            await self.overlay_controls.checkpoint()
            await asyncio.sleep(0.18)
            try:
                if page.url != before_url:
                    await page.wait_for_load_state("domcontentloaded", timeout=4000)
                parsed = await self._safe_parse(page)
                if parsed and self._page_signature(parsed) != before_sig:
                    return True
            except Exception:
                pass
        return False

    @staticmethod
    async def _is_summary_all_answered(page: Page) -> bool:
        if "summary.php" not in page.url:
            return False
        try:
            return await asyncio.wait_for(page.evaluate(r"""() => {
                const table = document.querySelector('#quiz-attempt-summary, .quizsummaryofattempt, table.quizsummaryofattempt');
                if (!table) return false;
                const text = (table.innerText || '').toLowerCase();
                if (!text.trim()) return false;
                if (text.includes('not yet answered')) return false;
                return text.includes('answer saved') || text.includes('complete');
            }"""), timeout=3)
        except Exception:
            return False

    @staticmethod
    async def _is_sequential_quiz(page: Page) -> bool:
        try:
            return await asyncio.wait_for(page.evaluate(r"""() => {
                const qnButtons = Array.from(document.querySelectorAll('.qnbutton'));
                if (qnButtons.length > 1) {
                    const hasAnyLink = qnButtons.some(btn => btn.tagName === 'A' && btn.getAttribute('href') && !btn.classList.contains('blocked'));
                    if (!hasAnyLink) return true;
                }
                return false;
            }"""), timeout=3)
        except Exception:
            return False

    async def _inject_question(self, page: Page, q: QuizQuestion, target_answer, brain_used: str,
                               display_id: int, done_count: int, total_count: int) -> Tuple[int, int]:
        """Inject single or multi-select answer for one question; returns (injected_delta, verified_delta)."""
        is_multi = getattr(q, "question_type", "single") == "multi"
        matched_opts = self._match_options(target_answer, q.options, is_multi)
        if not matched_opts:
            return 0, 0
        await self.overlay_controls.checkpoint()
        injected = 0
        verified = 0
        for opt in matched_opts:
            if opt.is_checked:
                verified = 1 if not is_multi else verified
                continue
            ok = await SyntheticInjector.select_option(page, opt.ref_id, opt.index)
            if not ok:
                self._emit("status", f"Could not select question {display_id}; skipped.")
                return 0, 0
            injected = 1
        if injected == 0 and all(opt.is_checked for opt in matched_opts):
            verified = 1
        answer_label = "; ".join(opt.text for opt in matched_opts)
        await HUDInjector.lock_answer(page, q.dom_id or "", matched_opts[0].ref_id, None, brain_used, display_id, answer_label)
        self._emit("answer", {"id": display_id, "answer": answer_label, "done": done_count + (1 if (injected or verified) else 0), "total": total_count})
        return injected, verified

    async def _solve_sequential_quiz(self, page: Page, attempt_id: Optional[str]):
        """Page-by-page solve & inject for sequential quizzes that forbid backward navigation."""
        page_num = 1
        total_done = 0
        total_seen = 0
        brains: List[str] = []
        seen_sigs: Set[str] = set()
        while page_num <= 50:
            await self.overlay_controls.checkpoint()
            await GhostShield.arm(page)
            questions_on_page = await self._safe_parse(page)
            if not questions_on_page:
                break
            sig = self._page_signature(questions_on_page)
            if sig in seen_sigs:
                break
            seen_sigs.add(sig)
            if all(getattr(q, "is_readonly", False) for q in questions_on_page):
                self._emit("error", "This quiz is already submitted / read-only.")
                return
            total_seen += len(questions_on_page)
            unanswered = [q for q in questions_on_page if not getattr(q, "is_answered", False)]
            if unanswered:
                for idx, q in enumerate(unanswered, start=1):
                    q.id = idx
                self._emit("status", f"Sequential page {page_num}: solving {len(unanswered)} question(s)…")
                await HUDInjector.update_stats(page, total_done, total_seen, status=f"SOLVING P.{page_num}")
                answers, brain_used = await self.brain_router.solve_batch(
                    unanswered,
                    on_status=lambda msg: self._emit("status", msg),
                    checkpoint_cb=self.overlay_controls.checkpoint,
                )
                if not answers:
                    self._emit("error", "AI returned no usable answers. Check sign-in and provider tab, then retry.")
                    return
                if brain_used not in brains:
                    brains.append(brain_used)
                for q in unanswered:
                    ans = answers.get(str(q.id))
                    if ans:
                        inj, ver = await self._inject_question(page, q, ans, brain_used, q.id, total_done, total_seen)
                        total_done += (inj + ver)
            else:
                total_done += len(questions_on_page)
            next_btn = page.locator('input.mod_quiz-next-nav:not([value*="Finish"]), input[value*="Next"]:not([value*="Finish"]), button:has-text("Next Question"), button:has-text("Next page"), button:has-text("Next")').first
            if await next_btn.count() > 0 and await next_btn.is_visible():
                if not await self._advance_next_page(page, next_btn, sig):
                    break
                page_num += 1
            else:
                break
        brain_summary = " + ".join(brains) if brains else "Already answered"
        await HUDInjector.update_stats(page, total_done, total_seen, status="ALL COMPLETE", brain=brain_summary)
        if self.target_url is None:
            await HUDInjector.complete_watch(page)
        self._emit("complete", {"done": total_done, "total": total_seen, "brain": brain_summary})
        if attempt_id:
            self.completed_attempts.add(attempt_id)
            self.attempt_store.mark_solved(attempt_id, total=total_seen)

    async def _solve_quiz_tab(self, page: Page):
        await self.overlay_controls.checkpoint()
        attempt_id = self._get_attempt_id(page.url)
        if attempt_id and attempt_id in self.completed_attempts:
            await asyncio.sleep(2)
            return

        if "/mod/quiz/review.php" in page.url.lower():
            self._emit("error", "This quiz is already submitted / read-only.")
            return

        if await self._is_summary_all_answered(page):
            self._emit("status", "Quiz summary shows all questions already answered — skipped.")
            if attempt_id:
                self.completed_attempts.add(attempt_id)
                self.attempt_store.mark_solved(attempt_id)
            self._emit("complete", {"done": 0, "total": 0, "brain": "Already answered"})
            return

        # Check if page has any questions or is just view.php
        initial_questions = await self._safe_parse(page)
        if not initial_questions:
            if "attempt.php" not in page.url:
                self._emit("error", "No supported questions found. Open the question page and try again.")
                await asyncio.sleep(2)
                return
            await asyncio.sleep(1)
            initial_questions = await self._safe_parse(page)
            if not initial_questions:
                self._emit("error", "No supported questions found on this page. Wait for the page to load, then retry.")
                print("[WAIT] No quiz questions found on this page yet (waiting for attempt to load)...")
                await asyncio.sleep(2)
                return

        if all(getattr(q, "is_readonly", False) for q in initial_questions):
            self._emit("error", "This quiz is already submitted / read-only.")
            return

        self._emit("status", "Reading questions from the selected tab…")
        print(f"\n[TARGET ATTACHED] {page.url[:75]}...")
        if self.on_target_attached:
            try:
                self.on_target_attached(page.url)
            except Exception:
                pass
        await GhostShield.arm(page)
        await self.overlay_controls.attach(page)
        await HUDInjector.update_stats(page, 0, 0, status="STARTING SURVEY")

        if await self._is_sequential_quiz(page):
            await self._solve_sequential_quiz(page, attempt_id)
            return

        # -------------------------------------------------------------
        # PHASE 1: Rapid Multi-Page Survey & Question Harvesting
        # -------------------------------------------------------------
        u = urlparse(page.url)
        q_params = parse_qs(u.query)
        if 'summary.php' in u.path or ('page' in q_params and q_params['page'] != ['0']):
            q_params['page'] = ['0']
            new_path = u.path.replace('summary.php', 'attempt.php')
            first_url = urlunparse((u.scheme, u.netloc, new_path, u.params, urlencode(q_params, doseq=True), u.fragment))
            print("[SURVEY] Rewinding to Page 1 to harvest all questions...")
            try:
                await self.overlay_controls.checkpoint()
                await page.goto(first_url, wait_until="domcontentloaded", timeout=12000)
                await asyncio.sleep(0.4)
            except Exception:
                pass

        print("\n=======================================================")
        print("  ⚡ PHASE 1: Rapid Assessment Survey & Question Harvest ⚡")
        print("=======================================================")
        harvested_questions: List[QuizQuestion] = []
        seen_page_sigs: Set[str] = set()
        page_num = 1
        max_pages = 50

        while page_num <= max_pages:
            await self.overlay_controls.checkpoint()
            await GhostShield.arm(page)
            print(f"  [HARVEST] Scraping Page {page_num}...")
            await HUDInjector.update_stats(page, len(harvested_questions), 0, status=f"HARVEST P.{page_num}")

            questions_on_page = await self._safe_parse(page)
            page_sig = self._page_signature(questions_on_page)
            if page_sig and page_sig in seen_page_sigs:
                print(f"  [HARVEST] Page {page_num} repeated; stopping survey cleanly.")
                break
            if page_sig:
                seen_page_sigs.add(page_sig)

            for q in questions_on_page:
                await self.overlay_controls.checkpoint()
                await HUDInjector.start_scan(page, q.dom_id or "")
                if not any(hq.text.strip().lower() == q.text.strip().lower() for hq in harvested_questions):
                    q.id = len(harvested_questions) + 1
                    harvested_questions.append(q)
                    print(f"    + Q{q.id}: {q.text[:65]}... ({len(q.options)} choices)")
                    await HUDInjector.update_stats(page, len(harvested_questions), 0, status=f"HARVEST P.{page_num}")

            finish_btn = page.locator('input[value*="Finish attempt"], button:has-text("Finish attempt")').first
            if await finish_btn.count() > 0 and await finish_btn.is_visible():
                print(f"  [HARVEST] Reached final page ({page_num}). Total questions: {len(harvested_questions)}")
                break

            next_btn = page.locator('input.mod_quiz-next-nav:not([value*="Finish"]), input[value*="Next"]:not([value*="Finish"]), button:has-text("Next Question"), button:has-text("Next page"), button:has-text("Next")').first
            if await next_btn.count() > 0 and await next_btn.is_visible():
                if not await self._advance_next_page(page, next_btn, page_sig):
                    break
                page_num += 1
            else:
                break

        if not harvested_questions:
            self._emit("error", "No questions could be read from this page.")
            print("[WARN] No quiz questions found during survey.")
            await asyncio.sleep(2)
            return

        if all(getattr(q, "is_readonly", False) for q in harvested_questions):
            self._emit("error", "This quiz is already submitted / read-only.")
            return

        self._emit("questions", [{"id": q.id, "text": q.text} for q in harvested_questions])

        unanswered_questions = [q for q in harvested_questions if not getattr(q, "is_answered", False)]
        if not unanswered_questions:
            done_count = len(harvested_questions)
            for q in harvested_questions:
                checked_texts = [opt.text for opt in q.options if opt.is_checked]
                if checked_texts:
                    self._emit("answer", {"id": q.id, "answer": "; ".join(checked_texts), "done": done_count, "total": done_count})
            msg = f"All {done_count} questions are already answered — skipped solving."
            self._emit("status", msg)
            await HUDInjector.update_stats(page, done_count, done_count, status="ALL COMPLETE", brain="Already answered")
            if self.target_url is None:
                await HUDInjector.complete_watch(page)
            self._emit("complete", {"done": done_count, "total": done_count, "brain": "Already answered"})
            if attempt_id:
                self.completed_attempts.add(attempt_id)
                self.attempt_store.mark_solved(attempt_id, total=done_count)
            return

        already_answered_count = len(harvested_questions) - len(unanswered_questions)
        if already_answered_count > 0:
            self._emit("status", f"Skipped {already_answered_count} already-answered; solving {len(unanswered_questions)} remaining…")
        else:
            self._emit("status", "Waiting for the AI response…")
        print(f"\n[SURVEY COMPLETE] Harvested {len(harvested_questions)} ({len(unanswered_questions)} unanswered) across {page_num} page(s)!")

        # -------------------------------------------------------------
        # PHASE 2: Chunked AI Solution & Cross-Provider Verification
        # -------------------------------------------------------------
        print("\n=======================================================")
        print(f"  🧠 PHASE 2: Querying AI Brain ({len(unanswered_questions)} questions) 🧠")
        print("=======================================================")
        await HUDInjector.update_stats(page, already_answered_count, len(harvested_questions), status="ROUTING TO AI")

        await self.overlay_controls.checkpoint()
        # Map unsolved questions onto fresh sequential 1..K IDs for BrainRouter, then map back to harvested q.id
        id_map = {}
        solve_payload: List[QuizQuestion] = []
        for idx, q in enumerate(unanswered_questions, start=1):
            id_map[str(idx)] = q.id
            solve_payload.append(QuizQuestion(
                id=idx, text=q.text, options=q.options, is_answered=q.is_answered,
                dom_id=q.dom_id, question_type=getattr(q, "question_type", "single"), is_readonly=q.is_readonly
            ))

        raw_answers, brain_used = await self.brain_router.solve_batch(
            solve_payload,
            on_status=lambda msg: self._emit("status", msg),
            checkpoint_cb=self.overlay_controls.checkpoint,
        )
        await self.overlay_controls.checkpoint()
        if not raw_answers:
            self._emit("error", "AI returned no usable answers. Check sign-in, usage limits, and the provider tab, then retry.")
            print(f"[ERROR] AI session returned no valid answers ({brain_used}).")
            await HUDInjector.update_stats(page, already_answered_count, len(harvested_questions), status="AI FAILED", brain=brain_used)
            await asyncio.sleep(3)
            return

        answers = {str(id_map[k]): v for k, v in raw_answers.items() if k in id_map}
        await HUDInjector.update_stats(page, already_answered_count, len(harvested_questions), status="SELECTING", brain=brain_used)
        print(f"[AI SUCCESS] Received answers from {brain_used} ({len(answers)} solutions)!")

        # -------------------------------------------------------------
        # PHASE 3: Fast Sequential Injection & Verification
        # -------------------------------------------------------------
        print("\n=======================================================")
        print("  🎯 PHASE 3: Fast Answer Injection & DOM Verification 🎯")
        print("=======================================================")

        u = urlparse(page.url)
        q_params = parse_qs(u.query)
        if page_num > 1 or 'summary.php' in u.path:
            q_params['page'] = ['0']
            new_path = u.path.replace('summary.php', 'attempt.php')
            first_url = urlunparse((u.scheme, u.netloc, new_path, u.params, urlencode(q_params, doseq=True), u.fragment))
            print("  [NAVIGATION] Returning to Page 1 to inject verified answers...")
            try:
                await self.overlay_controls.checkpoint()
                await page.goto(first_url, wait_until="domcontentloaded", timeout=12000)
                await asyncio.sleep(0.4)
            except Exception:
                pass

        inject_page = 1
        total_injected = 0
        total_verified = already_answered_count
        seen_inject_sigs: Set[str] = set()

        while inject_page <= max_pages:
            await self.overlay_controls.checkpoint()
            await GhostShield.arm(page)
            await HUDInjector.update_stats(page, total_injected + total_verified, len(harvested_questions), status=f"SELECTING P.{inject_page}", brain=brain_used)
            print(f"  [INJECT] Processing Page {inject_page}...")

            questions_on_page = await self._safe_parse(page)
            inject_sig = self._page_signature(questions_on_page)
            if inject_sig and inject_sig in seen_inject_sigs:
                break
            if inject_sig:
                seen_inject_sigs.add(inject_sig)

            for q in questions_on_page:
                await self.overlay_controls.checkpoint()
                await HUDInjector.start_scan(page, q.dom_id or "")
                matching_hq = next((hq for hq in harvested_questions if hq.text.strip().lower() == q.text.strip().lower()), None)
                if not matching_hq:
                    continue

                target_answer = answers.get(str(matching_hq.id))
                if not target_answer:
                    continue

                inj, ver = await self._inject_question(
                    page, q, target_answer, brain_used, matching_hq.id,
                    total_injected + total_verified, len(harvested_questions)
                )
                total_injected += inj
                total_verified += ver

                await HUDInjector.update_stats(
                    page, total_injected + total_verified, len(harvested_questions),
                    status="INJECTING", brain=brain_used
                )

            finish_btn = page.locator('input[value*="Finish attempt"], button:has-text("Finish attempt")').first
            if await finish_btn.count() > 0 and await finish_btn.is_visible():
                print(f"\n=======================================================")
                print(f"  🎉 ASSESSMENT COMPLETE: {total_injected} injected, {total_verified} verified.")
                print(f"  Total: {total_injected + total_verified}/{len(harvested_questions)} questions solved!")
                print(f"  Advancing to Summary & Review Screen...")
                print(f"=======================================================\n")
                await HUDInjector.update_stats(
                    page, total_injected + total_verified, len(harvested_questions),
                    status="ALL COMPLETE", brain=brain_used
                )
                if self.on_solved:
                    try:
                        self.on_solved(total_injected + total_verified, len(harvested_questions), brain_used)
                    except Exception:
                        pass
                await self.overlay_controls.checkpoint()
                try:
                    await finish_btn.click(timeout=5000)
                    await page.wait_for_load_state("domcontentloaded", timeout=6000)
                except Exception:
                    pass
                break

            next_btn = page.locator('input.mod_quiz-next-nav:not([value*="Finish"]), input[value*="Next"]:not([value*="Finish"]), button:has-text("Next Question"), button:has-text("Next page"), button:has-text("Next")').first
            if await next_btn.count() > 0 and await next_btn.is_visible():
                if not await self._advance_next_page(page, next_btn, inject_sig):
                    break
                inject_page += 1
            else:
                break

        await HUDInjector.update_stats(page, total_injected + total_verified, len(harvested_questions), status="ALL COMPLETE", brain=brain_used)
        if self.target_url is None:
            await HUDInjector.complete_watch(page)
        self._emit("complete", {"done": total_injected + total_verified,
                                "total": len(harvested_questions), "brain": brain_used})
        if attempt_id:
            self.completed_attempts.add(attempt_id)
            self.attempt_store.mark_solved(attempt_id, total=len(harvested_questions))
            print(f"[REGISTERED] Attempt {attempt_id} locked as completed. Standing by.\n")
