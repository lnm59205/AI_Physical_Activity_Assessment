import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('./public/app.js', import.meta.url), 'utf8');
const events = {}, heard = [], buttons = {};
const dialog = {open:false, showModal(){this.open=true}, close(){this.open=false}};
let now = 0;
const engine = {
  isStreaming:true, isCalibrating:false,
  on(name, fn){events[name]=fn}, stop(){this.isStreaming=false}
};
const ctx = vm.createContext({
  performance:{now:()=>now}, Date:{now:()=>now},
  document:{getElementById:id=>id==='studio-absence'?dialog:(buttons[id]??={})},
  isDemo:true, voiceEnabled:true, voiceLanguage:'vi-VN',
  lastSpeechTime:0, lastLiveCue:'', window:{speechSynthesis:{cancel(){}}}, speakVoice:t=>heard.push(t)
});
for (const name of ['installAbsencePrompt','triggerAudioCoach']) {
  const start = source.indexOf('function '+name+'(');
  assert.ok(start>=0);
  vm.runInContext(source.slice(start,source.indexOf('\n}',start)+2),ctx);
}
ctx.installAbsencePrompt(engine);
function missing(seconds) {
  for (let i=0;i<=seconds;i++,now+=1000) events.telemetry({person_visible:false});
}
missing(14);
assert.equal(dialog.open,false);
events.telemetry({person_visible:true,has_person:false});
missing(14);
assert.equal(dialog.open,false);
events.telemetry({person_visible:false});
assert.equal(dialog.open,true);
buttons['absence-continue'].onclick();
assert.equal(dialog.open,false);
assert.equal(engine.isStreaming,true);
missing(15);
assert.equal(dialog.open,true);
events.telemetry({person_visible:true});
assert.equal(dialog.open,false);
missing(15);
buttons['absence-end'].onclick();
assert.equal(engine.isStreaming,false);
assert.equal(dialog.open,false);

ctx.triggerAudioCoach({exercise:'squat',state:'UP',live_error:'KNEE_VALGUS'});
ctx.triggerAudioCoach({exercise:'squat',rep_just_completed:true,last_rep_detail:{result:'FAIL',error_code:'KNEE_VALGUS'}});
for (const error_code of ['HEEL_RISE','DEPTH_UNCERTAIN','DEPTH_UNCERTAIN','SHALLOW_DEPTH']) {
  ctx.triggerAudioCoach({exercise:'squat',rep_just_completed:true,
    last_rep_detail:{error_code,result:error_code==='DEPTH_UNCERTAIN'?'UNASSESSED':'FAIL'}});
}
for (const depth_issue of ['brief','boundary','front','gap','source','legs']) {
  ctx.triggerAudioCoach({exercise:'squat',rep_just_completed:true,
    last_rep_detail:{error_code:'DEPTH_UNCERTAIN',result:'UNASSESSED',depth_issue}});
}
assert.deepEqual(heard,['Hướng gối theo mũi chân.','Giữ gót chạm sàn.','Chưa rõ độ sâu.','Chưa rõ độ sâu.','Hông còn cao.',
  'Chưa bắt rõ điểm thấp nhất.','Hông gần ngang gối.','Thử quay ngang.','Mất dấu khi đo.','Mất tín hiệu 3D.','Giữ chân trong khung.']);
console.log('PASS absence timer, partial pose, resume, return, end, coach cues');

const sandbox = {window:{}, performance:{now:()=>0}};
vm.runInNewContext(readFileSync(new URL('./public/core/pose_engine.js', import.meta.url),'utf8'),sandbox);
const SF = sandbox.window.StreakFitCore;
const bank = new SF.LandmarkFilterBank();
const heel = (x,t,vis=.95) => bank.filterLandmarks({29:{x,y:.8,vis}},t,16/9)[29];
assert.equal(heel(.2,1).x,.2);
const jitter = heel(.201,1.04);
assert.equal(jitter.drawX,.2);
assert.notEqual(jitter.mx,.2*16/9);
assert.equal(heel(.5,1.08,.45),undefined);
assert.equal(heel(.6,1.12).x,.6);
bank.filterLandmarks({},1.16,16/9);
assert.equal(heel(.3,1.20).x,.3);
const track = new SF.SquatBiomechanicsEvaluator().technique;
const body = {side:0,offset:.08,hipAngle:90,vis:.95};
const flat = {toeX:200,tilt:0,length:100,heel:600,toe:600,ankle:580};
for (let i=0;i<3;i++) track.calibrate(170,{body,feet:[flat,flat]});
const feet = [{...flat, tilt:24, toe:641}, {...flat, tilt:24, heel:559, ankle:555}];
for (let i=0;i<4;i++) track.observe(1+i*.05,90,{body,feet});
const checks = track.detail(1,1.15,160,{body}).heel_checks;
assert.equal(checks.left,'no_sustained_rise');
assert.equal(checks.right,'heel_rise');
console.log('PASS foot jitter, occlusion recovery, toe-only motion, independent heels');

const returning = new SF.SquatBiomechanicsEvaluator();
returning.lastValidPoseTime = 1;
returning.hasStandingBaseline = true;
returning.technique.references[0] = flat;
const bent = {23:{x:.3,y:.5,vis:.95},25:{x:.5,y:.5,vis:.95},27:{x:.5,y:.9,vis:.95},11:{x:.3,y:.2,vis:.95}};
returning.evaluate(bank.filterLandmarks(bent,2.3,1),2.3);
assert.equal(returning.hasStandingBaseline,false);
assert.equal(returning.technique.references[0],null);

// Magnitude exceeds the former display deadband, but should not move a planted heel.
const resting = new SF.LandmarkFilterBank();
const stepAt = (x,t) => resting.filterLandmarks({29:{x,y:.84,vis:.99}},t,1)[29];
stepAt(.3,1);
for (let i=1; i<=30; i++) assert.equal(stepAt(.3+.009*Math.sin(i/4),1+i/30).drawX,.3);
assert.ok(stepAt(.50,2.05).drawX>.4);
const moved = {...flat,toeX:300};
track.calibrate(170,{body,feet:[moved,flat]});
assert.equal(track.references[0],null);
assert.equal(track.references[1].toeX,200);
for(let i=0;i<2;i++) track.calibrate(170,{body,feet:[moved,flat]});
assert.equal(track.references[0].toeX,300);
const view = new SF.SquatBiomechanicsEvaluator({depthMode:'auto'});
view._updateView('diagonal');
view._updateView('front');
view._updateView('front');
assert.equal(view.detectedView,'diagonal');
view._updateView('front');
assert.equal(view.detectedView,'front');
console.log('PASS stable overlay, step release, foot recalibration, view stability');

for (const [issue,expected] of [['joints','below'],['projection','unassessed'],['disagree','unassessed']]) {
  const probe = new SF.SquatBiomechanicsEvaluator().technique;
  for (const [time,knee,point] of [[1,90,body],[1.05,77,null],[1.1,85,body]])
    probe.observe(time,knee,{body:point,feet:[null,null],issue});
  const info = probe.detail(1,1.2,160,{body});
  assert.equal(info.depth_check,expected);
  assert.equal(info.depth_bridged,issue==='joints');
  assert.equal(info.depth_gap_reason,issue);
}
console.log('PASS bottom dropout and conflicting measurements');
