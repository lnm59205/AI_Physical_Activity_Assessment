"""Regression tests for the delivery protocol. No writes to real annotations."""
from pathlib import Path
import tempfile
import unittest

import cv2
from core_ai.engine import BiomechanicsEngine
from core_ai.pose_detector import PoseDetector
from exercises.squat import SquatEvaluator
from cache_landmarks import cache_single_video
from run_chapter4_experiments import (load_cached_video, run_cached_sequence, metrics,
                                      paired_views, fault_metrics, exception_result)
from test_stage1_pipeline import _make_squat_landmarks
from review_cfrep import baseline
from evaluate_benchmark import _generate_synthetic_sequence


class Acceptance(unittest.TestCase):
    def test_control(self):
        scores, rows = baseline()
        self.assertEqual(scores["overall"]["tp"],156)
        self.assertEqual(scores["overall"]["binary_n"],111)
        self.assertEqual(sum(r["doi_chieu"]=="DISAGREE" for r in rows),69)

    def test_separate_missing_refused_extra_and_faults(self):
        video=dict(exercise="squat",view_angle="45_oblique",label_kind="faults",
                   reps=[dict(t_end=i,gt_status="fault",gt_faults=["forward_lean"]) for i in (1,3,5)])
        pred=[dict(time_sec=1.5,verdict="FAULT",faults=["shallow_squat","forward_lean"]),
              dict(time_sec=3.4,verdict="UNASSESSABLE"),dict(time_sec=5.51,verdict="VALID")]
        group=[(video,pred)]
        result,matrix=metrics(group)
        self.assertEqual((result["tp"],result["fp"],result["fn"],result["refused"]),(2,1,1,1))
        self.assertEqual(matrix["FAULT"]["UNASSESSABLE"],1)
        self.assertEqual(fault_metrics(group,"squat","forward_lean")["missing_positive"],2)
        self.assertEqual(fault_metrics(group,"squat","forward_lean")["tp"],1)
        self.assertIsNone(fault_metrics(group,"squat","heel_rise")["f1"])
        video["label_kind"]="binary"
        self.assertIsNone(fault_metrics(group,"squat","forward_lean")["f1"])

    def test_pair_and_interval(self):
        a=dict(exercise="squat",subject_id="S03",pair_id="p1",sync_sec=.1,view_angle="90_side",
               reps=[dict(rep_id=1,t_end=2)])
        b=dict(a,view_angle="45_oblique")
        self.assertEqual(len(paired_views([(a,[]),(b,[])])),1)
        for mismatch in [dict(subject_id="S04"),dict(sync_sec=1),dict(pair_id=None)]:
            self.assertFalse(paired_views([(a,[]),(dict(b,**mismatch),[])]))
        out=exception_result(dict(video_id="x",interval=[1,3],view_angle="non_exercise"),
               dict(timestamps=[1.,2.,3.],states=["UNASSESSABLE","READY","READY"],
                    pred_reps=[dict(time_sec=t,verdict="FAULT") for t in (2,4)]))
        self.assertEqual((out["refused_frames"],out["false_guesses"],out["false_reps"]),(.5,1,1))

    def test_multi_fault_and_relock(self):
        e=BiomechanicsEngine(enable_pose_detector=False,squat_depth_mode="image_2d")
        self.assertIsNone(e.get_summary()["accuracy_percentage"])
        e.evaluate_landmarks(_make_squat_landmarks(),timestamp=1)
        for i in range(12):
            frame=_make_squat_landmarks(hip_y=490,knee_x=725)
            for j in (11,12):
                frame[j].update(x=800,y=350)
            e.evaluate_landmarks(frame,timestamp=1.2+i*.05)
        for i in range(10):
            e.evaluate_landmarks(_make_squat_landmarks(),timestamp=1.85+i*.05)
        summary=e.get_summary()
        self.assertEqual(summary["total_reps"],1)
        self.assertEqual(set(summary["rep_details"][0]["error_codes"]),{"SHALLOW_DEPTH","TORSO_LEAN"})
        self.assertIn("KNEE_VALGUS", summary["rep_details"][0]["unobserved"])
        e.relock_target()
        self.assertEqual(e.get_summary()["total_reps"],1)
        self.assertFalse(e.evaluate_landmarks(None,timestamp=3)["rep_just_completed"])

    def test_only_observable_diagonal_valgus(self):
        ev=SquatEvaluator()
        frame={i:dict(world=(x,0,0),world_vis=1,vis=1) for i,x in enumerate((0,.3,.12,.18,0,.3),23)}
        self.assertTrue(ev._diagonal_valgus(frame))
        frame[26]["vis"]=.1
        self.assertIsNone(ev._diagonal_valgus(frame))

    def test_missing_joint_at_bottom_never_passes(self):
        for name,joints in [('squat_clean_side',(25,26)),('pushup_clean_side',(13,14)),
                            ('squat_clean_side',(27,28))]:
            ex=name.split('_')[0]
            frames,*_=_generate_synthetic_sequence(name)
            engine=BiomechanicsEngine(exercise_type=ex,enable_pose_detector=False)
            for i,lm in enumerate(frames):
                if engine.active_evaluator.state in ("BOTTOM","DOWN"):
                    for j in joints:
                        lm[j]["vis"]=.01
                engine.evaluate_landmarks(lm,timestamp=1+i/30)
            self.assertEqual(engine.get_summary()["valid_reps"],0)

    def test_wrong_exercise_and_walk(self):
        frames,*_=_generate_synthetic_sequence("squat_clean_side")
        for ex in ("situp","good_morning","pike_pushup"):
            e=BiomechanicsEngine(exercise_type=ex,enable_pose_detector=False)
            for i,lm in enumerate(frames):
                e.evaluate_landmarks(lm,timestamp=1+i/30)
            self.assertEqual(e.get_summary()["total_reps"],0)
        for ex in ("squat","situp","good_morning","pike_pushup","pushup"):
            e=BiomechanicsEngine(exercise_type=ex,enable_pose_detector=False)
            for i in range(40):
                frame=_make_squat_landmarks()
                for pt in frame.values():
                    pt["x"]+=4*i
                e.evaluate_landmarks(frame,timestamp=1+i/20)
            self.assertEqual(e.get_summary()["total_reps"],0)

    def test_lock_rejects_jump_and_interruption(self):
        e=BiomechanicsEngine(enable_pose_detector=False)
        e.detector=PoseDetector(init_pose=False,require_target_relock=True)
        for status in ["rejected_jump","relock_required"]:
            e.active_evaluator.state="DOWN"
            e.detector.target_status=status
            t=e.evaluate_landmarks(None,timestamp=1.1)
            self.assertEqual(t["feedback_code"],"TARGET_LOCK_HOLD")
            self.assertNotEqual(e.active_evaluator.state,"DOWN")
            self.assertFalse(t["rep_just_completed"])
        e.relock_target()
        self.assertEqual(e.detector.target_status,"searching")

    def test_video_cache_parity(self):
        source=Path(__file__).parent/"research_data/cfrep_sources/squat_diag_m1_6_7.mp4"
        if not source.exists():
            self.skipTest("Local CFRep video unavailable")
        with tempfile.TemporaryDirectory() as d:
            clip=str(Path(d)/'squat.mp4')
            cap=cv2.VideoCapture(str(source))
            writer=cv2.VideoWriter(clip,cv2.VideoWriter_fourcc(*'mp4v'),10,(640,360))
            for i in range(120):
                ok,frame=cap.read()
                self.assertTrue(ok)
                if i%3==0:
                    writer.write(cv2.resize(frame,(640,360),interpolation=cv2.INTER_AREA))
            cap.release()
            writer.release()
            cache=str(Path(d)/'poses.npz')
            cache_single_video(clip,cache)
            data=load_cached_video(cache)
            run=run_cached_sequence(data,"squat")
            cap=cv2.VideoCapture(clip)
            engine=BiomechanicsEngine()
            try:
                for i in range(40):
                    ok,frame=cap.read()
                    self.assertTrue(ok)
                    tel=engine.process_bgr_frame(frame,timestamp=1+i/10)
                    if run["angles"][i] is not None:
                        self.assertAlmostEqual(tel["primary_angle"],run["angles"][i],places=1)
                    self.assertEqual(tel["state"],run["states"][i])
                    self.assertEqual(tel["assessment_status"],run["statuses"][i])
                self.assertEqual([p["verdict"] for p in run["pred_reps"]],
                                 [p["verdict"] for p in engine.get_summary()["rep_details"]])
                self.assertEqual(len(run["pred_reps"]),2)
            finally:
                engine.close()
                cap.release()
            for ex in ("situp","good_morning","pushup","pike_pushup"):
                self.assertFalse(run_cached_sequence(data,ex)["pred_reps"],ex)
