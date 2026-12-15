import json
import cv2
import numpy as np
import os
import shutil
import tempfile
import unittest
from fastapi.testclient import TestClient

import server.annotation_api as ann_api
from server.app import app


class TestAnnotationTool(unittest.TestCase):
    def test_annotate_page_and_video_listing(self):
        client = TestClient(app)
        r_html = client.get("/annotate")
        self.assertEqual(r_html.status_code, 200)
        self.assertIn("Ground-Truth Assisted Annotation", r_html.text)

        r_list = client.get("/api/annotate/videos")
        self.assertEqual(r_list.status_code, 200)
        data = r_list.json()
        self.assertEqual(data["count"], 105)

        r_one = client.get("/api/annotate/video/squat_diag_m1_6_7")
        self.assertEqual(r_one.status_code, 200)
        url = r_one.json()["video_url"]
        self.assertEqual(bool(url), os.path.isfile(os.path.join(ann_api.BENCHMARK_DIR, r_one.json()["video"]["file"])))
        if url:
            self.assertTrue(url.startswith("/research_data/"))

    def test_save_annotation_validates_and_marks_human_verified(self):
        orig_manifest = ann_api.MANIFEST_PATH
        with tempfile.TemporaryDirectory() as tmp:
            tmp_manifest = os.path.join(tmp, "ground_truth_manifest.json")
            shutil.copy2(orig_manifest, tmp_manifest)
            ann_api.MANIFEST_PATH = tmp_manifest
            try:
                client = TestClient(app)
                url = "/api/annotate/save/S01_squat_90_side"
                with open(tmp_manifest, encoding="utf8") as f:
                    data = json.load(f)
                clip = os.path.join(tmp, "demo.mp4")
                data["videos"][0]["file"] = clip
                with open(tmp_manifest,"w",encoding="utf8") as f:
                    json.dump(data, f)
                sample = dict(rep_id=1,t_start=.2,t_peak=1,t_end=2,gt_status="valid",gt_faults=[])
                payload = dict(reviewer="R01",sync_sec=0,reps=[sample])
                self.assertEqual(client.post(url,json=payload).status_code,400)
                writer=cv2.VideoWriter(clip,cv2.VideoWriter_fourcc(*"mp4v"),10,(64,64))
                for _ in range(50):
                    writer.write(np.zeros((64,64,3),np.uint8))
                writer.release()
                for changes in [dict(sync_sec=7),dict(reviewer=""),dict(assisted=True),dict(reps=[]),
                                dict(reps=[dict(sample,t_end=6)]),dict(reps=[sample,dict(sample,rep_id=2)])]:
                    self.assertEqual(client.post(url,json={**payload,**changes}).status_code,400)
                # Invalid fault for squat -> 400
                bad = client.post("/api/annotate/save/S01_squat_90_side", json={
                    "reviewer":"R01","sync_sec":0,
                    "reps": [{"rep_id": 1, "t_start": 0.5, "t_peak": 1.2, "t_end": 2.0, "gt_status": "fault", "gt_faults": ["hip_sag"]}]
                })
                self.assertEqual(bad.status_code, 400)

                # Valid save -> 200 and verified_by_human=True
                good = client.post("/api/annotate/save/S01_squat_90_side", json={
                    "reviewer":"R01","sync_sec":0,
                    "reps": [
                        {"rep_id": 1, "t_start": 0.5, "t_peak": 1.2, "t_end": 2.0, "gt_status": "valid", "gt_faults": []},
                        {"rep_id": 2, "t_start": 2.5, "t_peak": 3.2, "t_end": 4.0, "gt_status": "fault", "gt_faults": ["forward_lean"]},
                    ]
                })
                self.assertEqual(good.status_code, 200)
                self.assertTrue(good.json()["verified_by_human"])

                with open(tmp_manifest, encoding="utf-8") as f:
                    saved = json.load(f)
                entry = next(v for v in saved["videos"] if v["video_id"] == "S01_squat_90_side")
                self.assertTrue(entry["verified_by_human"])
                self.assertEqual(entry["total_reps"], 2)
            finally:
                ann_api.MANIFEST_PATH = orig_manifest


if __name__ == "__main__":
    unittest.main(verbosity=2)
