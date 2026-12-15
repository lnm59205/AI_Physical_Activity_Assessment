import { spawn, execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const input = process.argv[2];
const chrome = process.argv[3] || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const outputPath = process.env.STREAKFIT_BROWSER_OUTPUT || 'docs/browser_replay.json';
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
  const slowdown = Number(process.env.STREAKFIT_SLOWDOWN || '1');
  if (![1,2].includes(slowdown)) throw Error('Invalid slowdown');
  const resolution = process.env.STREAKFIT_SIZE || '640:360';
  if (!['640:360','1280:720','640:480'].includes(resolution)) throw Error('Invalid resolution');
  execFileSync(ffmpeg, [
    '-loglevel', 'error', '-y', '-i', path.resolve(input), '-an', '-t', '8',
    '-vf', `setpts=${slowdown}*PTS,scale=${resolution}:force_original_aspect_ratio=decrease,pad=${resolution}:(ow-iw)/2:(oh-ih)/2,fps=30`, '-pix_fmt', 'yuv420p', fake,
  ], { windowsHide: true });
  execFileSync(ffmpeg, [
    '-loglevel', 'error', '-y', '-i', fake, '-t', '4', '-r','10','-c:v', 'libx264', '-preset', 'ultrafast', uploadClip,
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
  await client.send('Page.enable');
  await client.send('Network.enable');
  await client.send('Network.setBlockedURLs',{urls:['https://*']});
  await client.send('Page.addScriptToEvaluateOnNewDocument',{source:`
    window.errors=[];
    addEventListener('error', e => errors.push(e.message));
    addEventListener('unhandledrejection', e => errors.push(String(e.reason)));
    console.error = (...args) => errors.push(args.join(' '));
  `});
  await client.send('Page.navigate', { url: base+'/demo' });
  async function evaluate(expression) {
    const r = await client.send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
    if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  }
  await retry(()=>evaluate('location.pathname==="/demo" && document.readyState==="complete"'), 'Demo unavailable');
  if (process.env.STREAKFIT_SCREEN_DIR) {
    for (const [width,height] of [[390,844],[1440,940]]) {
      await client.send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
      await pause(400);
      const shot = await client.send('Page.captureScreenshot',{format:'png'});
      await writeFile(path.join(process.env.STREAKFIT_SCREEN_DIR,'demo-'+width+'.png'),Buffer.from(shot.data,'base64'));
    }
    if (process.env.STREAKFIT_LAYOUT_ONLY) {
      await client.send('Page.navigate',{url:base+'/annotate'});
      await retry(()=>evaluate('location.pathname==="/annotate" && document.readyState==="complete" && document.getElementById("progress-badge").textContent.includes("105")'), 'Annotation page');
      if ((await evaluate('errors')).length) throw Error('Annotation page errors');
      console.log('Demo and annotation pages loaded');
    }
  }
  if (!process.env.STREAKFIT_LAYOUT_ONLY) {
  const browserReport = await evaluate(`(async()=>{
    const engine=window.streakFitEngine, by=id=>document.getElementById(id);
    const check=(ok,msg)=>{if(!ok) throw Error(msg+' '+errors.join(' | '))};
    const sleep=ms=>new Promise(r=>setTimeout(r,ms));
    const until=async(fn,msg)=>{for(let i=0;i<150;i++){if(fn())return;await sleep(100)}check(false,msg)};
    check(engine,'init');
    let cards=0;
    for(const ex of VALID_EXERCISES){
      by('btn-studio-'+ex).click();
      for(const result of ['PASS','FAIL','UNASSESSED']){
        const detail={result,rep_num:++cards,min_primary_angle:85,secondary_extreme:0.12,min_elbow_angle:87,min_knee_angle:92,
          error_code:result==='PASS'?'NONE':'OCCLUSION'};
        engine._emit('rep',{exercise:ex,last_rep_detail:detail,rep_just_completed:true});
        const card=by('studio-rep-list').firstElementChild;
        card.querySelector('button').click();
        check(card.dataset.exercise===ex && card.textContent.includes(({PASS:'ĐẠT',FAIL:'LỖI',UNASSESSED:'CHƯA CHẤM'})[result]),ex);
        check(!/undefined|NaN/.test(card.textContent),'missing value');
        check(card.textContent.includes(({squat:'Góc gối',pushup:'Góc khuỷu min',situp:'Nâng chân tối đa',pike_pushup:'Góc hông lớn nhất',good_morning:'Góc gối nhỏ nhất'})[ex]),'wrong metrics');
        check(!card.lastChild.classList.contains('hidden'),'expand');
        let sought;
        const testCard=createExpandableRepCard({...detail,time_stamp:1.57},ex,{showTime:true,onSeek:t=>sought=t});
        testCard.firstChild.click();
        check(sought===1.57,'seek by timestamp');
      }
      check(by('studio-rep-list').children.length===3,'duplicates');
    }
    resetStudioMetricsUI();
    check(!by('studio-rep-list').querySelector('button'),'reset');
    switchStudioExercise('squat');
    [engine.options.captureWidth,engine.options.captureHeight]='${resolution}'.split(':').map(Number);
    by('btn-camera-toggle').click();
    await until(()=>engine.lastTelemetry?.landmarks?.[23],'webcam '+by('studio-feedback-text').textContent);
    await sleep(7500);
    if (engine.lastTelemetry?.target_lock_status==='relock_required') {
      engine.relockTarget();
      await until(()=>engine.lastTelemetry?.target_lock_status==='locked','relock');
      await sleep(4500);
    }
    const stats=engine.stats;
    check(stats.samples.some(s=>s.lock==='locked'),'no lock');
    const live={cards:by('studio-rep-list').querySelectorAll('button').length, fps:engine.lastTelemetry.fps,
      width:stats.samples[0].width,height:stats.samples[0].height,drawn:stats.drawn,skipped:stats.skipped};
    for(const key of ['ms','inference_ms','math_ms']){
      const a=stats.samples.map(s=>s[key]).sort((x,y)=>x-y);
      live[key]={median:a[Math.floor(a.length/2)],p95:a[Math.ceil(a.length*.95)-1]};
    }
    live.locks=Object.fromEntries([...new Set(stats.samples.map(s=>s.lock))].map(k=>[k,stats.samples.filter(s=>s.lock===k).length]));
    check(live.cards>0,'No Squat event '+JSON.stringify(live));
    check(stats.samples.every(s=>Math.abs(s.width/s.height-by('studio-webcam').videoWidth/by('studio-webcam').videoHeight)<.01),'aspect');
    check(getComputedStyle(by('studio-canvas')).transform===getComputedStyle(by('studio-webcam')).transform,'mirror');
    check(by('studio-canvas').width===by('studio-webcam').videoWidth,'canvas');
    const old=engine.lastTelemetry;
    engine.resetSession();
    engine.ws.onmessage({data:JSON.stringify(old)});
    check(!by('studio-rep-list').querySelector('button') && !engine.lastTelemetry,'late result');
    for(const id of VALID_EXERCISES.slice(1)){
      switchStudioExercise(id);
      await until(()=>engine.lastTelemetry?.exercise===id,'switch '+id);
      check(!by('studio-rep-list').querySelector('button'),'stale rep');
    }
    await toggleStudioWebcam();
    check(!engine.isStreaming,'off');
    await toggleStudioWebcam();
    await until(()=>engine.lastTelemetry,'restart');
    engine.ws.close();
    await until(()=>!engine.isStreaming,'disconnect');
    await toggleStudioWebcam();
    await until(()=>engine.lastTelemetry,'reconnect');
    switchView('benchmarks');
    check(!engine.isStreaming && !by('studio-webcam').srcObject,'stop');
    check(!errors.length,'client errors');
    return {live,cards,errors};
  })()`);
  const uploads={};
  const verifyUploads = process.env.STREAKFIT_LIVE_ONLY !== '1';
  if (verifyUploads) for(const ex of ['squat','pushup','situp','pike_pushup','good_morning']){
    const body=new FormData();
    body.append('file',new Blob([await readFile(uploadClip)],{type:'video/mp4'}),'sample.mp4');
    body.append('exercise',ex);
    const res=await fetch(base+'/api/upload-video',{method:'POST',body,signal:AbortSignal.timeout(120000)});
    const data=await res.json();
    if(!res.ok || data.exercise_type!==ex)throw Error(JSON.stringify(data));
    const media=Buffer.from(await (await fetch(base+data.video_url)).arrayBuffer());
    if(!media.includes('avc1')) throw Error('H264 '+ex);
    const seek=await evaluate(`(async()=>{
      const data=${JSON.stringify(data)};
      displayBenchmarkResults(data);
      const video=document.getElementById('bench-result-video');
      await new Promise((ok,fail)=>{video.onloadedmetadata=ok;video.onerror=()=>fail(Error('decode'))});
      const card=document.querySelector('#bench-timeline-list [data-exercise]');
      if(card){
        card.firstElementChild.click();
        if(Math.abs(video.currentTime-data.summary.rep_details[0].time_stamp)>.1)throw Error('seek');
        video.pause();
      }
      if(errors.length)throw Error(errors.join(' | '));
      return Boolean(card);
    })()`);
    uploads[ex]={codec:'avc1',seek,summary:data.summary};
  }
  const output={input:path.basename(input),source:'Chrome fake camera /demo',resolution,slowdown,browser:browserReport,uploads};
  await writeFile(outputPath,JSON.stringify(output,null,2)+'\n');
  console.log(JSON.stringify(output.browser));
  }
} finally {
  client?.close();
  for (const process of processes.reverse()) process.kill();
  await pause(1200);
  if (path.dirname(path.resolve(scratch)) === path.resolve(tmpdir()) && path.basename(scratch).startsWith('streakfit-browser-')) {
    await rm(scratch, { recursive: true, force: true, maxRetries: 6 }).catch(error => console.warn(error.message));
  }
}
