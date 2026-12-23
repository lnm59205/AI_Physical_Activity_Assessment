import json
import os
import subprocess
import sys

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core_ai.geometry import BIOMECHANICS_CONFIG
from exercises.squat import SquatEvaluator
from evaluate_benchmark import _evaluate_synthetic_clip, _generate_synthetic_sequence


SCENARIOS = [
    "squat_clean_side",
    "squat_borderline",
    "squat_clean_diag",
    "squat_shallow",
    "squat_lean",
    "squat_valgus",
    "squat_anticheat_chair",
    "pushup_clean_side",
    "pushup_clean_diag",
    "pushup_shallow",
    "pushup_sagging",
    "pushup_anticheat_handwave",
]


def test_config_and_cross_engine_parity():
    print("=== KIỂM THỬ ĐỒNG NHẤT 100% LÕI PYTHON ↔ JAVASCRIPT (STREAK.FIT v2.1) ===\n")

    py_results = {}
    js_payload = {}
    scenarios = [*SCENARIOS, "pushup_ankles_occluded", "pushup_knees_bent"]
    for sc in scenarios:
        source = "pushup_clean_side" if sc in ("pushup_ankles_occluded", "pushup_knees_bent") else sc
        frames, expected_reps, _, ex, _ = _generate_synthetic_sequence(source, jitter_px=2.0, seed=42)
        if sc != source:
            for frame in frames:
                for joint in (25, 26):
                    frame[joint] = dict(x=880, y=700, vis=.95)
        if sc == "pushup_knees_bent":
            expected_reps = [{"result": "FAIL", "error_code": "KNEE_FLEXION"} for _ in expected_reps]
        if sc == "pushup_ankles_occluded":
            frames = [{k: v for k, v in frame.items() if k not in (27, 28)} for frame in frames]
            expected_reps = [{"result": "UNASSESSED", "error_code": "OCCLUSION"} for _ in expected_reps]
        res = _evaluate_synthetic_clip(frames, ex, filter_mode="one_euro")
        exp_v = sum(1 for r in expected_reps if r["result"] == "PASS")
        exp_i = sum(1 for r in expected_reps if r["result"] == "FAIL")
        exp_u = sum(1 for r in expected_reps if r["result"] == "UNASSESSED")
        exp_codes = [r["error_code"] for r in expected_reps]
        py_codes = [d.get("error_code", "NONE") for d in res["rep_details"]]

        assert res["valid_reps"] == exp_v and res["invalid_reps"] == exp_i, (
            f"[PY FAIL] {sc}: expected {exp_v}/{exp_i}, got {res['valid_reps']}/{res['invalid_reps']}"
        )
        unknown = sum(d["result"] == "UNASSESSED" for d in res["rep_details"])
        assert unknown == exp_u
        assert [d["rep_num"] for d in res["rep_details"]] == list(range(1, res["total_reps"] + 1))
        assert all("quality" not in d for d in res["rep_details"] if d["result"] != "PASS")
        assert py_codes == exp_codes, f"[PY ERR_CODE FAIL] {sc}: expected {exp_codes}, got {py_codes}"

        py_results[sc] = {
            "depth_checks": [d.get("technique", {}).get("depth_check") for d in res["rep_details"]],
            "valid_reps": res["valid_reps"],
            "invalid_reps": res["invalid_reps"],
            "form_score": res["form_score"],
            "unassessed_reps": unknown,
            "error_codes": py_codes,
        }
        js_payload[sc] = {
            "exercise": ex,
            "frames": [
                {str(k): {"x": v["x"] / 1280.0, "y": v["y"] / 720.0, "vis": v.get("vis", 0.95)} for k, v in fr.items()}
                for fr in frames
            ],
        }

    # Frontal projection keeps the knees lined up with the ankles in 2D.
    # The forward movement of the knees is available only in world Z.
    for name, bottom, expected in [("deep", .08, "PASS"), ("high", -.12, "FAIL"),
                                    ("hidden", .08, "PASS"), ("hidden_high", -.12, "FAIL"),
                                    ("weak", .08, "UNASSESSED"), ("near", -.006, "FAIL"),
                                    ("level", 0., "PASS"), ("slightly_below", .006, "PASS"),
                                    ("hidden_right", .08, "PASS"), ("diagonal_hidden", .08, "PASS"), ("conflict", .08, "UNASSESSED"),
                                    ("ankle", .08, "PASS"), ("ankle_high", -.12, "FAIL"),
                                    ("brief_loss", .08, "PASS"), ("brief_high", -.12, "UNASSESSED"),
                                    ("alternating", .08, "PASS"), ("diagonal", .08, "PASS"),
                                    ("diagonal_valgus", .08, "FAIL"), ("mid_loss", .08, "PASS")]:
        ev = SquatEvaluator(depth_mode="auto")
        samples = []
        for index, step in enumerate([0]*8 + list(range(21)) + [20]*5 + list(range(20, -1, -1)) + [0]*8):
            t = step / 20
            frame = {}
            for side, x in enumerate((.42, .58)):
                hip = -.4 + (.4 + bottom) * t
                if name == "conflict" and side:
                    hip = -.4 + .31*t
                for joint, y, wy, wz in [(11, .15+.22*t, hip-.5, 0), (23, .42+.22*t, hip, 0),
                                          (25, .65, 0, -.4*t), (27, .9, .4, -.4*t)]:
                    frame[joint+side] = dict(norm_x=x, norm_y=y, x=x, y=y, vis=.98,
                                             world=[x,wy,wz], world_vis=.5 if ("hidden" in name and side==(0 if name=="hidden_right" else 1))
                                             else (.5 if side else .78) if name=="weak" else .98)
            if name.startswith("diagonal"):
                for joint, point in frame.items():
                    x,y,z = point["world"]
                    # 45 degree yaw. Both knees appear close on screen even when legs stay aligned.
                    if joint in (25,26):
                        point["x"] = point["norm_x"] = .5+(x-.5)*(1-.7*t)
                        if name == "diagonal_valgus":
                            x = .5+(x-.5)*(1-.55*t)
                    point["world"] = [(x-z)*.7071,y,(x+z)*.7071]
            if name.startswith("ankle"):
                frame[28]["world_vis"] = .3
            if (name=="mid_loss" and 20<=index<=28) or (name.startswith("brief") and 28 <= index <= 30) or (name=="alternating" and step>=16 and index%2):
                for point in frame.values():
                    point.pop("world")
                    point.pop("world_vis")
            ev.evaluate(frame, (720,1280,3), 1+index/30)
            if name=="mid_loss" and 20<=index<=28:
                assert ev.depth_source=="world_3d" and ev.state!="READY", (index, ev.state)
            samples.append(frame)
        assert [r["result"] for r in ev.rep_details] == [expected], (name, ev.rep_details)
        if name.startswith("diagonal"):
            assert ev.rep_details[0]["technique"]["depth_method"]=="diagonal_3d"
            assert ev.rep_details[0]["error_code"] == ("KNEE_VALGUS" if name.endswith("valgus") else "NONE")
        result = ev.rep_details[0]
        if name in ("level","slightly_below","near"):
            assert result["technique"]["depth_check"] == ("above" if name=="near" else "below")
            assert result["error_code"] == ("SHALLOW_DEPTH" if name=="near" else "NONE")
        if "hidden" in name:
            assert result["technique"]["single_leg_samples"]["right" if name=="hidden_right" else "left"] >= 3
        reason = {"weak":"joints","conflict":"disagree","brief_high":"world"}.get(name)
        if reason:
            assert result["depth_issue"] == reason, (name, result)
        js_payload["front_"+name] = dict(exercise="squat", frames=samples, expected=expected, issue=reason)
    # Sweep the capture phase so the deepest moment isn't always a sampled frame.
    for scenario in ("squat_clean_side", "squat_shallow", "squat_borderline"):
        source, *_ = _generate_synthetic_sequence(scenario)
        for fps in (9, 14, 21, 30):
            for sec in (.8, 1, 1.4):
                passed = 0
                for phase in range(5):
                    samples = [source[0]] * fps + [
                        source[9 + round((i + phase/5) * 30 / (fps*sec))] for i in range(round(fps*sec))
                    ] + [source[0]] * fps
                    res = _evaluate_synthetic_clip(samples, "squat", fps=fps)
                    verdicts = [r["result"] for r in res["rep_details"]]
                    passed += verdicts == ["PASS"]
                    assert len(verdicts) <= 1
                    if scenario != "squat_clean_side":
                        assert "PASS" not in verdicts
                    js_payload[f"{scenario}_{fps}_{sec}_{phase}"] = dict(
                        exercise="squat", fps=fps, verdicts=verdicts,
                        frames=[{k: dict(x=v["x"]/1280, y=v["y"]/720, vis=v["vis"]) for k,v in f.items()} for f in samples])
                if scenario == "squat_clean_side":
                    assert passed >= (4 if fps == 9 and sec == .8 else 5), (fps,sec,passed)
    js_script = r"""
const fs = require('fs');
const vm = require('vm');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));
const sandbox = { window: {}, console, Math, Number, Object, Array, Set, Date, performance: { now: () => 0 } };
sandbox.global = sandbox;
vm.runInNewContext(fs.readFileSync('public/core/pose_engine.js', 'utf8'), sandbox);
const SF = sandbox.StreakFitCore || sandbox.window.StreakFitCore;
const out = { config: SF.BIOMECHANICS_CONFIG, scenarios: {} };
for (const [sc, info] of Object.entries(data)) {
  const bank = new SF.LandmarkFilterBank();
  const ev = info.exercise === 'squat' ? new SF.SquatBiomechanicsEvaluator({depthMode:'auto'}) : new SF.PushupBiomechanicsEvaluator();
  let limitedDepth = false, lastPacket;
  info.frames.forEach((raw, idx) => {
    const ts = 1.0 + idx / (info.fps || 30);
    const lm = bank.filterLandmarks(raw, ts, 1280 / 720);
    const packet = lastPacket = ev.evaluate(lm, ts, false);
    if (sc==='front_mid_loss' && idx>=20 && idx<=28 && (ev.depthSource!=='world_3d' || ev.state==='READY'))
      throw Error('Source changed in mid-rep');

    if (packet.depth_view_limited && packet.is_valid_depth) throw new Error('Unverifiable squat depth was marked valid');
    limitedDepth ||= Boolean(packet.depth_view_limited);
  });
  if (info.verdicts && JSON.stringify(info.verdicts) !== JSON.stringify(ev.repDetails.map(d=>d.result)))
    throw Error(sc + JSON.stringify([info.verdicts,ev.repDetails]));
  if (info.expected && (ev.repDetails.length !== 1 || ev.repDetails[0].result !== info.expected))
    throw Error(sc + JSON.stringify(ev.repDetails));
  if (info.issue && ev.repDetails[0].depth_issue!==info.issue) throw Error(sc+JSON.stringify(ev.repDetails));
  if (sc.includes('hidden') && sc.startsWith('front_') &&
      ev.repDetails[0].technique.single_leg_samples[sc.endsWith('_right')?'right':'left']<3) throw Error(sc);
  if (sc.startsWith('front_diagonal') && (ev.repDetails[0].technique.depth_method!=='diagonal_3d' ||
      ev.repDetails[0].error_code!==(sc.endsWith('valgus')?'KNEE_VALGUS':'NONE'))) throw Error(sc);
  out.scenarios[sc] = {
    valid_reps: ev.repsCount,
    invalid_reps: ev.invalidRepsCount,
    form_score: lastPacket.form_score,
    limited_depth: limitedDepth,
    unassessed_reps: ev.unassessedReps,
    depth_checks: ev.repDetails.map(d => d.technique?.depth_check ?? null),
    error_codes: ev.repDetails.map(d => d.error_code)
  };
}
const frame = { ...data.pushup_clean_side.frames[0] };
const pushup = new SF.PushupBiomechanicsEvaluator();
const bank = new SF.LandmarkFilterBank();
const observe = (pose, time) => pushup.evaluate(bank.filterLandmarks(pose, time, 1280 / 720), time, false);
const clear = observe(frame, 1);
delete frame['27'];
delete frame['28'];
const hidden = observe(frame, 1.04);
const lost = pushup.evaluate(null, 1.08, false);
out.pushup_view = [clear.form_view_limited, hidden.form_view_limited, lost.form_view_limited];
const live = new SF.StreakFitEngine();
const torso = (x) => ({
  11: { x, y: 0.25, vis: 0.95 },
  12: { x: x + 0.03, y: 0.25, vis: 0.95 },
  23: { x, y: 0.45, vis: 0.95 },
  24: { x: x + 0.03, y: 0.45, vis: 0.95 },
});
const attempt = (pose, time) => live._trackTorso(pose, time, 16 / 9);
const auto = new SF.StreakFitEngine();
const autoEv = auto.getActiveEvaluator();
autoEv.repsCount = 3;
let painted;
auto.renderer.render = (_, __, points) => { painted = points; };
function cameraFrame(time, points) {
  auto._submittedVideoTime = time;
  const poseLandmarks = Array.from({length:33}, (_, i) => ({...points[i], visibility:points[i]?.vis ?? 0}));
  auto._onGpuPoseResults({poseLandmarks});
}
cameraFrame(1, torso(0.25));
if (!painted?.[23]) throw Error('Missing feet cleared the torso');
autoEv.state = 'DOWN';
cameraFrame(1.1, {11:torso(0.25)[11],12:torso(0.25)[12]});
if (!painted?.[11] || auto.targetLockStatus !== 'partial') throw Error('Partial skeleton lost');
for (const [a,b] of [[1,2],[15,17],[25,27],[29,31]]) {
  cameraFrame(1.2 + a/100, {[a]:torso(0.25)[11], [b]:torso(0.25)[12]});
  if (!painted?.[a] || !auto.lastTelemetry.person_visible) throw Error('Partial body missing: '+a);
}
cameraFrame(1.8, torso(1.2));
if (auto.lastTelemetry.person_visible) throw Error('Off-camera joints should not count');
cameraFrame(2.5, {});
if (auto.lastTelemetry.person_visible) throw Error('Empty frame counted as visible');
cameraFrame(2.6, torso(0.6));
if (painted || auto.lastTelemetry.person_visible) throw Error('Background takeover');
cameraFrame(2.7, torso(0.25));
if (!painted?.[23] || auto.targetLockStatus !== 'locked' || autoEv.state !== 'READY' ||
    autoEv.repsCount !== 3 || autoEv.invalidRepsCount) throw Error('Automatic recovery failed');
out.targetLock = [
  attempt(torso(0.20), 1),
  attempt({}, 1.03),
  attempt(torso(0.70), 1.06),
  attempt(torso(0.20), 1.09),
  attempt(torso(0.70), 2.15)
];
out.targetLock.push(attempt(torso(0.20), 2.2));
process.stdout.write(JSON.stringify(out));
"""
    proc = subprocess.run(["node", "-e", js_script], input=json.dumps(js_payload), text=True, capture_output=True)
    assert proc.returncode == 0, f"Node runner failed: {proc.stderr}"
    js_out = json.loads(proc.stdout)
    assert js_out["scenarios"]["squat_valgus"]["limited_depth"]
    assert js_out["pushup_view"] == [False, True, False]
    assert js_out["targetLock"] == [True, False, False, True, False, True]

    # 1. Config equality check
    assert js_out["config"] == BIOMECHANICS_CONFIG, (
        "BIOMECHANICS_CONFIG drift detected between core_ai/biomechanics_config.json and public/core/pose_engine.js!"
    )
    print("1. [OK] BIOMECHANICS_CONFIG giữa Python và JavaScript khớp 100%!")

    # 2. Scenario-by-scenario exact output parity
    print("2. Đối chiếu từng kịch bản mô phỏng (cùng chuỗi landmark nhiễu chuẩn hóa [0,1]):")
    for sc in scenarios:
        py = py_results[sc]
        js = js_out["scenarios"][sc]
        assert py["depth_checks"] == js["depth_checks"], sc
        assert py["valid_reps"] == js["valid_reps"], f"{sc} valid mismatch: PY={py['valid_reps']} vs JS={js['valid_reps']}"
        assert py["invalid_reps"] == js["invalid_reps"], f"{sc} invalid mismatch: PY={py['invalid_reps']} vs JS={js['invalid_reps']}"
        assert py["unassessed_reps"] == js["unassessed_reps"], sc
        assert py["error_codes"] == js["error_codes"], f"{sc} error_codes mismatch: PY={py['error_codes']} vs JS={js['error_codes']}"
        if py["valid_reps"] + py["invalid_reps"]:
            assert abs(py["form_score"] - js["form_score"]) <= 0.2, (sc, py, js)
        else:
            assert py["form_score"] is js["form_score"] is None, (sc, py, js)
        print(
            f"   [OK] {sc:26s} | PY={py['valid_reps']}/{py['invalid_reps']} ({py['form_score']}) "
            f"== JS={js['valid_reps']}/{js['invalid_reps']} ({js['form_score']}) | errors={py['error_codes']}"
        )

    print(f"\n=== ĐỒNG NHẤT LÕI PYTHON ↔ JAVASCRIPT ĐẠT {len(scenarios)}/{len(scenarios)} ===")


if __name__ == "__main__":
    test_config_and_cross_engine_parity()
