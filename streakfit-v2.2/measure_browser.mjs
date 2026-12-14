import { spawn, execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const input = process.argv[2];
const chrome = process.argv[3] || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const outputPath = process.env.STREAKFIT_BROWSER_OUTPUT || 'docs/BROWSER_SMOKE_RESULTS.json';
if (!input || !existsSync(input) || !existsSync(chrome)) {
  throw new Error('Usage: node measure_browser.mjs video.mp4 [path/to/chrome.exe]');
}

async function retry(fn, reason, tries = 100) {
  for (let i = 0; i < tries; i++) {
    try {
      const result = await fn();
      if (result) return result;
    } catch (error) {
      if (i === tries - 1) throw error;
    }
    await pause(200);
  }
  throw new Error(reason);
}

async function freePort() {
  const server = createServer();
  await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
  const port = server.address().port;
  await new Promise(resolve => server.close(resolve));
  return port;
}

async function connect(url) {
  const ws = new WebSocket(url);
  await new Promise((resolve, reject) => {
    ws.addEventListener('open', resolve, { once: true });
    ws.addEventListener('error', reject, { once: true });
  });
  let id = 0;
  const calls = new Map();
  ws.addEventListener('message', event => {
    const msg = JSON.parse(event.data);
    const pending = calls.get(msg.id);
    if (!pending) return;
    calls.delete(msg.id);
    clearTimeout(pending.timer);
    if (msg.error) pending.reject(new Error(msg.error.message));
    else pending.resolve(msg.result);
  });
  return {
    close: () => ws.close(),
    send(method, params = {}) {
      const request = ++id;
      return new Promise((resolve, reject) => {
        const timer = globalThis.setTimeout(() => {
          calls.delete(request);
          reject(new Error(`CDP timeout: ${method}`));
        }, 85000);
        calls.set(request, { resolve, reject, timer });
        ws.send(JSON.stringify({ id: request, method, params }));
      });
    },
  };
}

const scratch = await mkdtemp(path.join(tmpdir(), 'streakfit-browser-'));
const processes = [];
let client;
try {
  const fake = path.join(scratch, 'capture.y4m');
  const uploadClip = path.join(scratch, 'upload.mp4');
  const ffmpeg = execFileSync('python', ['-B', '-c', 'import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())'], { encoding: 'utf8' }).trim();
  execFileSync(ffmpeg, [
    '-loglevel', 'error', '-y', '-i', path.resolve(input), '-an', '-t', '8',
    '-vf', 'scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2,fps=30', '-pix_fmt', 'yuv420p', fake,
  ], { windowsHide: true });
  execFileSync(ffmpeg, [
    '-loglevel', 'error', '-y', '-i', fake, '-t', '4', '-c:v', 'libx264', '-preset', 'ultrafast', uploadClip,
  ], { windowsHide: true });
  const port = await freePort();
  const base = `http://127.0.0.1:${port}`;
  const application = spawn('python', ['-B', '-m', 'uvicorn', 'server.app:app', '--host', '127.0.0.1', '--port', String(port)], {
    windowsHide: true, stdio: ['ignore', 'ignore', 'inherit'],
  });
  processes.push(application);
  const status = await retry(async () => {
    const res = await fetch(`${base}/api/exercises`, { signal: AbortSignal.timeout(800) });
    return res.ok && res.status;
  }, 'App unavailable');

  const profile = path.join(scratch, 'profile');
  const browserArgs = [
    '--headless=new', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--no-first-run',
    '--enable-unsafe-swiftshader', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
    `--use-file-for-fake-video-capture=${fake}`, '--remote-debugging-port=0',
    `--user-data-dir=${profile}`, 'about:blank',
  ];
  if (process.env.STREAKFIT_BROWSER_SOFTWARE === '1') browserArgs.unshift('--use-angle=swiftshader');
  const browser = spawn(chrome, browserArgs, { windowsHide: true, stdio: 'ignore' });
  processes.push(browser);
  const portFile = path.join(profile, 'DevToolsActivePort');
  const debugPort = await retry(async () => (await readFile(portFile, 'utf8')).split('\n')[0], 'Chrome CDP unavailable');
  const target = await retry(async () => {
    const targets = await (await fetch(`http://127.0.0.1:${debugPort}/json/list`)).json();
    return targets.find(t => t.type === 'page' && t.webSocketDebuggerUrl);
  }, 'Browser page unavailable');
  client = await connect(target.webSocketDebuggerUrl);
  await client.send('Page.navigate', { url: `${base}/api/exercises` });
  await retry(async () => {
    const value = await client.send('Runtime.evaluate', { expression: 'document.head && document.body && document.readyState !== "loading" && location.origin' });
    return value.result?.value === base;
  }, 'Browser did not reach localhost');

  const browserResult = await client.send('Runtime.evaluate', { awaitPromise: true, returnByValue: true, expression: `(async () => {
    for (const src of ['/static/mediapipe/pose.js', '/static/core/pose_engine.js', '/static/core/ui_adapter.js']) {
      await new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = src;
        script.onload = resolve;
        script.onerror = reject;
        document.head.appendChild(script);
      });
    }
    const video = document.createElement('video');
    const canvas = document.createElement('canvas');
    video.dataset.sfVideo = '';
    canvas.dataset.sfCanvas = '';
    document.body.append(video, canvas);
    const engine = new window.StreakFitEngine({ calibrationSeconds: 1, syncWorkout: false });
    let lockedFrames = 0, leftFrames = 0;
    engine.on('telemetry', s => {
      if (s.target_lock_status !== 'locked' || !engine._lockedTorso) return;
      lockedFrames++;
      if (engine._lockedTorso.x < video.videoWidth / video.videoHeight / 2) leftFrames++;
    });
    const slots = Object.fromEntries(['form_score', 'depth_status', 'plank_status'].map(name => {
      const slot = document.createElement('span');
      slot.dataset.sfBind = name;
      document.body.append(slot);
      return [name, slot];
    }));
    const adapter = new window.StreakFitUIAdapter(engine);
    let cameraError = null;
    engine.on('error', error => { cameraError = error?.message || String(error); });
    const baseFrame = {
      is_streaming: true, has_person: true, primary_angle: 80, torso_angle: 155,
      is_valid_depth: true, is_form_correct: true, state: 'BOTTOM', form_score: 100,
      reps_count: 1, invalid_reps_count: 0, target_reps: 5, progress_pct: 20,
    };
    adapter.renderTelemetry({ ...baseFrame, exercise: 'squat', depth_view_limited: true });
    const limitedSquat = slots.form_score.textContent === '--%' &&
      slots.depth_status.textContent === 'CHƯA XÁC NHẬN ĐỘ SÂU';
    adapter.renderTelemetry({ ...baseFrame, exercise: 'pushup', form_view_limited: true });
    const limitedPushup = slots.form_score.textContent === '--%' &&
      slots.plank_status.textContent === 'CHƯA XÁC NHẬN TRỤC PLANK';
    adapter.renderTelemetry({ ...baseFrame, exercise: 'squat' });
    const clearView = slots.form_score.textContent === '100%' &&
      slots.depth_status.textContent === 'ĐỘ SÂU ĐẠT CHUẨN';
    if (!(limitedSquat && limitedPushup && clearView)) {
      throw new Error('The technical score did not respect view limits');
    }
    const beforeStart = engine.getPerformanceReport();
    const started = await engine.start(video, canvas);
    const initialStatus = { started, beforeStart, camera_error: cameraError, view_feedback: { limitedSquat, limitedPushup, clearView } };
    if (!started) return initialStatus;
    const renderer = (() => {
      const gl = document.createElement('canvas').getContext('webgl');
      const debug = gl?.getExtension('WEBGL_debug_renderer_info');
      return debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : null;
    })();
    const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
    const warmupAt = performance.now();
    for (let i = 0; i < 90; i++) {
      const current = engine.getPerformanceReport();
      if ((current.engine === 'webgl_gpu' || current.engine === 'wasm_cpu' || current.local_pose_error) && current.sample_count >= 3) break;
      await wait(400);
    }
    const warmup = engine.getPerformanceReport();
    const warmupSeconds = (performance.now() - warmupAt) / 1000;
    engine.resetPerformanceCounters();
    lockedFrames = leftFrames = 0;
    const measurementAt = performance.now();
    await wait(12000);
    const settings = engine.webcamStream?.getVideoTracks()[0]?.getSettings();
    const report = {
      ...initialStatus, ...engine.getPerformanceReport(), user_agent: navigator.userAgent,
      warmup_seconds: Number(warmupSeconds.toFixed(2)), warmup,
      measurement_seconds: Number(((performance.now() - measurementAt) / 1000).toFixed(2)),
      webgl_renderer: renderer, track_settings: {
        width: settings?.width, height: settings?.height, frameRate: settings?.frameRate,
      },
      session: engine.getSessionSummary(), lockedFrames, leftFrames, camera_error: cameraError,
    };
    engine.stop();
    return report;
  })()` });
  if (browserResult.exceptionDetails) {
    throw new Error(browserResult.exceptionDetails.exception?.description || browserResult.exceptionDetails.text);
  }
  const browserReport = browserResult.result.value;
  if (!browserReport?.started || browserReport.sample_count === 0) {
    throw new Error(`Browser pipeline did not produce samples: ${JSON.stringify(browserReport)}`);
  }
  console.log('Camera benchmark:', JSON.stringify(browserReport));
  const file = new Blob([readFileSync(uploadClip)], { type: 'video/mp4' });
  const body = new FormData();
  body.append('file', file, path.basename(input));
  body.append('exercise', 'squat');
  const upload = await fetch(`${base}/api/upload-video`, { method: 'POST', body, signal: AbortSignal.timeout(100000) });
  const data = await upload.json();
  const output = {
    input: path.basename(input), camera_source: '30 FPS recorded video through Chrome fake camera', upload_excerpt_sec: 4,
    api_exercises_status: status, upload_status: upload.status,
    upload_success: data.success, upload_summary: data.summary || data.result?.summary || {
      reps_count: data.reps_count, valid_reps: data.valid_reps, invalid_reps: data.invalid_reps,
      total_reps: data.total_reps, form_score: data.form_score,
    },
    browser: browserReport,
  };
  if (!upload.ok || !data.success) throw new Error(`Video upload test failed: ${JSON.stringify(data)}`);
  await mkdir('docs', { recursive: true });
  await writeFile(outputPath, JSON.stringify(output, null, 2) + '\n');
  console.log(JSON.stringify(output));
} finally {
  client?.close();
  for (const process of processes.reverse()) process.kill();
  await pause(400);
  if (path.dirname(path.resolve(scratch)) === path.resolve(tmpdir()) && path.basename(scratch).startsWith('streakfit-browser-')) {
    await rm(scratch, { recursive: true, force: true, maxRetries: 2 }).catch(error => console.warn(error.message));
  }
}
