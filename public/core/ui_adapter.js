/**
 * ============================================================================
 * STREAKFIT UNIVERSAL UI ADAPTER (v2.0 - Auto-Match & Hot-Swap UI Bridge)
 * ============================================================================
 * Connects `StreakFitEngine` (Standalone AI & Biomechanics Core) to ANY HTML/CSS
 * UI layout automatically via:
 *   1. Declarative `data-sf-*` attributes (Zero-JS future UI swaps)
 *   2. Automatic Legacy & Semantic ID resolution (100% backwards compatibility)
 *   3. Dynamic SVG Geometry inspection (`getTotalLength()` for any ring radius)
 *   4. Non-destructive styling (preserves all UI classes, sets CSS custom vars)
 *   5. MutationObserver DOM hot-rebind (survives live HTML replacement)
 * ============================================================================
 */
(function (global) {
  'use strict';

  const INLINE_ICONS = {
    IDLE: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>`,
    NO_PERSON: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"/></svg>`,
    CALIBRATING: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>`,
    READY: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>`,
    DESCENDING: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.4"><path stroke-linecap="round" stroke-linejoin="round" d="M19 14l-7 7m0 0l-7-7m7 7V3"/></svg>`,
    GOOD_DEPTH: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>`,
    ASCENDING: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.4"><path stroke-linecap="round" stroke-linejoin="round" d="M5 10l7-7m0 0l7 7m-7-7v18"/></svg>`,
    FORM_WARN: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.4"><path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>`
  };

  // Legacy & Semantic ID fallback map so old, current, and new UIs all auto-match
  const LEGACY_SLOT_SELECTORS = {
    video: ['[data-sf-video]', '#studio-webcam', 'video.sf-webcam'],
    canvas: ['[data-sf-canvas]', '#studio-canvas', 'canvas.sf-skeleton'],
    stageRoot: ['[data-sf-root]', '#view-studio', '.analysis-grid'],

    fpsBadge: ['[data-sf-bind="fps"]', '#studio-fps-display'],
    fpsShort: ['[data-sf-bind="fps_short"]', '#sidebar-fps-indicator'],
    timer: ['[data-sf-bind="timer"]', '#studio-live-timer'],

    reps: ['[data-sf-bind="reps"]', '#studio-rep-counter'],
    repsSlash: ['[data-sf-bind="reps_slash"]', '#studio-rep-target-slash'],
    repVerdicts: ['[data-sf-bind="rep_verdicts"]'],
    repsCompleted: ['[data-sf-bind="reps_completed"]', '#studio-completed-label'],
    repsLeft: ['[data-sf-bind="reps_left"]', '#studio-reps-left'],
    targetLabel: ['[data-sf-bind="target_label"]', '#studio-target-label'],

    progressPct: ['[data-sf-bind="progress_pct"]'],
    progressRing: ['[data-sf-ring="progress"]'],
    formScorePct: ['[data-sf-bind="form_score"]', '#studio-circle-text'],
    formScoreRing: ['[data-sf-ring="form_score"]', '#studio-circle-progress'],
    scoreTitle: ['[data-sf-bind="score_title"]', '#studio-score-title'],
    scoreDesc: ['[data-sf-bind="score_desc"]', '#studio-score-desc'],
    segmentedBar: ['[data-sf-segments="reps"]', '#studio-segmented-bar'],

    eloPreview: ['[data-sf-bind="elo_preview"]', '#studio-elo-preview-pill'],

    primaryBadgeLabel: ['[data-sf-bind="primary_badge"]', '#studio-primary-angle-badge'],
    primaryAngleVal: ['[data-sf-bind="primary_angle"]', '#studio-primary-angle-val', '#scoreValue'],
    primaryAngleStatus: ['[data-sf-bind="primary_status"]', '#studio-primary-angle-status'],
    torsoBadgeLabel: ['[data-sf-bind="torso_badge"]', '#studio-torso-angle-badge'],
    torsoAngleVal: ['[data-sf-bind="torso_angle"]', '#studio-torso-angle-val', '#torsoScoreValue'],

    panelPrimaryLabel: ['[data-sf-bind="primary_label"]', '#studio-panel-primary-label'],
    panelTorsoLabel: ['[data-sf-bind="secondary_label"]', '#studio-panel-torso-label'],
    primaryBar: ['[data-sf-bar="primary_angle"]', '#studio-panel-primary-bar'],
    torsoBar: ['[data-sf-bar="torso_angle"]', '#studio-panel-torso-bar'],

    chkDepthBadge: ['[data-sf-bind="depth_status"]', '#chk-depth-badge'],
    chkPlankBadge: ['[data-sf-bind="plank_status"]', '#chk-plank-badge'],

    feedbackBanner: ['[data-sf-banner="feedback"]', '#studio-feedback-banner'],
    feedbackPrefix: ['[data-sf-bind="state_prefix"]', '#studio-feedback-prefix'],
    feedbackText: ['[data-sf-bind="feedback"]', '#studio-feedback-text'],
    feedbackIcon: ['[data-sf-icon="feedback"]', '#studio-feedback-icon'],

    exerciseStep: ['[data-sf-bind="exercise_step"]', '#studio-exercise-step'],
    exerciseName: ['[data-sf-bind="exercise_name"]', '#studio-exercise-name'],
    exerciseCriteria: ['[data-sf-bind="exercise_criteria"]', '#studio-exercise-criteria'],

    btnSquat: ['[data-sf-exercise="squat"]', '#btn-studio-squat'],
    btnPushup: ['[data-sf-exercise="pushup"]', '#btn-studio-pushup'],
    btnCamera: ['[data-sf-action="toggle-camera"]', '#btn-camera-toggle'],
    btnCameraText: ['[data-sf-bind="camera_btn_text"]', '#camera-btn-text'],

    countdownOverlay: ['[data-sf-overlay="calibration"]', '#studio-countdown-overlay'],
    countdownNum: ['[data-sf-bind="calibration_num"]', '#studio-countdown-num'],
    countdownMsg: ['[data-sf-bind="calibration_msg"]', '#studio-countdown-msg']
  };

  class StreakFitUIAdapter {
    constructor(engine, hooks = {}) {
      this.engine = engine;
      this.hooks = Object.assign({
        translate: (key, fallback) => (typeof global.t === 'function' ? (global.t(key) || fallback) : fallback),
        onRepAudio: null,
        onServerSync: null,
        onCameraError: null
      }, hooks);

      this.slots = {};
      this.observer = null;
      this._rebindScheduled = false;
      this._boundActionElements = new WeakSet();

      this.refreshBindings();
      this._subscribeEngine();
      this._setupMutationObserver();
    }

    _t(key, fallback) {
      try {
        const val = this.hooks.translate(key, fallback);
        return (val && val !== key) ? val : fallback;
      } catch (e) {
        return fallback;
      }
    }

    /* --- Discover all matching DOM elements safely (supports multiple elements per slot!) --- */
    refreshBindings() {
      if (typeof document === 'undefined') return;
      const resolved = {};
      for (const slotName in LEGACY_SLOT_SELECTORS) {
        const selectors = LEGACY_SLOT_SELECTORS[slotName];
        const found = [];
        const seen = new Set();
        for (const sel of selectors) {
          try {
            const nodes = document.querySelectorAll(sel);
            nodes.forEach((n) => {
              if (!seen.has(n)) {
                seen.add(n);
                found.push(n);
              }
            });
          } catch (e) {}
        }
        resolved[slotName] = found;
      }
      this.slots = resolved;

      // Attach primary <video> & <canvas> to Core Engine
      const videoEl = resolved.video[0] || null;
      const canvasEl = resolved.canvas[0] || null;
      this.engine.attachMedia({ videoElement: videoEl, canvasElement: canvasEl });

      // Ensure feedback icon starts as clean SVG instead of raw ligature text
      this._forEachSlot('feedbackIcon', (el) => {
        if (!el.querySelector('svg')) {
          el.classList.remove('material-symbols-outlined');
          el.innerHTML = INLINE_ICONS.READY;
        }
      });

      // Auto-wire declarative data-sf-action buttons for zero-JS UI templates
      this._bindDeclarativeActions();

      // Sync current state onto newly discovered UI elements
      if (this.engine.lastTelemetry) {
        this.renderTelemetry(this.engine.lastTelemetry);
      } else {
        this.renderResetState();
      }
    }

    _bindDeclarativeActions() {
      if (typeof document === 'undefined') return;
      const actionNodes = document.querySelectorAll('[data-sf-action]');
      actionNodes.forEach((node) => {
        if (this._boundActionElements.has(node)) return;
        // Skip if element already has inline onclick to avoid double-triggering
        if (node.getAttribute('onclick')) return;
        this._boundActionElements.add(node);

        const action = node.getAttribute('data-sf-action');
        node.addEventListener('click', (e) => {
          e.preventDefault();
          if (action === 'toggle-camera') {
            this.engine.toggle();
          } else if (action === 'recalibrate') {
            this.engine.startCalibration(3);
          } else if (action === 'reset') {
            this.engine.resetMetrics();
            this.renderResetState();
          } else if (action === 'select-exercise') {
            const ex = node.getAttribute('data-sf-exercise') || 'squat';
            this.engine.setExercise(ex);
          }
        });
      });
    }

    _setupMutationObserver() {
      if (typeof MutationObserver === 'undefined' || typeof document === 'undefined' || !document.body) return;
      this.observer = new MutationObserver((mutations) => {
        let relevant = false;
        for (const m of mutations) {
          if (m.type === 'childList' && (m.addedNodes.length > 0 || m.removedNodes.length > 0)) {
            // Updating a numeric text node must not re-query and repaint the page.
            if (![...m.addedNodes, ...m.removedNodes].some(n => n.nodeType === 1)) continue;
            // Ignore internal segment bar or icon SVG updates triggered by us
            if (m.target && (m.target.id === 'studio-segmented-bar' || m.target.id === 'studio-feedback-icon' || m.target.hasAttribute?.('data-sf-segments'))) {
              continue;
            }
            relevant = true;
            break;
          }
        }
        if (relevant && !this._rebindScheduled) {
          this._rebindScheduled = true;
          requestAnimationFrame(() => {
            this._rebindScheduled = false;
            this.refreshBindings();
          });
        }
      });
      this.observer.observe(document.body, { childList: true, subtree: true });
    }

    _forEachSlot(slotName, fn) {
      const list = this.slots[slotName];
      if (!list || list.length === 0) return;
      for (let i = 0; i < list.length; i++) {
        try {
          fn(list[i], i);
        } catch (err) {
          // Never let a single UI node crash the adapter
        }
      }
    }

    _setText(slotName, value) {
      const str = String(value ?? '');
      this._forEachSlot(slotName, (el) => {
        if (el.textContent !== str) el.textContent = str;
      });
    }

    _subscribeEngine() {
      this.engine.on('telemetry', (snap) => this.renderTelemetry(snap));

      this.engine.on('rep', (snap) => {
        if (typeof this.hooks.onRepAudio === 'function') {
          this.hooks.onRepAudio(snap);
        }
      });

      this.engine.on('serverSync', (data) => {
        if (typeof this.hooks.onServerSync === 'function') {
          this.hooks.onServerSync(data);
        }
      });

      this.engine.on('calibration', (cal) => this.renderCalibration(cal));

      this.engine.on('stateChange', (evt) => {
        if (evt.type === 'timerTick') {
          this._setText('timer', evt.formattedTime);
        } else if (evt.type === 'cameraStarted') {
          this.renderResetState();
          this._updateCameraButtonUI(true);
          this._setRootAttr('data-sf-streaming', 'true');
        } else if (evt.type === 'cameraStopped') {
          this._updateCameraButtonUI(false);
          this._setRootAttr('data-sf-streaming', 'false');
          this._setText('timer', '00:00');
          this.renderIdleBanner();
        } else if (evt.type === 'exerciseChanged') {
          this.renderExerciseHeader(evt.meta, evt.telemetry ? evt.telemetry.target_reps : this.engine.getTargetReps());
          this.renderResetState();
        }
      });

      this.engine.on('error', (err) => {
        if (typeof this.hooks.onCameraError === 'function') {
          this.hooks.onCameraError(err);
        } else {
          console.error('[StreakFitUIAdapter] Camera/Engine error:', err);
        }
      });
    }

    _setRootAttr(attr, val) {
      this._forEachSlot('stageRoot', (el) => el.setAttribute(attr, val));
      if (typeof document !== 'undefined' && document.documentElement) {
        document.documentElement.setAttribute(attr, val);
      }
    }

    _setRootVars(varsObj) {
      const targets = [...(this.slots.stageRoot || [])];
      if (typeof document !== 'undefined' && document.documentElement) {
        targets.push(document.documentElement);
      }
      for (const el of targets) {
        if (!el || !el.style) continue;
        for (const k in varsObj) {
          el.style.setProperty(k, String(varsObj[k]));
        }
      }
    }

    _updateCameraButtonUI(isStreaming) {
      const label = isStreaming
        ? this._t('stop_cam', 'Tắt Camera')
        : this._t('btn_start_camera', 'Bật camera & bắt đầu');
      this._setText('btnCameraText', label);
      this._forEachSlot('btnCamera', (btn) => {
        btn.setAttribute('data-sf-active', isStreaming ? 'true' : 'false');
        if (btn.classList.contains('btn')) {
          if (isStreaming) {
            btn.classList.remove('primary');
            btn.classList.add('dark');
          } else {
            btn.classList.remove('dark');
            btn.classList.add('primary');
          }
        }
      });
    }

    renderExerciseHeader(meta, targetReps) {
      if (!meta) meta = this.engine.getActiveEvaluator().meta;
      const isSquat = meta.id === 'squat';

      this._forEachSlot('btnSquat', (btn) => {
        btn.classList.toggle('active', isSquat);
        btn.setAttribute('aria-pressed', isSquat ? 'true' : 'false');
      });
      this._forEachSlot('btnPushup', (btn) => {
        btn.classList.toggle('active', !isSquat);
        btn.setAttribute('aria-pressed', !isSquat ? 'true' : 'false');
      });

      this._setText('exerciseStep', `BƯỚC ${meta.stepIndex}/${meta.totalSteps}`);
      this._setText('exerciseName', this._t(meta.nameKey, meta.name));
      this._setText('exerciseCriteria', meta.criteria);
      this._setText('targetLabel', `Mục tiêu: ${targetReps}`);
      this._setText('panelPrimaryLabel', meta.primaryJointLabel);
      this._setText('panelTorsoLabel', meta.secondaryJointLabel);
      this._setText('primaryBadgeLabel', meta.badgePrimary);
      this._setText('torsoBadgeLabel', meta.badgeSecondary);
      this._setText('scoreTitle', 'Tiêu chí kỹ thuật của ứng dụng');
      this._setText(
        'scoreDesc',
        isSquat
          ? 'Quay ngang để so sánh độ cao của hông và gối.'
          : meta.criteria
      );
      this._setRootAttr('data-sf-exercise', meta.id);
    }

    renderCalibration(cal) {
      this._forEachSlot('countdownOverlay', (overlay) => {
        if (cal.active) {
          overlay.classList.remove('hidden');
          overlay.style.opacity = '1';
        } else {
          overlay.style.opacity = '0';
          setTimeout(() => overlay.classList.add('hidden'), 260);
        }
      });

      if (!cal.active) return;

      if (cal.phase === 'go') {
        this._setText('countdownNum', 'GO!');
        this._setText('countdownMsg', 'KHUNG XƯƠNG ĐÃ KHÓA • BẮT ĐẦU TẬP!');
        this._setText('feedbackPrefix', '[TƯ THẾ SẴN SÀNG]');
        this._setText('feedbackText', 'Khung xương đã kích hoạt! Hãy bắt đầu rep đầu tiên.');
      } else {
        this._setText('countdownNum', cal.remaining);
        this._setText('countdownMsg', 'CHUẨN BỊ: ĐỨNG/NẰM LÙI LẠI ĐỂ THẤY TOÀN THÂN');
        this._setText('feedbackPrefix', '[ĐANG HIỆU CHUẨN]');
        this._setText('feedbackText', `Lùi lại 1.5m - 2m để camera nhận diện toàn thân... (${cal.remaining}s)`);
      }
    }

    renderIdleBanner() {
      this._setText('feedbackPrefix', '[CHỜ KHỞI ĐỘNG]');
      this._setText('feedbackText', 'Nhấn "Bật camera & bắt đầu" để AI quét khung xương 60 FPS.');
      this._forEachSlot('feedbackIcon', (el) => {
        el.classList.remove('material-symbols-outlined');
        el.innerHTML = INLINE_ICONS.IDLE;
      });
      this._forEachSlot('feedbackBanner', (el) => {
        el.setAttribute('data-sf-tone', 'idle');
        el.style.borderColor = 'rgba(255,255,255,0.16)';
      });
    }

    renderResetState() {
      const meta = this.engine.getActiveEvaluator().meta;
      const target = this.engine.getTargetReps();
      this.renderExerciseHeader(meta, target);

      this._setText('reps', '0');
      this._setText('repsSlash', `/ ${target}`);
      this._setText('repsCompleted', `Đã hoàn thành: 0/${target}`);
      this._setText('repVerdicts', '0 lỗi · 0 chưa chấm');
      this._setText('repsLeft', `${target} lần còn lại`);
      this._setText('progressPct', '0%');
      this._setText('formScorePct', '--%');
      this._setText('primaryAngleVal', '--°');
      this._setText('torsoAngleVal', '--°');
      this._setText('eloPreview', '+0 ELO');

      this._updateRingSlot('progressRing', 0, 'var(--lime, #b7f52b)');
      this._updateRingSlot('formScoreRing', 0, 'var(--lime, #b7f52b)');
      this._updateSegmentedBar(0, target);
      this._forEachSlot('primaryBar', (bar) => { bar.style.width = '0%'; });
      this._forEachSlot('torsoBar', (bar) => { bar.style.width = '0%'; });
      this._stylePillBadge('primaryAngleStatus', 'CHỜ', 'idle');
      this._stylePillBadge('chkDepthBadge', 'CHỜ ĐỘ SÂU', 'idle');
      this._stylePillBadge('chkPlankBadge', meta.id === 'pushup' ? 'TRỤC PLANK' : 'TRỤC LƯNG', 'idle');

      this._setRootVars({
        '--sf-reps': 0,
        '--sf-target-reps': target,
        '--sf-progress-pct': '0%',
        '--sf-form-score': 100,
        '--sf-primary-angle': 0,
        '--sf-torso-angle': 0
      });
    }

    _stylePillBadge(slotName, text, tone) {
      const palettes = {
        valid: { bg: 'rgba(183, 245, 43, 0.20)', border: 'rgba(183, 245, 43, 0.45)', color: '#b7f52b' },
        active: { bg: 'rgba(34, 211, 238, 0.18)', border: 'rgba(34, 211, 238, 0.42)', color: '#22d3ee' },
        warn: { bg: 'rgba(255, 91, 110, 0.22)', border: 'rgba(255, 91, 110, 0.55)', color: '#ff5b6e' },
        idle: { bg: 'rgba(148, 163, 184, 0.16)', border: 'rgba(148, 163, 184, 0.30)', color: '#cbd5e1' }
      };
      const pal = palettes[tone] || palettes.idle;
      this._forEachSlot(slotName, (el) => {
        el.textContent = text;
        el.setAttribute('data-sf-valid', tone === 'valid' ? 'true' : 'false');
        el.setAttribute('data-sf-tone', tone);
        el.style.backgroundColor = pal.bg;
        el.style.borderColor = pal.border;
        el.style.color = pal.color;
      });
    }

    /* --- Universal Ring Renderer: Adapts to ANY SVG <circle>/<path> OR CSS Ring --- */
    _updateRingSlot(slotName, pct, strokeColor = 'var(--lime, #b7f52b)') {
      const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
      this._forEachSlot(slotName, (el) => {
        if (typeof el.getTotalLength === 'function') {
          let totalLen = Number(el.dataset.sfCachedLen) || 0;
          if (!totalLen || totalLen <= 0) {
            try {
              totalLen = el.getTotalLength();
              if (totalLen > 0) el.dataset.sfCachedLen = String(totalLen);
            } catch (e) {
              const rAttr = Number(el.getAttribute('r')) || 40;
              totalLen = 2 * Math.PI * rAttr;
            }
          }
          const offset = totalLen - (clamped / 100) * totalLen;
          el.setAttribute('stroke-dasharray', `${totalLen.toFixed(2)}`);
          el.setAttribute('stroke-dashoffset', `${offset.toFixed(2)}`);
          el.setAttribute('stroke', strokeColor);
        } else {
          // HTML/CSS conic-gradient ring fallback
          el.style.setProperty('--sf-ring-pct', `${clamped}%`);
          el.style.background = `conic-gradient(${strokeColor} 0 ${clamped}%, var(--panel-2, rgba(255,255,255,0.1)) ${clamped}%)`;
        }
      });
    }

    _updateProgressRing(pct) {
      this._updateRingSlot('progressRing', pct, 'var(--lime, #b7f52b)');
    }

    /* --- Universal Segmented Bar: Adapts to Flex or Grid Containers --- */
    _updateSegmentedBar(completed, target) {
      const count = Math.max(1, Math.min(40, parseInt(target, 10) || 12));
      this._forEachSlot('segmentedBar', (container) => {
        const key = count + '/' + completed;
        if (container.dataset.sfProgress === key && container.children.length === count) return;
        container.dataset.sfProgress = key;
        const computed = global.getComputedStyle ? global.getComputedStyle(container) : null;
        if (computed && computed.display === 'grid') {
          container.style.gridTemplateColumns = `repeat(${count}, minmax(0, 1fr))`;
        }
        if (container.children.length !== count) {
          container.innerHTML = '';
          for (let i = 0; i < count; i++) {
            const seg = document.createElement('div');
            container.appendChild(seg);
          }
        }
        for (let i = 0; i < container.children.length; i++) {
          const seg = container.children[i];
          const done = i < completed;
          seg.setAttribute('data-sf-done', done ? 'true' : 'false');
          seg.style.flex = '1 1 0%';
          seg.style.height = '100%';
          seg.style.minHeight = '6px';
          seg.style.borderRadius = '999px';
          seg.style.transition = 'background-color 0.2s ease, box-shadow 0.2s ease';
          seg.style.background = done ? 'var(--lime, #b7f52b)' : 'var(--panel-2, rgba(148,163,184,0.22))';
          seg.style.boxShadow = done ? '0 0 8px rgba(183,245,43,0.4)' : 'none';
        }
      });
    }

    /* --- Main 60 FPS Telemetry Render Pass (Null-Safe & Non-Destructive) --- */
    renderTelemetry(snap) {
      if (!snap) return;

      const meta = snap.exercise_meta || this.engine.getActiveEvaluator().meta;
      const pAngle = Number(snap.primary_angle) || 0;
      const tAngle = snap.has_person === false ? 0 : Number(snap.torso_angle) || 0;
      const pText = pAngle > 0 ? `${Math.round(pAngle)}°` : '--°';
      const tText = (tAngle > 0 || pAngle > 0) ? `${tAngle.toFixed(1)}°` : '--°';

      // 1. Telemetry & FPS
      this._setText('fpsBadge', snap.fps_badge);
      this._setText('fpsShort', `${snap.fps} FPS`);

      // 2. Reps, Target, Ring & Segmented Bar
      this._setText('reps', snap.reps_count);
      this._setText('repsSlash', `/ ${snap.target_reps}`);
      this._setText('repsCompleted', `Đã hoàn thành: ${snap.reps_count}/${snap.target_reps}`);
      const unknown = Number(snap.unassessed_reps) || 0;
      this._setText('repVerdicts', `${snap.invalid_reps_count || 0} lỗi · ${unknown} chưa chấm`);
      this._setText('repsLeft', `${snap.reps_remaining} lần còn lại`);
      this._setText('targetLabel', `Mục tiêu: ${snap.target_reps}`);
      this._setText('progressPct', `${snap.progress_pct}%`);
      this._setText('eloPreview', `+${snap.elo_preview} ELO`);

      this._updateProgressRing(snap.progress_pct);
      this._updateSegmentedBar(snap.reps_count, snap.target_reps);

      // 2b. Biomechanical Technical Form Score Gauge (0-100%)
      const totalAttempts = (Number(snap.reps_count) || 0) + (Number(snap.invalid_reps_count) || 0);
      const isPushup = snap.exercise === 'pushup';
      const limitedDepth = snap.has_person && snap.depth_view_limited;
      const limitedPosture = snap.has_person && snap.form_view_limited;
      const viewGuidance = limitedPosture
        ? 'Quay ngang, giữ vai, hông và cổ chân trong khung hình để đo trục cơ thể.'
        : 'Chưa đủ dữ liệu 3D. Giữ cả hai chân trong khung hoặc quay ngang.';
      let displayFormScore = null;
      if (totalAttempts > 0) {
        displayFormScore = Math.round(Number(snap.form_score ?? 100));
      }

      if (limitedDepth || limitedPosture) {
        this._setText('formScorePct', '--%');
        this._updateRingSlot('formScoreRing', 0, '#fbbf24');
        this._setText('scoreTitle', 'Góc quay hạn chế');
        this._setText('scoreDesc', viewGuidance);
      } else if (displayFormScore === null) {
        this._setText('formScorePct', '--%');
        this._updateRingSlot('formScoreRing', 0, 'var(--lime, #b7f52b)');
        this._setText('scoreTitle', 'Tiêu chí kỹ thuật của ứng dụng');
        this._setText(
          'scoreDesc',
          isPushup
            ? 'Giữ vai, hông, cổ chân và ít nhất một cánh tay trong khung hình.'
            : 'Giữ hông, gối và bàn chân trong khung hình. Ưu tiên góc quay ngang.'
        );
      } else {
        const ringColor = displayFormScore >= 85
          ? 'var(--lime, #b7f52b)'
          : (displayFormScore >= 70 ? '#fbbf24' : 'var(--coral, #ff5b6e)');
        this._setText('formScorePct', `${displayFormScore}%`);
        this._updateRingSlot('formScoreRing', displayFormScore, ringColor);

        if (!snap.is_form_correct && snap.state !== 'READY') {
          this._setText('scoreTitle', 'Cần điều chỉnh tư thế');
          this._setText('scoreDesc', snap.feedback);
        } else if (displayFormScore >= 90) {
          this._setText('scoreTitle', totalAttempts > 0 ? `Xuất sắc (${snap.reps_count}/${totalAttempts} rep đạt)` : 'Trục cơ thể tối ưu');
          this._setText(
            'scoreDesc',
            isPushup
              ? `Đối xứng hai tay ước tính ${Math.round(snap.symmetry_score || 98)}%.`
              : `Đối xứng hai chân ước tính ${Math.round(snap.symmetry_score || 98)}%.`
          );
        } else {
          this._setText('scoreTitle', `Đạt yêu cầu (${snap.reps_count}/${totalAttempts} rep đạt)`);
          this._setText(
            'scoreDesc',
            isPushup
              ? meta.criteria
              : 'Chú ý độ sâu và giữ ngực mở thẳng.'
          );
        }
      }

      // 3. Angles & Live Bars
      this._setText('primaryBadgeLabel', meta.badgePrimary);
      this._setText('torsoBadgeLabel', meta.badgeSecondary);
      this._setText('panelPrimaryLabel', meta.primaryJointLabel);
      this._setText('panelTorsoLabel', meta.secondaryJointLabel);
      this._setText('primaryAngleVal', pText);
      this._setText('torsoAngleVal', tText);

      if (limitedDepth) {
        this._stylePillBadge('primaryAngleStatus', 'GÓC QUAY HẠN CHẾ', 'warn');
        this._stylePillBadge('chkDepthBadge', 'CHƯA XÁC NHẬN ĐỘ SÂU', 'warn');
      } else if (snap.is_valid_depth) {
        this._stylePillBadge('primaryAngleStatus', 'ĐẠT CHUẨN', 'valid');
        this._stylePillBadge('chkDepthBadge', 'ĐỘ SÂU ĐẠT CHUẨN', 'valid');
      } else if (pAngle > 0 && snap.has_person) {
        this._stylePillBadge('primaryAngleStatus', 'ĐANG ĐO', 'active');
        this._stylePillBadge('chkDepthBadge', isPushup ? `MỤC TIÊU ≤ ${meta.validDepthMax}°` : 'MỤC TIÊU: HÔNG NGANG GỐI', 'active');
      } else {
        this._stylePillBadge('primaryAngleStatus', 'CHỜ', 'idle');
        this._stylePillBadge('chkDepthBadge', 'CHỜ ĐỘ SÂU', 'idle');
      }

      this._forEachSlot('primaryBar', (bar) => {
        const wPct = pAngle > 0 ? Math.min(100, Math.max(6, Math.round((pAngle / 180) * 100))) : 0;
        bar.style.width = `${wPct}%`;
        bar.style.background = limitedDepth ? '#fbbf24' : (snap.is_valid_depth ? 'var(--lime, #b7f52b)' : 'var(--cyan, #22d3ee)');
      });

      this._forEachSlot('torsoBar', (bar) => {
        let wPct = 0;
        if (tAngle > 0 || pAngle > 0) {
          wPct = isPushup
            ? Math.min(100, Math.max(10, Math.round(((tAngle || 175) / 180) * 100)))
            : Math.min(100, Math.max(12, Math.round(((tAngle || 12) / 60) * 100)));
        }
        bar.style.width = `${wPct}%`;
        bar.style.background = limitedPosture ? '#fbbf24' : (snap.is_form_correct ? 'var(--lime, #b7f52b)' : 'var(--coral, #ff5b6e)');
      });

      // 4. Diagnostic Posture Badge
      if (!snap.has_person || pAngle === 0) {
        this._stylePillBadge('chkPlankBadge', isPushup ? 'TRỤC PLANK' : 'TRỤC LƯNG', 'idle');
      } else if (limitedPosture) {
        this._stylePillBadge('chkPlankBadge', 'CHƯA XÁC NHẬN TRỤC PLANK', 'warn');
      } else if (snap.is_form_correct) {
        this._stylePillBadge('chkPlankBadge', isPushup ? 'TRỤC PLANK ỔN ĐỊNH' : 'TRỤC THÂN ỔN ĐỊNH', 'valid');
      } else {
        this._stylePillBadge('chkPlankBadge', isPushup ? 'CẢNH BÁO VÕNG LƯNG' : 'CẢNH BÁO ĐỔ LƯNG', 'warn');
      }

      // 5. Coach Feedback Banner (Non-destructive: preserves UI classes & uses inline SVG)
      let feedbackText = snap.feedback;
      let prefixStr = '[TƯ THẾ SẴN SÀNG]';
      let iconSvg = INLINE_ICONS.READY;
      let accentColor = 'var(--lime, #b7f52b)';
      let borderColor = 'rgba(183,245,43,0.45)';
      let tone = 'ready';

      if (!snap.has_person) {
        prefixStr = '[CHỜ NGƯỜI TẬP]';
        iconSvg = INLINE_ICONS.NO_PERSON;
        accentColor = 'var(--muted, #94a3b8)';
        borderColor = 'rgba(255,255,255,0.20)';
        tone = 'no-person';
      } else if (snap.is_calibrating) {
        prefixStr = '[ĐANG HIỆU CHUẨN]';
        iconSvg = INLINE_ICONS.CALIBRATING;
        accentColor = '#fbbf24';
        borderColor = 'rgba(251,191,36,0.55)';
        tone = 'calibrating';
      } else if (snap.feedback_code === 'REP_UNASSESSED') {
        prefixStr = '[CHƯA ĐỦ DỮ LIỆU CHẤM]';
        iconSvg = INLINE_ICONS.FORM_WARN;
        accentColor = '#fbbf24';
        borderColor = 'rgba(251,191,36,0.55)';
        tone = 'warn';
      } else if (['FORM_WARN', 'WRIST_MOVED', 'VISIBILITY_WARN'].includes(snap.feedback_code) || (!snap.is_form_correct && snap.state !== 'READY')) {
        prefixStr = '[CẢNH BÁO KỸ THUẬT]';
        iconSvg = INLINE_ICONS.FORM_WARN;
        accentColor = '#ff5b6e';
        borderColor = 'rgba(255,91,110,0.70)';
        tone = 'warn';
      } else if (limitedDepth || limitedPosture) {
        prefixStr = '[GÓC QUAY HẠN CHẾ]';
        feedbackText = viewGuidance;
        iconSvg = INLINE_ICONS.FORM_WARN;
        accentColor = '#fbbf24';
        borderColor = 'rgba(251,191,36,0.55)';
        tone = 'warn';
      } else if (snap.state === 'BOTTOM') {
        prefixStr = '[ĐỘ SÂU ĐẠT CHUẨN]';
        iconSvg = INLINE_ICONS.GOOD_DEPTH;
        accentColor = 'var(--lime, #b7f52b)';
        borderColor = 'rgba(183,245,43,0.80)';
        tone = 'good';
      } else if (snap.state === 'DOWN') {
        prefixStr = '[ĐANG HẠ TRỌNG TÂM]';
        iconSvg = INLINE_ICONS.DESCENDING;
        accentColor = '#22d3ee';
        borderColor = 'rgba(34,211,238,0.55)';
        tone = 'descending';
      } else if (snap.state === 'UP') {
        prefixStr = '[ĐANG ĐẨY LÊN]';
        iconSvg = INLINE_ICONS.ASCENDING;
        accentColor = 'var(--lime, #b7f52b)';
        borderColor = 'rgba(183,245,43,0.60)';
        tone = 'ascending';
      }

      this._setText('feedbackText', feedbackText);
      this._forEachSlot('feedbackPrefix', (el) => {
        if (el.textContent !== prefixStr) el.textContent = prefixStr;
        el.style.color = accentColor;
      });
      this._forEachSlot('feedbackIcon', (el) => {
        el.classList.remove('material-symbols-outlined');
        el.style.color = accentColor;
        if (el.dataset.sfIconTone !== tone) {
          el.dataset.sfIconTone = tone;
          el.innerHTML = iconSvg;
        }
      });
      this._forEachSlot('feedbackBanner', (el) => {
        el.setAttribute('data-sf-tone', tone);
        el.style.borderColor = borderColor;
      });

      // 6. Publish Live CSS Variables & State Attributes for Reactive CSS Themes
      this._setRootAttr('data-sf-state', snap.state);
      this._setRootAttr('data-sf-form', snap.is_form_correct ? 'valid' : 'invalid');
      this._setRootVars({
        '--sf-reps': snap.reps_count,
        '--sf-target-reps': snap.target_reps,
        '--sf-progress-pct': `${snap.progress_pct}%`,
        '--sf-primary-angle': pAngle,
        '--sf-torso-angle': tAngle,
        '--sf-form-score': snap.form_score
      });
    }
  }

  global.StreakFitUIAdapter = StreakFitUIAdapter;
})(window);
