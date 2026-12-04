import asyncio
import re
import os
import json
from typing import Dict, List, Optional, Any, Tuple
from playwright.async_api import Page, Browser

class SessionPool:
    """
    Manages active authenticated AI web sessions (ChatGPT, Gemini, Claude)
    via background CDP tab contexts without stealing foreground window focus
    and requiring ZERO API keys or developer credentials.
    """

    def __init__(self, browser: Browser):
        self.browser = browser

    async def get_active_providers(self) -> Dict[str, List[Page]]:
        """Scans all open tabs and categorizes active AI providers."""
        providers: Dict[str, List[Page]] = {
            "chatgpt": [],
            "gemini": [],
            "claude": []
        }
        for ctx in self.browser.contexts:
            for page in ctx.pages:
                url = page.url.lower()
                if "chatgpt.com" in url or "chat.openai.com" in url:
                    providers["chatgpt"].append(page)
                elif "gemini.google.com" in url:
                    providers["gemini"].append(page)
                elif "claude.ai" in url:
                    providers["claude"].append(page)
        return providers

    async def ensure_default_provider(self, url: str = "https://chatgpt.com/") -> Optional[Page]:
        """Open a background provider tab in the connected browser if none exists."""
        providers = await self.get_active_providers()
        for pages in providers.values():
            if pages:
                return pages[0]
        if not self.browser or not self.browser.contexts:
            return None
        try:
            page = await self.browser.contexts[0].new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=20000)
            return page
        except Exception as e:
            print(f"[SESSION POOL] Could not open provider tab: {e}")
            return None

    @staticmethod
    async def _detect_blocker(page: Page) -> Optional[str]:
        """Return a short reason if the provider page shows a login wall, captcha, or rate limit."""
        try:
            blocker_loc = page.locator(
                '[role="alert"], [class*="error" i], [class*="limit" i], [data-testid*="auth" i]'
            )
            count = await blocker_loc.count()
            if count > 0:
                sample = (await blocker_loc.first.inner_text(timeout=500)).strip()
                low = sample.lower()
                if any(tok in low for tok in ("usage limit", "rate limit", "too many requests", "try again later", "log in", "sign in", "verify you are human")):
                    return sample[:160]
        except Exception:
            pass
        return None

    async def query_chatgpt_background(
        self, page: Page, prompt: str, image_path: Optional[str] = None,
        timeout_seconds: int = 120, expected_count: int = 1, checkpoint_cb=None
    ) -> Optional[str]:
        """
        Executes a prompt query against a background ChatGPT tab WITHOUT bringing it to front.
        Optionally attaches an image/screenshot without requiring OpenAI Vision API keys.
        Waits for full batch JSON completion when expected_count > 1.
        """
        try:
            # Dismiss any blocking welcome modals or cookies
            for dismiss_sel in ['button:has-text("Stay logged out")', 'button[aria-label="Close"]', 'button:has-text("Dismiss")']:
                btn = page.locator(dismiss_sel)
                if await btn.count() > 0 and await btn.first.is_visible():
                    try:
                        await btn.first.click(timeout=1000)
                    except Exception:
                        pass

            # Check if login is required
            login_btn = page.locator('button:has-text("Log in"), a[href*="login"]')
            textarea = page.locator('#prompt-textarea, div[contenteditable="true"]')
            if await textarea.count() == 0 and await login_btn.count() > 0:
                print("[SESSION POOL] ChatGPT tab is open, but NOT logged in. Please sign in!")
                return None

            await textarea.first.wait_for(state='visible', timeout=8000)

            count_js = r"""() => {
                const turnSel = '[data-chatgpt-assistant-response], [data-message-author-role="assistant"], [class*="DilResponseRoot"], [class*="response-root"], div[class*="agent-turn"]';
                let els = Array.from(document.querySelectorAll(turnSel)).filter(el => !el.parentElement?.closest(turnSel));
                if (els.length === 0) {
                    const bodySel = '[data-dil-response], [data-markdown-text-style="assistant-message"], [data-response-body], .markdown';
                    els = Array.from(document.querySelectorAll(bodySel)).filter(el => !el.parentElement?.closest(bodySel));
                }
                return els.length;
            }"""

            extract_js = r"""(initialCount) => {
                const turnSel = '[data-chatgpt-assistant-response], [data-message-author-role="assistant"], [class*="DilResponseRoot"], [class*="response-root"], div[class*="agent-turn"]';
                let els = Array.from(document.querySelectorAll(turnSel)).filter(el => !el.parentElement?.closest(turnSel));
                if (els.length === 0) {
                    const bodySel = '[data-dil-response], [data-markdown-text-style="assistant-message"], [data-response-body], .markdown';
                    els = Array.from(document.querySelectorAll(bodySel)).filter(el => !el.parentElement?.closest(bodySel));
                }
                if (els.length > initialCount) {
                    const latest = els[els.length - 1];
                    const inner = latest.querySelector('[data-dil-response], [data-markdown-text-style="assistant-message"], [data-response-body], .markdown');
                    return (inner || latest).innerText;
                }
                const codeEls = Array.from(document.querySelectorAll('pre, code, [class*="TextBase"]'));
                if (els.length === 0) {
                    for (let i = codeEls.length - 1; i >= 0; i--) {
                        const t = codeEls[i].innerText;
                        if (t && t.includes('{') && t.includes('}')) return t;
                    }
                }
                return null;
            }"""

            # Record existing assistant turns before sending prompt
            initial_count = await page.evaluate(count_js)

            # Optional image upload via file input
            if image_path and os.path.isfile(image_path):
                file_input = page.locator('input[type="file"]')
                if await file_input.count() > 0:
                    await file_input.first.set_input_files(image_path)
                    await asyncio.sleep(1.5)

            # Fill prompt & submit
            target_editor = textarea.first
            await target_editor.click()
            await target_editor.fill(prompt)

            send_btn = page.locator('button[data-testid="send-button"], button[aria-label*="Send" i]').first
            sent = False
            for _ in range(10):
                await asyncio.sleep(0.2)
                if await send_btn.count() > 0 and await send_btn.is_enabled():
                    await send_btn.click()
                    sent = True
                    break
            if not sent:
                await target_editor.press('Enter')

            # Wait for generation to start and complete within one bounded deadline
            stop_selector = 'button[data-testid="stop-button"], button[aria-label*="Stop" i]'
            start_t = asyncio.get_running_loop().time()
            deadline = start_t + timeout_seconds
            for _ in range(16):
                if await page.locator(stop_selector).count() > 0 or (await page.evaluate(count_js)) > initial_count:
                    break
                await asyncio.sleep(0.5)

            # Poll until full batch JSON is found or response stabilizes after streaming ends
            last_text = ""
            stable_ticks = 0
            while asyncio.get_running_loop().time() < deadline:
                if checkpoint_cb is not None:
                    await checkpoint_cb()
                if page.is_closed() is True:
                    return None
                is_still_generating = await page.locator(stop_selector).count() > 0
                txt = await page.evaluate(extract_js, initial_count)

                if txt:
                    clean_txt = txt.strip()
                    is_thinking = clean_txt.lower().startswith(("thinking", "thought for")) and "{" not in clean_txt
                    if expected_count > 0:
                        json_match = re.search(r'\{[\s\S]*\}', clean_txt)
                        if json_match:
                            try:
                                cleaned = re.sub(r',\s*\}', '}', json_match.group(0))
                                parsed = json.loads(cleaned)
                                if isinstance(parsed, dict) and len(parsed) >= expected_count and not is_still_generating:
                                    return clean_txt
                            except Exception:
                                pass

                    if not is_still_generating and not is_thinking:
                        if clean_txt == last_text:
                            stable_ticks += 1
                            if stable_ticks >= 2:
                                return clean_txt
                        else:
                            stable_ticks = 0
                            last_text = clean_txt
                elif not is_still_generating and (asyncio.get_running_loop().time() - start_t) > 5.0:
                    blocker = await self._detect_blocker(page)
                    if blocker:
                        print(f"[SESSION POOL] ChatGPT blocker detected: {blocker}")
                        return None

                await asyncio.sleep(0.5)

            if last_text:
                return last_text

        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"[SESSION POOL] ChatGPT background error: {e}")
            return None

        return None

    async def query_gemini_background(
        self, page: Page, prompt: str, image_path: Optional[str] = None,
        timeout_seconds: int = 120, expected_count: int = 1, checkpoint_cb=None
    ) -> Optional[str]:
        """
        Executes a prompt query against a background Google Gemini tab WITHOUT stealing focus.
        Waits for a new response turn and full batch JSON completion when expected_count > 1.
        """
        try:
            editor_selectors = [
                'rich-textarea div[contenteditable="true"]',
                'div[role="textbox"][contenteditable="true"]',
                'textarea.textarea',
                'div.ql-editor'
            ]
            editor = None
            for sel in editor_selectors:
                loc = page.locator(sel)
                if await loc.count() > 0:
                    editor = loc.first
                    break

            if not editor:
                login_btn = page.locator('button:has-text("Sign in"), a[href*="accounts.google.com"]')
                if await login_btn.count() > 0:
                    print("[SESSION POOL] Google Gemini tab is open, but NOT logged in. Please sign in!")
                return None

            turn_selector = 'message-content, .model-response-text, div[class*="response-content"], div[class*="model-response"], [data-test-id="model-response"]'
            count_js = f"""() => {{
                const sel = {json.dumps(turn_selector)};
                return Array.from(document.querySelectorAll(sel)).filter(el => !el.parentElement?.closest(sel)).length;
            }}"""
            extract_js = f"""(initialCount) => {{
                const sel = {json.dumps(turn_selector)};
                const els = Array.from(document.querySelectorAll(sel)).filter(el => !el.parentElement?.closest(sel));
                if (els.length > initialCount) {{
                    return els[els.length - 1].innerText;
                }}
                return null;
            }}"""

            initial_count = await page.evaluate(count_js)

            if image_path and os.path.isfile(image_path):
                file_input = page.locator('input[type="file"]')
                if await file_input.count() > 0:
                    await file_input.first.set_input_files(image_path)
                    await asyncio.sleep(2.0)

            await editor.click()
            await editor.fill(prompt)

            send_btn = page.locator('button[aria-label*="Send" i], button[aria-label*="Submit" i], button.send-button').first
            sent = False
            for _ in range(10):
                await asyncio.sleep(0.2)
                if await send_btn.count() > 0 and await send_btn.is_visible() and await send_btn.is_enabled():
                    await send_btn.click()
                    sent = True
                    break
            if not sent:
                await editor.press('Enter')

            stop_selector = 'button[aria-label*="Stop" i], .streaming, [data-test-id="stop-button"]'
            start_t = asyncio.get_running_loop().time()
            deadline = start_t + timeout_seconds
            for _ in range(16):
                if await page.locator(stop_selector).count() > 0 or (await page.evaluate(count_js)) > initial_count:
                    break
                await asyncio.sleep(0.5)

            last_text = ""
            stable_ticks = 0
            while asyncio.get_running_loop().time() < deadline:
                if checkpoint_cb is not None:
                    await checkpoint_cb()
                if page.is_closed() is True:
                    return None
                is_still_generating = await page.locator(stop_selector).count() > 0
                txt = await page.evaluate(extract_js, initial_count)
                if txt:
                    clean_txt = txt.strip()
                    if expected_count > 0:
                        json_match = re.search(r'\{[\s\S]*\}', clean_txt)
                        if json_match:
                            try:
                                cleaned = re.sub(r',\s*\}', '}', json_match.group(0))
                                parsed = json.loads(cleaned)
                                if isinstance(parsed, dict) and len(parsed) >= expected_count and not is_still_generating:
                                    return clean_txt
                            except Exception:
                                pass

                    if not is_still_generating:
                        if clean_txt == last_text:
                            stable_ticks += 1
                            if stable_ticks >= 2:
                                return clean_txt
                        else:
                            stable_ticks = 0
                            last_text = clean_txt
                elif not is_still_generating and (asyncio.get_running_loop().time() - start_t) > 5.0:
                    blocker = await self._detect_blocker(page)
                    if blocker:
                        print(f"[SESSION POOL] Gemini blocker detected: {blocker}")
                        return None
                await asyncio.sleep(0.5)

            if last_text:
                return last_text

        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"[SESSION POOL] Gemini background error: {e}")
            return None

        return None

    async def query_claude_background(
        self, page: Page, prompt: str, timeout_seconds: int = 120, checkpoint_cb=None
    ) -> Optional[str]:
        """
        Executes a prompt query against a background Claude tab WITHOUT stealing focus.
        Waits strictly for a newly created assistant response turn.
        """
        try:
            editor = page.locator('div[contenteditable="true"]').first
            await editor.wait_for(state='visible', timeout=8000)

            turn_selector = 'div[class*="font-claude-message"], div[class*="font-claude-response"], [data-testid="assistant-message"]'
            count_js = f"""() => {{
                const sel = {json.dumps(turn_selector)};
                return Array.from(document.querySelectorAll(sel)).filter(el => !el.parentElement?.closest(sel)).length;
            }}"""
            extract_js = f"""(initialCount) => {{
                const sel = {json.dumps(turn_selector)};
                const els = Array.from(document.querySelectorAll(sel)).filter(el => !el.parentElement?.closest(sel));
                if (els.length > initialCount) {{
                    return els[els.length - 1].innerText;
                }}
                return null;
            }}"""

            initial_count = await page.evaluate(count_js)

            await editor.click()
            await editor.fill(prompt)

            send_btn = page.locator('button[aria-label*="Send Message" i], button[aria-label*="Send" i]').first
            sent = False
            for _ in range(10):
                await asyncio.sleep(0.2)
                if await send_btn.count() > 0 and await send_btn.is_enabled():
                    await send_btn.click()
                    sent = True
                    break
            if not sent:
                await editor.press('Enter')

            stop_selector = 'button[aria-label*="Stop" i], [data-is-streaming="true"]'
            start_t = asyncio.get_running_loop().time()
            deadline = start_t + timeout_seconds
            for _ in range(16):
                if await page.locator(stop_selector).count() > 0 or (await page.evaluate(count_js)) > initial_count:
                    break
                await asyncio.sleep(0.5)

            last_text = ""
            stable_ticks = 0
            while asyncio.get_running_loop().time() < deadline:
                if checkpoint_cb is not None:
                    await checkpoint_cb()
                if page.is_closed() is True:
                    return None
                is_still_generating = await page.locator(stop_selector).count() > 0
                txt = await page.evaluate(extract_js, initial_count)
                if txt:
                    clean_txt = txt.strip()
                    if not is_still_generating:
                        if clean_txt == last_text:
                            stable_ticks += 1
                            if stable_ticks >= 2:
                                return clean_txt
                        else:
                            stable_ticks = 0
                            last_text = clean_txt
                elif not is_still_generating and (asyncio.get_running_loop().time() - start_t) > 5.0:
                    blocker = await self._detect_blocker(page)
                    if blocker:
                        print(f"[SESSION POOL] Claude blocker detected: {blocker}")
                        return None
                await asyncio.sleep(0.5)

            if last_text:
                return last_text

        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"[SESSION POOL] Claude background error: {e}")
            return None

        return None
