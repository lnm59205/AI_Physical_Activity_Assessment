/**
 * Thin WebSocket Studio Client for STREAK.FIT
 * Captures webcam frames (640x360) and streams them to the unified Python
 * BiomechanicsEngine over WS /ws/live, then renders returned telemetry & skeleton.
 */
(function (global) {
  'use strict';

  const SKELETON_EDGES = [
    [11, 12], [11, 13], [13, 15],
    [12, 14], [14, 16],
    [11, 23], [12, 24], [23, 24],
    [23, 25], [25, 27],
    [24, 26], [26, 28],
  ];

  class PythonWsStudioEngine {
    constructor(options = {}) {
      this.options = Object.assign({
        wsPath: '/ws/live',
        initialExercise: 'squat',
        captureWidth: 640,
        captureHeight: 360,
        jpegQuality: 0.72,
      }, options);

      this.exercise = this.options.initialExercise || 'squat';
      this.isStreaming = false;
      this.isCalibrating = false;
      this.cameraDeviceId = '';
      this._listeners = new Map();
      this._stream = null;
      this._ws = null;
      this._timer = null;
      this._frameId = this._generation = 0;
      this._startTime = 0;
      this._videoEl = null;
      this._canvasEl = null;
      this._offscreen = document.createElement('canvas');
      this._offscreen.width = this.options.captureWidth;
      this._offscreen.height = this.options.captureHeight;
      this._offCtx = this._offscreen.getContext('2d');
    }

    on(evt, fn) {
      if (!this._listeners.has(evt)) this._listeners.set(evt, new Set());
      this._listeners.get(evt).add(fn);
      return () => this.off(evt, fn);
    }

    off(evt, fn) {
      this._listeners.get(evt)?.delete(fn);
    }

    _emit(evt, payload) {
      this._listeners.get(evt)?.forEach((fn) => {
        try { fn(payload); } catch (err) { console.error('[PythonWsStudioEngine]', err); }
      });
    }

    setCameraDevice(deviceId) {
      this.cameraDeviceId = deviceId || '';
    }

    attachMedia({videoElement, canvasElement}) {
      this._videoEl = videoElement;
      this._canvasEl = canvasElement;
    }

    get webcamStream() { return this._stream; }
    get ws() { return this._ws; }
    getTargetReps() { return Number(this.options.getTargetReps?.()) || 12; }
    getExerciseMeta() {
      const labels = {
        squat: ['Góc gối', 'Nghiêng thân'], pushup: ['Góc khuỷu', 'Trục vai – hông – chân'],
        pike_pushup: ['Góc khuỷu', 'Góc hông'], situp: ['Gập thân', 'Nâng chân / thân'],
        good_morning: ['Gập hông', 'Góc gối']
      };
      const [primary, secondary] = labels[this.exercise];
      return {id:this.exercise, name:this.exercise, criteria:'', ...this.options.metadata?.[this.exercise],
        primaryJointLabel:primary, secondaryJointLabel:secondary, badgePrimary:primary, badgeSecondary:secondary};
    }

    _clear() {
      this._pending = this.lastTelemetry = null;
      this._startTime = performance.now();
      this._presented = 0;
      this.stats = {captured:0, skipped:0, drawn:0, samples:[]};
      const c = this._canvasEl;
      c?.getContext('2d').clearRect(0,0,c.width,c.height);
    }

    setExercise(exerciseType) {
      this._clear();
      this.exercise = exerciseType || 'squat';
      if (this._ws && this._ws.readyState === WebSocket.OPEN) {
        this._ws.send(JSON.stringify({ action: 'change_exercise', exercise: this.exercise }));
      }
      this._emit('stateChange', { type: 'exerciseChanged', exercise: this.exercise });
    }

    resetSession() {
      this._clear();
      if (this._ws && this._ws.readyState === WebSocket.OPEN) {
        this._ws.send(JSON.stringify({ action: 'reset' }));
      }
      this._emit('stateChange', { type: 'resetCompleted', exercise: this.exercise });
    }

    reset() {
      this.resetSession();
    }

    resetMetrics() {
      this.resetSession();
    }

    async toggle() {
      if (this.isStreaming || this.starting) {
        this.stop();
      } else {
        await this.start();
      }
    }

    startCalibration(seconds = 3, onComplete) {
      this.isCalibrating = true;
      setTimeout(() => {
        this.isCalibrating = false;
        if (typeof onComplete === 'function') onComplete();
      }, Math.max(0, Number(seconds) || 0) * 1000);
    }

    relockTarget() {
      if (this._ws && this._ws.readyState === WebSocket.OPEN) {
        this._pending = null;
        this._ws.send(JSON.stringify({ action: 'relock_target' }));
      }
    }

    exportTiming() {
      if (!this.stats?.drawn) return;
      const report = {source:'browser_capture', exercise:this.exercise,
        exported_at:new Date().toISOString(), fps:this.lastTelemetry.fps, ...this.stats};
      const link = document.createElement('a');
      link.href = URL.createObjectURL(new Blob([JSON.stringify(report)],{type:'application/json'}));
      link.download = 'timing-' + this.options.captureHeight + '-' + Date.now() + '.json';
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),1000);
    }

    async start() {
      if (this.isStreaming || this.starting) return;
      this.starting = true;
      this._emit('stateChange',{type:'connecting'});
      const generation = ++this._generation;
      const fail = message => {
        if (generation !== this._generation) return;
        this.stop();
        this._emit('error', new Error(message));
      };
      const constraints = {
        audio: false,
        video: {
          width: { ideal: this.options.captureWidth },
          height: { ideal: this.options.captureHeight },
          frameRate: { ideal: 30 },
          ...(this.cameraDeviceId ? { deviceId: { exact: this.cameraDeviceId } } : {}),
        },
      };

      try {
        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        if (generation !== this._generation) {
          stream.getTracks().forEach(track => track.stop());
          return;
        }
        this._stream = stream;
        stream.getVideoTracks()[0].onended = () => fail('Camera đã ngắt. Hãy bật lại.');
        this._videoEl.srcObject = stream;
        await this._videoEl.play();
        if (generation !== this._generation) return;
        const protocol = location.protocol === 'https:' ? 'wss://' : 'ws://';
        const socket = this._ws = new WebSocket(protocol + location.host + this.options.wsPath + '?exercise=' + this.exercise);
        const disconnected = () => fail('Mất kết nối Python. Kiểm tra máy chủ và bật lại camera.');
        this._timer = setTimeout(disconnected, 15000);
        socket.onerror = socket.onclose = disconnected;
        socket.onopen = () => {
          if (socket !== this._ws) return;
          clearTimeout(this._timer);
          this.starting = false;
          this.isStreaming = true;
          this._clear();
          socket.send(JSON.stringify({action:'change_exercise',exercise:this.exercise}));
          this._emit('stateChange',{type:'cameraStarted',exercise:this.exercise,workoutSeconds:0});
          this._scheduleLoop();
        };
        socket.onmessage = event => {
          if (this._ws !== socket) return;
          const data = JSON.parse(event.data);
          const frame = this._pending;
          if (data.type !== 'result' || !frame || data.frame_id !== frame.id || data.exercise !== this.exercise) return;
          this._pending = null;
          const elapsed = (performance.now()-this._startTime)/1000;
          const target = this.getTargetReps();
          Object.assign(data, {workout_seconds:Math.floor(elapsed), exercise_meta:{...this.getExerciseMeta(),...data.exercise_meta},
            target_reps:target, reps_remaining:Math.max(0,target-data.reps_count),
            progress_pct:Math.min(100,Math.round(100*data.reps_count/target)),elo_preview:0});
          if (this._videoEl.videoWidth && Math.abs(this._videoEl.videoWidth/this._videoEl.videoHeight -
              this._offscreen.width/this._offscreen.height) > .01) {
            const c = this._canvasEl;
            c?.getContext('2d').clearRect(0,0,c.width,c.height);
            return;
          }
          this._drawSkeleton(data);
          const stats = this.stats;
          stats.drawn++;
          stats.samples.push({id:frame.id, at:performance.now()-this._startTime, ms:performance.now()-frame.start, inference_ms:data.inference_ms,
            math_ms:data.math_ms, lock:data.target_lock_status, width:this._offscreen.width,height:this._offscreen.height});
          if (stats.samples.length > 3600) stats.samples.shift();
          data.fps = +(stats.drawn/Math.max(elapsed,.001)).toFixed(1);
          data.fps_badge = data.fps + ' FPS';
          this.lastTelemetry = data;
          this._emit('telemetry', data);
          if (data.rep_just_completed) this._emit('rep', data);
        };
      } catch (error) { fail('Không mở được camera. ' + error.message); }
    }

    stop() {
      ++this._generation;
      this.starting = this.isStreaming = false;
      clearTimeout(this._timer);
      this._videoEl?.cancelVideoFrameCallback?.(this._callback);
      this._ws?.close();
      this._ws = null;
      this._stream?.getTracks().forEach(t => t.stop());
      this._stream = null;
      if (this._videoEl) this._videoEl.srcObject = null;
      this._clear();
      this._emit('stateChange', { type: 'cameraStopped', exercise: this.exercise });
    }

    _scheduleLoop() {
      if (!this.isStreaming) return;
      const next = (_, metadata) => {
        if (metadata?.presentedFrames) {
          if (this._presented) this.stats.skipped += Math.max(0,metadata.presentedFrames-this._presented-1);
          this._presented = metadata.presentedFrames;
        }
        this._captureAndSend();
        this._scheduleLoop();
      };
      if (this._videoEl.requestVideoFrameCallback) this._callback = this._videoEl.requestVideoFrameCallback(next);
      else this._timer = setTimeout(next,33);
    }

    _captureAndSend() {
      if (!this.isStreaming || this._ws?.readyState !== 1 || this._videoEl.readyState < 2) return;
      if (this._pending) {
        this.stats.skipped++;
        if (performance.now()-this._pending.start > 8000) this._ws.close();
        return;
      }
      const {videoWidth:w,videoHeight:h} = this._videoEl;
      const scale = Math.min(1,this.options.captureWidth/w,this.options.captureHeight/h);
      const frame = this._pending = {id:++this._frameId,start:performance.now()};
      this.stats.captured++;
      this._offscreen.width = Math.round(w*scale);
      this._offscreen.height = Math.round(h*scale);
      this._offCtx.drawImage(this._videoEl,0,0,this._offscreen.width,this._offscreen.height);
      this._offscreen.toBlob(blob => {
        if (frame !== this._pending || this._ws?.readyState !== 1) return;
        if (!blob) { this._pending = null; return; }
        const header = new DataView(new ArrayBuffer(8));
        header.setUint32(0,0x53463031); // SF01 + frame id
        header.setUint32(4,frame.id);
        this._ws.send(new Blob([header,blob]));
      },'image/jpeg',this.options.jpegQuality);
    }

    _drawSkeleton(telemetry) {
      if (!this._canvasEl || !this._videoEl) return;
      const w = this._videoEl.videoWidth || this.options.captureWidth;
      const h = this._videoEl.videoHeight || this.options.captureHeight;
      if (this._canvasEl.width !== w || this._canvasEl.height !== h) {
        this._canvasEl.width = w;
        this._canvasEl.height = h;
      }
      const ctx = this._canvasEl.getContext('2d');
      ctx.clearRect(0, 0, w, h);

      const lms = telemetry.landmarks;
      if (!lms || !Object.keys(lms).length) return;
      // Match skeleton to its source image. CSS mirrors both layers exactly once.
      ctx.drawImage(this._offscreen,0,0,w,h);

      const isUnassessable = telemetry.assessment_status === 'UNASSESSABLE' || telemetry.state === 'UNASSESSABLE';
      const strokeColor = isUnassessable ? '#f59e0b' : (telemetry.is_form_correct ? '#22c55e' : '#ef4444');

      ctx.lineWidth = 3;
      ctx.strokeStyle = strokeColor;
      for (const [a, b] of SKELETON_EDGES) {
        const pa = lms[a];
        const pb = lms[b];
        if (!pa || !pb || (pa.vis ?? 1) < 0.3 || (pb.vis ?? 1) < 0.3) continue;
        ctx.beginPath();
        ctx.moveTo(pa.x * w, pa.y * h);
        ctx.lineTo(pb.x * w, pb.y * h);
        ctx.stroke();
      }

      for (const key of Object.keys(lms)) {
        const pt = lms[key];
        if (!pt || (pt.vis ?? 1) < 0.3) continue;
        ctx.beginPath();
        ctx.arc(pt.x * w, pt.y * h, 5, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = strokeColor;
        ctx.stroke();
      }
    }
  }

  global.PythonWsStudioEngine = PythonWsStudioEngine;
})(window);
