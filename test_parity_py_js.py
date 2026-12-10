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
from evaluate_benchmark import _evaluate_synthetic_clip, _generate_synthetic_sequence


SCENARIOS = [
    "squat_clean_side",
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
    scenarios = [*SCENARIOS, "pushup_ankles_occluded"]
    for sc in scenarios:
        source = "pushup_clean_side" if sc == "pushup_ankles_occluded" else sc
        frames, expected_reps, _, ex, _ = _generate_synthetic_sequence(source, jitter_px=2.0, seed=42)
        if sc != source:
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
        assert all("quality" not in d for d in res["rep_details"] if d["result"] == "UNASSESSED")
        assert py_codes == exp_codes, f"[PY ERR_CODE FAIL] {sc}: expected {exp_codes}, got {py_codes}"

        py_results[sc] = {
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
  const ev = info.exercise === 'squat' ? new SF.SquatBiomechanicsEvaluator() : new SF.PushupBiomechanicsEvaluator();
  let limitedDepth = false;
  info.frames.forEach((raw, idx) => {
    const ts = 1.0 + idx / 30.0;
    const lm = bank.filterLandmarks(raw, ts, 1280 / 720);
    const packet = ev.evaluate(lm, ts, false);
    if (packet.depth_view_limited && packet.is_valid_depth) throw new Error('Unverifiable squat depth was marked valid');
    limitedDepth ||= Boolean(packet.depth_view_limited);
  });
  out.scenarios[sc] = {
    valid_reps: ev.repsCount,
    invalid_reps: ev.invalidRepsCount,
    form_score: ev.formScore,
    limited_depth: limitedDepth,
    unassessed_reps: ev.unassessedReps,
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
const attempt = (pose, time) => live._checkTargetLock(pose, time, 16 / 9);
out.targetLock = [
  attempt(torso(0.20), 1),
  attempt({}, 1.03),
  attempt(torso(0.70), 1.06),
  attempt(torso(0.20), 1.09),
  attempt(torso(0.70), 2.15)
];
if (live.targetLockStatus !== 'relock_required') throw new Error(live.targetLockStatus);
const liveEv = live.getActiveEvaluator();
liveEv.repsCount = 4;
liveEv.state = 'DOWN';
live.relockTarget();
if (liveEv.repsCount !== 4 || liveEv.state !== 'READY') throw new Error('Re-lock must preserve completed reps');
out.targetLock.push(attempt(torso(0.70), 2.2));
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
        assert py["valid_reps"] == js["valid_reps"], f"{sc} valid mismatch: PY={py['valid_reps']} vs JS={js['valid_reps']}"
        assert py["invalid_reps"] == js["invalid_reps"], f"{sc} invalid mismatch: PY={py['invalid_reps']} vs JS={js['invalid_reps']}"
        assert py["unassessed_reps"] == js["unassessed_reps"], sc
        assert py["error_codes"] == js["error_codes"], f"{sc} error_codes mismatch: PY={py['error_codes']} vs JS={js['error_codes']}"
        assert abs(py["form_score"] - js["form_score"]) <= 0.2, (
            f"{sc} form_score drift: PY={py['form_score']} vs JS={js['form_score']}"
        )
        print(
            f"   [OK] {sc:26s} | PY={py['valid_reps']}/{py['invalid_reps']} ({py['form_score']:5.1f}%) "
            f"== JS={js['valid_reps']}/{js['invalid_reps']} ({js['form_score']:5.1f}%) | errors={py['error_codes']}"
        )

    print(f"\n=== ĐỒNG NHẤT LÕI PYTHON ↔ JAVASCRIPT ĐẠT {len(scenarios)}/{len(scenarios)} ===")


if __name__ == "__main__":
    test_config_and_cross_engine_parity()
