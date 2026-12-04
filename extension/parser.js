globalThis.HyperSolveParser = () => {
            // A new parse owns its markers; hidden SPA pages must not retain matching refs.
            document.querySelectorAll('[data-hypersolve-opt]').forEach(el => el.removeAttribute('data-hypersolve-opt'));
            const questions = [];

            function clean(s) {
                return (s || '').replace(/\s+/g, ' ').trim();
            }

            function isReviewPage() {
                return /\/mod\/quiz\/review\.php/i.test(location.pathname);
            }

            function isElementDisabled(el) {
                if (!el) return false;
                if (el.disabled || el.getAttribute('aria-disabled') === 'true') return true;
                return Boolean(el.closest('fieldset[disabled]'));
            }

            function extractQuestionText(el) {
                if (!el) return '';
                let text = clean(el.innerText);
                const alts = Array.from(el.querySelectorAll('img[alt]'))
                    .map(img => clean(img.getAttribute('alt')))
                    .filter(alt => alt && alt.length > 2 && !text.toLowerCase().includes(alt.toLowerCase()));
                if (alts.length) {
                    text = (text ? text + ' ' : '') + alts.map(a => `[Image: ${a}]`).join(' ');
                }
                return text;
            }

            function stripChoicePrefix(s) {
                // Strips "(A) ", "A. ", "A) ", "1. ", "2) " without mangling "2.5", "0.05", "1:2", or "3-tier".
                return s.replace(/^(\([A-Za-z0-9]\)\s*|[A-Za-z][.)\-:]\s+|[0-9]{1,2}[.)]\s+)/i, '').trim();
            }

            function stripQuestionPrefix(s) {
                // Strips "Q1 / 25", "Question 1:", "1. "
                return s.replace(/^(Q\s*\d+\s*[\/:.]?\s*\d*|Question\s*\d+[:.]?|\d+[.)])\s*/i, '').trim();
            }

            // =========================================================
            // STRATEGY 1: Targeted Platform Adapters (100% Deterministic)
            // =========================================================

            // A. Aspirations Institute / QCard Portals
            const qcardContainers = Array.from(document.querySelectorAll('section.qcard, .qcard, div.qcard')).filter(el => {
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            });

            if (qcardContainers.length > 0) {
                let qId = 1;
                for (const card of qcardContainers) {
                    const qTextEl = card.querySelector('.qtext, .question_text, [class*="qtext"]');
                    const qText = extractQuestionText(qTextEl);
                    if (!qText) continue;

                    const optEls = Array.from(card.querySelectorAll('.opt, [role="radio"], [class*="opt-"]')).filter(el => {
                        const r = el.getBoundingClientRect();
                        return r.width > 0 && r.height > 0;
                    });

                    if (optEls.length < 2) continue;

                    const isMulti = optEls.some(el => el.getAttribute('role') === 'checkbox' || el.type === 'checkbox');
                    const isReadonly = isReviewPage() || optEls.every(isElementDisabled);

                    let isAnswered = false;
                    const options = [];

                    optEls.forEach((optEl, idx) => {
                        const isChecked = optEl.getAttribute('aria-checked') === 'true' ||
                                          optEl.classList.contains('sel') ||
                                          optEl.classList.contains('selected') ||
                                          optEl.classList.contains('checked') ||
                                          Boolean(optEl.checked);
                        if (isChecked) isAnswered = true;

                        const rawText = clean(optEl.innerText || optEl.textContent);
                        const cleanedText = stripChoicePrefix(rawText) || rawText;
                        const refId = `__hypersolve_opt_${qId}_${idx}`;
                        optEl.setAttribute('data-hypersolve-opt', refId);

                        options.push({
                            index: idx,
                            text: cleanedText,
                            is_checked: isChecked,
                            ref_id: refId
                        });
                    });

                    let domId = card.getAttribute('data-hypersolve-id');
                    if (!domId) {
                        domId = `__hypersolve_q_${qId}`;
                        card.setAttribute('data-hypersolve-id', domId);
                    }

                    questions.push({
                        id: qId++,
                        text: stripQuestionPrefix(qText),
                        dom_id: domId,
                        question_type: isMulti ? 'multi' : 'single',
                        is_readonly: isReadonly,
                        is_answered: isAnswered,
                        options: options
                    });
                }

                if (questions.length > 0) return questions;
            }

            // B. Moodle / Jain Online / Coursera LMS
            const moodleContainers = Array.from(document.querySelectorAll('.que')).filter(el => {
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            });

            if (moodleContainers.length > 0) {
                let qId = 1;
                for (const container of moodleContainers) {
                    const qTextEl = container.querySelector('.qtext');
                    const qText = extractQuestionText(qTextEl);
                    if (!qText) continue;

                    // Filter out Moodle's hidden "Clear my choice" radio button (value="-1") which is checked by default!
                    const allInputs = Array.from(container.querySelectorAll('input[type="radio"], input[type="checkbox"]'));
                    const inputs = allInputs.filter(inp => {
                        if (inp.value === '-1') return false;
                        if (inp.closest('.clearchoice')) return false;
                        if (inp.name && inp.name.includes('_clearchoice')) return false;
                        if (inp.classList.contains('sr-only') && inp.value === '-1') return false;
                        return true;
                    });
                    if (inputs.length < 2) continue;

                    const isMulti = inputs.some(inp => inp.type === 'checkbox');
                    const isReadonly = isReviewPage() || container.classList.contains('review') || inputs.every(isElementDisabled);

                    // Deterministic Moodle state detection:
                    // 1. If container has 'notyetanswered' -> definitely not answered
                    // 2. If container has 'answersaved' or 'complete' -> definitely answered
                    // 3. Otherwise check if any real choice option is checked
                    let isAnswered = false;
                    if (container.classList.contains('notyetanswered')) {
                        isAnswered = false;
                    } else if (container.classList.contains('answersaved') || container.classList.contains('complete')) {
                        isAnswered = true;
                    } else {
                        isAnswered = inputs.some(inp => inp.checked);
                    }

                    const options = [];

                    inputs.forEach((input, idx) => {
                        const isChecked = input.checked;

                        let label = null;
                        if (input.id) {
                            try {
                                label = document.querySelector(`label[for="${CSS.escape(input.id)}"]`);
                            } catch (e) {
                                label = document.querySelector(`label[for="${input.id}"]`);
                            }
                        }
                        if (!label) label = input.closest('label') || input.parentElement;

                        let optText = '';
                        const answerLabel = (label ? label.querySelector('[data-region="answer-label"]') : null) || 
                                           (input.closest('div') ? input.closest('div').querySelector('[data-region="answer-label"]') : null);
                        if (answerLabel) {
                            optText = clean(answerLabel.innerText || answerLabel.textContent);
                        } else if (label) {
                            const clone = label.cloneNode(true);
                            const nested = clone.querySelector('input');
                            if (nested) nested.remove();
                            optText = clean(clone.innerText || clone.textContent);
                        } else {
                            optText = clean(input.value);
                        }

                        const cleanedText = stripChoicePrefix(optText) || optText;
                        const refId = `__hypersolve_opt_${qId}_${idx}`;
                        input.setAttribute('data-hypersolve-opt', refId);
                        if (label) {
                            label.setAttribute('data-hypersolve-opt-label', refId);
                        }
                        const optContainer = input.closest('.r0, .r1, .answer > div') || input.parentElement;
                        if (optContainer) {
                            optContainer.setAttribute('data-hypersolve-opt-container', refId);
                        }

                        options.push({
                            index: idx,
                            text: cleanedText,
                            is_checked: isChecked,
                            ref_id: refId
                        });
                    });

                    let domId = container.getAttribute('data-hypersolve-id') || `__hypersolve_q_${qId}`;
                    container.setAttribute('data-hypersolve-id', domId);

                    questions.push({
                        id: qId++,
                        text: stripQuestionPrefix(qText),
                        dom_id: domId,
                        question_type: isMulti ? 'multi' : 'single',
                        is_readonly: isReadonly,
                        is_answered: isAnswered,
                        options: options
                    });
                }

                if (questions.length > 0) return questions;
            }

            // C. Google Forms
            const formItems = Array.from(document.querySelectorAll('div[role="listitem"]')).filter(el => {
                return el.querySelector('div[role="radiogroup"], div[role="radio"], div[role="checkbox"]');
            });

            if (formItems.length > 0) {
                let qId = 1;
                for (const item of formItems) {
                    const heading = item.querySelector('div[role="heading"], div[dir="auto"]');
                    const qText = extractQuestionText(heading);
                    if (!qText) continue;

                    const radios = Array.from(item.querySelectorAll('div[role="radio"], div[role="checkbox"]'));
                    if (radios.length < 2) continue;

                    const isMulti = radios.some(r => r.getAttribute('role') === 'checkbox');
                    const isReadonly = isReviewPage() || radios.every(isElementDisabled);

                    let isAnswered = false;
                    const options = [];

                    radios.forEach((r, idx) => {
                        const isChecked = r.getAttribute('aria-checked') === 'true';
                        if (isChecked) isAnswered = true;

                        const rawText = clean(r.getAttribute('aria-label') || r.innerText);
                        const cleanedText = stripChoicePrefix(rawText) || rawText;
                        const refId = `__hypersolve_opt_${qId}_${idx}`;
                        r.setAttribute('data-hypersolve-opt', refId);

                        options.push({
                            index: idx,
                            text: cleanedText,
                            is_checked: isChecked,
                            ref_id: refId
                        });
                    });

                    let domId = item.getAttribute('data-hypersolve-id') || `__hypersolve_q_${qId}`;
                    item.setAttribute('data-hypersolve-id', domId);

                    questions.push({
                        id: qId++,
                        text: stripQuestionPrefix(qText),
                        dom_id: domId,
                        question_type: isMulti ? 'multi' : 'single',
                        is_readonly: isReadonly,
                        is_answered: isAnswered,
                        options: options
                    });
                }

                if (questions.length > 0) return questions;
            }

            // =========================================================
            // STRATEGY 3: Universal Structural Fallback (For Any Other Site)
            // =========================================================
            const allRadios = Array.from(document.querySelectorAll(
                'input[type="radio"], input[type="checkbox"], [role="radio"], [role="checkbox"], .opt, [class*="option-item"], [class*="answer-option"], [class*="choice"], [data-testid*="option"]'
            )).filter(el => {
                if (el.value === '-1') return false;
                if (el.closest('.clearchoice')) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            });

            if (allRadios.length === 0) return [];

            const containerMap = new Map();
            for (const r of allRadios) {
                const container = r.closest('section, fieldset, [role="radiogroup"], [role="group"], div.question, div[class*="card"], div[class*="question"]') || r.parentElement.parentElement;
                if (!containerMap.has(container)) {
                    containerMap.set(container, []);
                }
                containerMap.get(container).push(r);
            }

            let fallbackId = 1;
            for (const [container, inputs] of containerMap.entries()) {
                if (inputs.length < 2) continue;

                // Grab prompt outside option inputs/labels
                let qText = '';
                const headings = Array.from(container.querySelectorAll('h1, h2, h3, h4, h5, [role="heading"], legend, p, strong'));
                const headingEl = headings.find(el => {
                    if (el.closest('label') || el.querySelector('input, [role="radio"], [role="checkbox"]')) return false;
                    return clean(el.innerText).length > 5;
                });
                if (headingEl) {
                    qText = extractQuestionText(headingEl);
                } else {
                    qText = `Question ${fallbackId}`;
                }

                const isMulti = inputs.some(inp => inp.type === 'checkbox' || inp.getAttribute('role') === 'checkbox');
                const isReadonly = isReviewPage() || inputs.every(isElementDisabled);

                let isAnswered = false;
                const options = [];

                inputs.forEach((input, idx) => {
                    let isChecked = false;
                    if (input.tagName === 'INPUT') isChecked = input.checked;
                    else isChecked = input.getAttribute('aria-checked') === 'true' || input.classList.contains('sel') || input.classList.contains('selected');
                    if (isChecked) isAnswered = true;

                    const label = (input.labels && input.labels[0]) || input.closest('label');
                    const rawText = clean(input.getAttribute('aria-label') || (label && label.innerText) || input.innerText || input.textContent);
                    const cleanedText = stripChoicePrefix(rawText) || rawText;
                    const refId = `__hypersolve_opt_${fallbackId}_${idx}`;
                    input.setAttribute('data-hypersolve-opt', refId);

                    options.push({
                        index: idx,
                        text: cleanedText,
                        is_checked: isChecked,
                        ref_id: refId
                    });
                });

                let domId = container.getAttribute('data-hypersolve-id') || `__hypersolve_q_${fallbackId}`;
                container.setAttribute('data-hypersolve-id', domId);

                questions.push({
                    id: fallbackId++,
                    text: stripQuestionPrefix(qText),
                    dom_id: domId,
                    question_type: isMulti ? 'multi' : 'single',
                    is_readonly: isReadonly,
                    is_answered: isAnswered,
                    options: options
                });
            }

            return questions;
        };
