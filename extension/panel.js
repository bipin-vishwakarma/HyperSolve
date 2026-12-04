/* HyperSolve's minimal animated quiz prompt & progress pill. All strings use textContent. */
(() => {
  if (window.top !== window) return;
  globalThis.HyperSolvePanel = function(onAction) {
    document.getElementById('__hypersolve_companion__')?.remove();
    const host = document.createElement('div');
    host.id = '__hypersolve_companion__';
    host.style.cssText = 'position:fixed;inset:0;z-index:2147483647;pointer-events:none';
    document.documentElement.append(host);
    const shadow = host.attachShadow({ mode: 'open' });
    const style = document.createElement('style');
    style.textContent = `
      :host{all:initial;font:13px/1.45 "Segoe UI",system-ui,-apple-system,sans-serif;color:#09090b;color-scheme:light}
      *{box-sizing:border-box}
      button,summary{-webkit-tap-highlight-color:transparent}
      .panel{
        position:fixed;top:20px;right:20px;width:min(336px,calc(100vw - 24px));
        max-height:calc(100vh - 24px);overflow:hidden;display:flex;flex-direction:column;
        pointer-events:auto;border:1px solid rgba(226,232,240,.95);border-radius:16px;
        background:rgba(255,255,255,.97);backdrop-filter:blur(10px);
        box-shadow:0 20px 44px -12px rgba(15,23,42,.18),0 4px 12px -2px rgba(15,23,42,.06),0 0 0 1px rgba(15,23,42,.03);
        transform-origin:top right;
        transition:width 220ms cubic-bezier(.22,1,.36,1),border-radius 220ms ease,box-shadow 220ms ease;
      }
      .panel.entering{animation:popIn 240ms cubic-bezier(.22,1,.36,1) both}
      .panel.waiting{display:none!important}
      .panel.leaving{animation:popOut 210ms cubic-bezier(.4,0,1,1) forwards;pointer-events:none}
      @keyframes popIn{from{opacity:0;transform:translateY(-10px) scale(.94)}to{opacity:1;transform:translateY(0) scale(1)}}
      @keyframes popOut{from{opacity:1;transform:translateY(0) scale(1)}to{opacity:0;transform:translateY(-8px) scale(.95)}}
      @keyframes pulseRing{0%{transform:scale(.95);opacity:.75}70%{transform:scale(2.1);opacity:0}100%{transform:scale(2.1);opacity:0}}
      @keyframes shimmer{0%{background-position:200% 0}100%{background-position:-200% 0}}
      @keyframes drain{from{transform:scaleX(1)}to{transform:scaleX(0)}}

      header{
        padding:11px 14px;display:flex;align-items:center;gap:9px;
        cursor:grab;touch-action:none;user-select:none;
        border-bottom:1px solid rgba(241,245,249,.95);
      }
      header:active{cursor:grabbing}
      .mark{position:relative;width:22px;height:22px;display:grid;place-items:center;flex:none;color:#3759dc}
      .dot{
        position:relative;width:8px;height:8px;border-radius:999px;background:#3759dc;flex:none;
        transition:background 180ms ease;
      }
      .dot::after{
        content:"";position:absolute;inset:0;border-radius:999px;background:inherit;
        opacity:0;pointer-events:none;
      }
      .dot.pulse::after{animation:pulseRing 1.7s cubic-bezier(.2,0,.2,1) infinite}
      .dot.paused{background:#d97706}
      .dot.done{background:#16a34a}
      .dot.warn{background:#be123c}
      .dot.watch{background:#3759dc}
      .dot.watch::after{animation:pulseRing 2.1s cubic-bezier(.2,0,.2,1) infinite}
      .panel.monitoring{width:auto!important;min-width:214px;border-radius:999px}
      .panel.monitoring .body,.panel.monitoring .footer,.panel.monitoring .auto-bar{display:none!important}
      .panel.monitoring header{padding:8px 13px;border-bottom:0;gap:8px}
      .panel.monitoring .phase-mini{display:inline-block}
      .panel.monitoring .close-pill{display:inline-flex}
      .close-pill{display:none;background:transparent;border:0;border-radius:999px;padding:2px 6px;font-size:13px;line-height:1;color:#94a3b8;cursor:pointer}
      .close-pill:hover{background:#f1f5f9;color:#0f172a}
      .brand{font-weight:700;font-size:13.5px;flex:1;letter-spacing:-.2px;display:flex;align-items:center;gap:7px;min-width:0}
      .phase-mini{display:none;font-size:11.5px;font-weight:500;color:#64748b;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

      .icon-btn,.collapse{
        background:transparent;border:1px solid transparent;border-radius:8px;
        padding:4px 8px;font-size:11.5px;font-weight:600;color:#64748b;cursor:pointer;
        transition:background 140ms ease,color 140ms ease,border-color 140ms ease;
      }
      .icon-btn:hover,.collapse:hover{background:#f1f5f9;color:#0f172a;border-color:#e2e8f0}

      .body{padding:12px 15px 13px;overflow:auto;display:flex;flex-direction:column;gap:8px}
      .head-row{display:flex;align-items:center;justify-content:space-between;gap:8px}
      .phase{font-size:15.5px;font-weight:700;letter-spacing:-.3px;color:#09090b;line-height:1.25}
      .pill{
        font-size:11px;font-weight:600;padding:2px 8px;border-radius:999px;
        background:#eff4ff;color:#2945b5;border:1px solid #dbeafe;white-space:nowrap;
        font-variant-numeric:tabular-nums;
      }
      .pill.done{background:#f0fdf4;color:#15803d;border-color:#bbf7d0}
      .pill.warn{background:#fff1f2;color:#be123c;border-color:#fecdd3}
      .detail{color:#475569;font-size:12.5px;line-height:1.45;overflow-wrap:anywhere;margin:0}
      .count{font-size:11.5px;color:#64748b;font-variant-numeric:tabular-nums}

      .bar{height:5px;width:100%;border-radius:999px;background:#e2e8f0;overflow:hidden;position:relative}
      .bar-fill{
        height:100%;width:0%;border-radius:999px;background:#3759dc;
        transition:width 260ms cubic-bezier(.22,1,.36,1),background 180ms ease;
      }
      .bar.busy .bar-fill{
        width:100%!important;
        background:linear-gradient(90deg,#dbeafe 0%,#3759dc 50%,#dbeafe 100%);
        background-size:200% 100%;
        animation:shimmer 1.3s linear infinite;
      }
      .bar.done .bar-fill{background:#16a34a}

      .question{
        font-weight:600;font-size:12px;color:#0f172a;background:#f8fafc;
        border:1px solid #f1f5f9;border-radius:9px;padding:7px 10px;
        max-height:58px;overflow:auto;overflow-wrap:anywhere;
      }

      .answers-wrap{border-top:1px solid #f1f5f9;padding-top:6px}
      .answers-wrap > summary{
        cursor:pointer;list-style:none;font-size:12px;font-weight:600;color:#3759dc;
        display:flex;align-items:center;justify-content:space-between;padding:2px 0;user-select:none;
      }
      .answers-wrap > summary::-webkit-details-marker{display:none}
      .answers{max-height:165px;overflow:auto;margin-top:4px}
      .answer{padding:7px 0;border-bottom:1px solid #f1f5f9;overflow-wrap:anywhere}
      .answer:last-child{border-bottom:0}
      .answer summary{cursor:pointer;list-style:none;font-size:12px;color:#0f172a}
      .answer strong{
        color:#2945b5;background:#eff4ff;border:1px solid #c7d7fe;
        border-radius:5px;padding:1px 6px;margin-right:6px;font-size:10.5px;
      }
      .answer p{margin:5px 0 2px;color:#64748b;font-size:11.5px}
      .review{color:#be123c}

      .aux{display:flex;gap:6px;margin-top:4px}
      .aux button{flex:1;padding:6px 9px;font-size:11.5px}

      .footer{
        display:flex;gap:7px;align-items:center;padding:10px 14px;
        border-top:1px solid #f1f5f9;background:rgba(248,250,252,.9);
      }
      button{
        font:600 12px/1.3 "Segoe UI",system-ui,sans-serif;cursor:pointer;
        border:1px solid #e2e8f0;background:#ffffff;color:#0f172a;border-radius:9px;padding:8px 12px;
        transition:background 140ms ease,border-color 140ms ease,transform 110ms ease,box-shadow 140ms ease;
      }
      button:hover{background:#f1f5f9;border-color:#cbd5e1}
      button:active{transform:scale(.97)}
      button:disabled{opacity:.5;cursor:default;transform:none}
      button:focus-visible,header:focus-visible,summary:focus-visible{outline:2px solid #3759dc;outline-offset:2px}
      .footer button{flex:1;white-space:nowrap}
      .primary{
        background:linear-gradient(135deg,#3759dc,#2945b5)!important;color:#ffffff!important;
        border-color:#2945b5!important;box-shadow:0 4px 12px -2px rgba(55,89,220,.35);
      }
      .primary:hover{filter:brightness(1.06);box-shadow:0 6px 16px -2px rgba(55,89,220,.45)}
      .stop{color:#be123c;border-color:#fecdd3}
      .stop:hover{background:#fff1f2;border-color:#fda4af}
      .ghost{color:#64748b;border-color:transparent;background:transparent;flex:0 0 auto!important;padding:8px 10px}
      .ghost:hover{background:#f1f5f9;color:#0f172a;border-color:#e2e8f0}

      .auto-bar{height:2px;width:100%;background:transparent;overflow:hidden}
      .auto-bar-fill{height:100%;width:100%;background:#16a34a;transform-origin:left center;display:none}
      .panel.auto-wait:not(:hover) .auto-bar-fill{display:block;animation:drain var(--wait-ms,6000ms) linear forwards}

      .compact{width:248px;border-radius:999px}
      .compact .body,.compact .footer,.compact .auto-bar{display:none}
      .compact header{padding:8px 12px;border-bottom:0}
      .compact .phase-mini{display:block}
      .compact .brand{font-size:12.5px}
      [hidden]{display:none!important}
      ::selection{background:#dbeafe;color:#0f172a}
      @supports not (backdrop-filter:blur(1px)){.panel{background:#ffffff}}
      @media(prefers-reduced-motion:reduce){
        .panel,.panel.leaving,.dot.pulse::after,.bar.busy .bar-fill,.auto-bar-fill{animation:none!important}
        button,.bar-fill{transition:none!important}
      }
    `;
    shadow.append(style);

    const panel = document.createElement('section');
    panel.className = 'panel waiting';
    panel.setAttribute('aria-label', 'HyperSolve browser agent');
    panel.innerHTML = `
      <header tabindex="0" aria-label="Drag or use arrow keys to move HyperSolve">
        <span class="dot pulse" aria-hidden="true"></span>
        <span class="brand">HyperSolve<span class="phase-mini">Waiting for next</span></span>
        <button class="collapse" type="button" aria-expanded="true">Collapse</button>
        <button class="close-pill" type="button" aria-label="Hide monitoring pill" title="Hide">×</button>
      </header>
      <div class="body">
        <div class="head-row">
          <div class="phase" aria-live="polite">Quiz detected</div>
          <span class="pill" hidden></span>
        </div>
        <p class="detail" role="status"></p>
        <div class="bar" hidden><div class="bar-fill"></div></div>
        <div class="count" hidden></div>
        <div class="question" hidden></div>
        <details class="answers-wrap" hidden>
          <summary><span class="answers-label">Answers</span><span class="answers-toggle">View</span></summary>
          <div class="answers"></div>
          <div class="aux">
            <button class="copy" type="button">Copy answers</button>
            <button class="focus" type="button">Show question</button>
          </div>
        </details>
      </div>
      <div class="footer">
        <button class="primary action" type="button" aria-label="Start solving">Solve for me</button>
        <button class="later ghost" type="button">Later</button>
        <button class="ignore ghost" type="button">Ignore</button>
        <button class="stop" type="button" hidden>Stop</button>
        <button class="dismiss" type="button" hidden>Done</button>
      </div>
      <div class="auto-bar"><div class="auto-bar-fill"></div></div>
    `;
    shadow.append(panel);

    const $ = s => panel.querySelector(s);
    let state = { mode: 'monitor', answers: [] };
    let compact = false;
    let previousMode = '';
    let previousPhase = '';
    let answerKey = '';
    let hideTimer = null;
    let hovered = false;
    let userDismissedKey = '';

    panel.addEventListener('animationend', () => panel.classList.remove('entering', 'leaving'));

    const clearHide = () => {
      if (hideTimer) {
        clearTimeout(hideTimer);
        hideTimer = null;
      }
      panel.classList.remove('auto-wait');
    };

    const move = (x, y) => {
      panel.style.right = 'auto';
      panel.style.left = `${Math.max(8, Math.min(innerWidth - panel.offsetWidth - 8, x))}px`;
      panel.style.top = `${Math.max(8, Math.min(innerHeight - panel.offsetHeight - 8, y))}px`;
    };

    const compactTo = value => {
      compact = value;
      panel.classList.toggle('compact', compact);
      $('.collapse').textContent = compact ? 'Expand' : 'Collapse';
      $('.collapse').setAttribute('aria-expanded', String(!compact));
      if (!panel.classList.contains('waiting') && panel.style.left) {
        const r = panel.getBoundingClientRect();
        if (r.width) move(r.left, r.top);
      }
    };

    const tuckAway = (animate = true) => {
      clearHide();
      if (panel.classList.contains('waiting')) return;
      if (!animate || matchMedia('(prefers-reduced-motion: reduce)').matches) {
        panel.classList.add('waiting');
        panel.classList.remove('leaving');
        return;
      }
      panel.classList.add('leaving');
      setTimeout(() => {
        if (panel.classList.contains('leaving')) {
          panel.classList.add('waiting');
          panel.classList.remove('leaving');
        }
      }, 200);
    };

    const enterMonitoringPill = () => {
      clearHide();
      if (panel.classList.contains('waiting')) return;
      panel.classList.add('monitoring');
      panel.classList.remove('compact', 'leaving', 'auto-wait');
      $('.phase-mini').textContent = 'Waiting for next';
      const dot = $('.dot');
      dot.classList.remove('paused', 'done', 'warn', 'pulse');
      dot.classList.add('watch');
      $('.collapse').textContent = state.answers?.length ? 'Results' : 'Expand';
      $('.collapse').setAttribute('aria-expanded', 'false');
    };

    const scheduleWait = ms => {
      clearHide();
      if (hovered || $('.answers-wrap').open) return;
      panel.style.setProperty('--wait-ms', `${ms}ms`);
      panel.classList.add('auto-wait');
      hideTimer = setTimeout(() => {
        if (!hovered && !$('details.answers-wrap').open) enterMonitoringPill();
      }, ms);
    };

    const showPanel = (animate = true) => {
      const wasHidden = panel.classList.contains('waiting');
      panel.classList.remove('waiting', 'leaving');
      if (wasHidden && animate && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        panel.classList.add('entering');
      } else {
        panel.classList.remove('entering');
      }
    };

    const action = name => async event => {
      if (!event.isTrusted) return;
      try {
        await onAction(name, state);
      } catch (error) {
        showPanel();
        compactTo(false);
        $('.detail').textContent = error.message || String(error);
      }
    };

    panel.addEventListener('pointerenter', () => {
      hovered = true;
      clearHide();
    });
    panel.addEventListener('pointerleave', () => {
      hovered = false;
      if (['completed', 'review'].includes(state.mode)) scheduleWait(5000);
      else if (state.mode === 'cancelled') scheduleWait(3500);
    });
    $('.answers-wrap').addEventListener('toggle', () => {
      if ($('.answers-wrap').open) clearHide();
      else if (['completed', 'review'].includes(state.mode)) scheduleWait(5000);
    });

    $('.collapse').addEventListener('click', e => {
      if (!e.isTrusted) return;
      if (panel.classList.contains('monitoring')) {
        clearHide();
        panel.classList.remove('monitoring');
        compactTo(false);
        return;
      }
      compactTo(!compact);
    });
    $('.close-pill').addEventListener('click', e => {
      if (e.isTrusted) tuckAway(true);
    });
    $('.action').addEventListener('click', e => {
      if (state.mode === 'detected') return action('approve')(e);
      return action(state.paused ? 'resume' : 'pause')(e);
    });
    $('.later').addEventListener('click', e => {
      if (!e.isTrusted) return;
      userDismissedKey = `${state.mode}:${state.title || ''}:${state.visible || 0}`;
      tuckAway(true);
    });
    $('.dismiss').addEventListener('click', e => {
      if (!e.isTrusted) return;
      if (state.mode === 'completed' || state.mode === 'review') {
        enterMonitoringPill();
      } else {
        userDismissedKey = `${state.mode}:${state.title || ''}:${state.visible || 0}`;
        tuckAway(true);
      }
    });
    $('.ignore').addEventListener('click', action('ignore'));
    $('.stop').addEventListener('click', action('stop'));
    $('.copy').addEventListener('click', async e => {
      if (!e.isTrusted) return;
      try {
        await navigator.clipboard.writeText(
          (state.answers || []).map(a => `Q${a.id}: ${a.answer || 'Needs review'}`).join('\n')
        );
        $('.copy').textContent = 'Copied';
      } catch {
        $('.copy').textContent = 'Select text to copy';
      }
    });
    $('.focus').addEventListener('click', action('focus'));

    let drag = null;
    const header = $('header');
    header.addEventListener('pointerdown', e => {
      if (e.target.closest('button')) return;
      const r = panel.getBoundingClientRect();
      drag = [e.clientX - r.left, e.clientY - r.top];
      header.setPointerCapture(e.pointerId);
    });
    header.addEventListener('pointermove', e => {
      if (drag) move(e.clientX - drag[0], e.clientY - drag[1]);
    });
    header.addEventListener('pointerup', () => (drag = null));
    header.addEventListener('pointercancel', () => (drag = null));
    header.addEventListener('keydown', e => {
      if (e.target !== header || !['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)) return;
      e.preventDefault();
      const r = panel.getBoundingClientRect();
      const n = e.shiftKey ? 24 : 8;
      move(
        r.left + (e.key === 'ArrowRight' ? n : e.key === 'ArrowLeft' ? -n : 0),
        r.top + (e.key === 'ArrowDown' ? n : e.key === 'ArrowUp' ? -n : 0)
      );
    });
    new ResizeObserver(() => {
      if (!panel.classList.contains('waiting') && panel.style.left) {
        const r = panel.getBoundingClientRect();
        if (r.width) move(r.left, r.top);
      }
    }).observe(panel);
    addEventListener('resize', () => {
      if (!panel.classList.contains('waiting') && panel.style.left) {
        const r = panel.getBoundingClientRect();
        if (r.width) move(r.left, r.top);
      }
    });

    return {
      render(next) {
        state = next || {};
        const mode = state.mode || 'monitor';
        const terminal = ['completed', 'review', 'error', 'cancelled', 'ignored'].includes(mode);
        const working = !terminal && mode !== 'detected' && mode !== 'monitor';

        if (mode === 'monitor') {
          userDismissedKey = '';
          previousMode = mode;
          previousPhase = '';
          tuckAway(false);
          return;
        }
        if (mode === 'ignored') {
          previousMode = mode;
          previousPhase = '';
          tuckAway(true);
          return;
        }

        const dismissKey = `${mode}:${state.title || ''}:${state.visible || 0}`;
        if (mode === 'detected' && userDismissedKey === dismissKey && !state.force) {
          return;
        }
        if (mode !== previousMode) {
          userDismissedKey = '';
          panel.classList.remove('monitoring');
          const shouldPopIn = mode === 'detected' || previousMode === 'monitor';
          showPanel(shouldPopIn);
          if (mode !== 'monitor') compactTo(false);
        }

        const names = {
          detected: 'Quiz detected',
          harvesting: 'Reading questions',
          queued: 'Waiting for AI',
          solving: 'Solving',
          ready: 'Checking answers',
          selecting: 'Selecting answers',
          completed: 'Ready to review',
          review: 'Some answers need review',
          cancelled: 'Stopped',
          error: 'Needs attention',
        };
        const phase = state.paused ? 'Paused' : names[mode] || mode;
        $('.phase').textContent = phase;
        $('.phase-mini').textContent = phase;

        const dot = $('.dot');
        if (!panel.classList.contains('monitoring')) {
          dot.classList.remove('watch');
          dot.classList.toggle('paused', !!state.paused);
          dot.classList.toggle('done', !state.paused && mode === 'completed');
          dot.classList.toggle('warn', !state.paused && (mode === 'error' || mode === 'review'));
          dot.classList.toggle('pulse', !state.paused && (mode === 'detected' || working));
        }

        if (mode === 'detected') {
          const n = state.total || state.visible || 0;
          const qWord = n === 1 ? 'question' : 'questions';
          $('.detail').textContent = n
            ? `Found ${n} ${qWord}. Want me to solve this quiz for you?`
            : 'Want me to solve this quiz for you?';
        } else if (mode === 'completed') {
          $('.detail').textContent = 'Finished selecting answers. Waiting cleanly for your next quiz.';
        } else {
          $('.detail').textContent = state.detail || state.title || 'Working on this quiz.';
        }

        const pill = $('.pill');
        if (mode === 'detected') {
          pill.hidden = false;
          pill.className = 'pill';
          pill.textContent = state.total
            ? `${state.total} Qs`
            : state.visible
            ? `${state.visible} visible`
            : 'Ready';
        } else if (state.provider) {
          pill.hidden = false;
          pill.className = `pill ${mode === 'completed' ? 'done' : mode === 'error' || mode === 'review' ? 'warn' : ''}`;
          pill.textContent = state.provider;
        } else {
          pill.hidden = true;
        }

        const bar = $('.bar');
        const fill = $('.bar-fill');
        const showBar = working || mode === 'completed' || mode === 'review';
        bar.hidden = !showBar;
        bar.className = 'bar';
        if (['solving', 'harvesting', 'queued'].includes(mode) && !state.paused) {
          bar.classList.add('busy');
        } else {
          if (mode === 'completed') bar.classList.add('done');
          const total = Math.max(1, state.total || 1);
          const pct = Math.min(100, Math.round(((state.selected || 0) / total) * 100));
          fill.style.width = `${pct}%`;
        }

        const countEl = $('.count');
        if (mode !== 'detected' && state.total) {
          countEl.hidden = false;
          countEl.textContent = `${state.selected || 0} of ${state.total} selected`;
        } else {
          countEl.hidden = true;
        }

        const qEl = $('.question');
        qEl.hidden = !state.question || mode === 'detected';
        qEl.textContent = state.question || '';

        const actionBtn = $('.action');
        actionBtn.hidden = !(mode === 'detected' || working);
        actionBtn.disabled = state.connected === false;
        if (mode === 'detected') {
          actionBtn.textContent = 'Solve for me';
          actionBtn.setAttribute('aria-label', 'Start solving');
        } else if (state.paused) {
          actionBtn.textContent = 'Resume';
          actionBtn.setAttribute('aria-label', 'Resume');
        } else {
          actionBtn.textContent = 'Pause';
          actionBtn.setAttribute('aria-label', 'Pause');
        }

        $('.later').hidden = mode !== 'detected';
        $('.ignore').hidden = mode !== 'detected';
        $('.stop').hidden = !working;
        $('.dismiss').hidden = !(mode === 'completed' || mode === 'review' || mode === 'cancelled' || mode === 'error');
        $('.dismiss').textContent = mode === 'completed' ? 'Wait for next' : 'Dismiss';

        const answersWrap = $('.answers-wrap');
        const hasAnswers = !!(state.answers && state.answers.length);
        answersWrap.hidden = !hasAnswers && !state.focusId;
        $('.answers-label').textContent = hasAnswers ? `Answers (${state.answers.length})` : 'Answers';
        $('.copy').disabled = !hasAnswers;
        $('.focus').disabled = !state.focusId;

        const key = JSON.stringify(state.answers || []);
        if (key !== answerKey) {
          answerKey = key;
          $('.copy').textContent = 'Copy answers';
          $('.answers').replaceChildren(
            ...(state.answers || []).map(a => {
              const row = document.createElement('details');
              row.className = 'answer';
              const summary = document.createElement('summary');
              const id = document.createElement('strong');
              id.textContent = `Q${a.id}`;
              summary.append(id, document.createTextNode(a.answer || 'Needs review'));
              if (a.status === 'review') summary.classList.add('review');
              const p = document.createElement('p');
              p.textContent = a.reason || 'Matched an exact option.';
              row.append(summary, p);
              return row;
            })
          );
        }

        if (mode !== previousMode) {
          if (phase !== previousPhase && previousPhase && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
            $('.phase').animate(
              [{ opacity: 0.45, transform: 'translateY(2px)' }, { opacity: 1, transform: 'none' }],
              { duration: 160, easing: 'cubic-bezier(.22,1,.36,1)' }
            );
          }
          if (mode === 'completed' || mode === 'review') {
            scheduleWait(6000);
          } else if (mode === 'cancelled') {
            scheduleWait(3500);
          } else {
            clearHide();
          }
          previousMode = mode;
        }
        previousPhase = phase;
      },
      collapse() {
        compactTo(true);
      },
      destroy() {
        clearHide();
        host.remove();
      },
    };
  };
})();
