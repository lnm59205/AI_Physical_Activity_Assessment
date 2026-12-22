import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from core_ai.geometry import BIOMECHANICS_CONFIG


JOINT_NAMES_VI = {
    0: "mũi",
    7: "tai trái",
    8: "tai phải",
    11: "vai trái",
    12: "vai phải",
    13: "khuỷu tay trái",
    14: "khuỷu tay phải",
    15: "cổ tay trái",
    16: "cổ tay phải",
    23: "hông trái",
    24: "hông phải",
    25: "gối trái",
    26: "gối phải",
    27: "cổ chân trái",
    28: "cổ chân phải",
    29: "gót chân trái",
    30: "gót chân phải",
    31: "mũi chân trái",
    32: "mũi chân phải",
}


@dataclass
class OcclusionGateResult:
    """Kết quả kiểm tra cổng che khuất khớp và suy biến góc quay."""
    assessable: bool
    status: str  # "OK" | "UNASSESSABLE"
    reason: str = ""
    missing_joints: List[int] = field(default_factory=list)
    out_of_bounds_joints: List[int] = field(default_factory=list)
    occlusion_duration_sec: float = 0.0


class OcclusionViewpointGate:
    """
    Bước 2 của Pipeline 5 bước:
    Kiểm tra tập điểm mốc bắt buộc theo từng bài tập (visibility, biên ảnh, góc quay).
    Nếu mất dấu kéo dài vượt max_occlusion_sec (mặc định 0.25s) hoặc rơi ra ngoài biên,
    trả về trạng thái UNASSESSABLE ("Không thể đánh giá") kèm lý do cụ thể.
    """

    def __init__(self, config: Optional[dict] = None):
        cfg = (config or BIOMECHANICS_CONFIG).get("occlusion_gate", {})
        self.min_visibility = float(cfg.get("min_visibility", 0.30))
        self.edge_margin = float(cfg.get("edge_margin", 0.02))
        self.max_occlusion_sec = float(cfg.get("max_occlusion_sec", 0.25))
        self.required_chains: Dict[str, List[List[int]]] = cfg.get(
            "required_chains",
            {
                "squat": [[11, 23, 25, 27], [12, 24, 26, 28]],
                "pushup": [[11, 13, 15, 23, 27], [12, 14, 16, 24, 28]],
            },
        )
        # PushupEvaluator checks ankles separately for plank assessment.
        # Counting only needs the same-side shoulder, elbow, wrist and hip.
        if "pushup" in self.required_chains:
            self.required_chains = dict(self.required_chains)
            self.required_chains["pushup"] = [
                [i for i in chain if i not in (27, 28)]
                for chain in self.required_chains["pushup"]
            ]
        self._occlusion_since: Optional[float] = None
        self._last_exercise: Optional[str] = None

    def reset(self):
        self._occlusion_since = None

    def _check_joint(self, landmarks: dict, idx: int, w: float, h: float, min_vis: float) -> Tuple[bool, bool, bool]:
        """Return (ok, is_occluded, is_oob)."""
        lm = landmarks.get(idx)
        if not lm:
            return False, True, False
        vis = float(lm.get("vis", 0.0))
        if not math.isfinite(vis) or vis < min_vis:
            return False, True, False
        nx = float(lm["norm_x"]) if "norm_x" in lm else (float(lm.get("x", 0.0)) / w)
        ny = float(lm["norm_y"]) if "norm_y" in lm else (float(lm.get("y", 0.0)) / h)
        if not (self.edge_margin <= nx <= (1.0 - self.edge_margin) and self.edge_margin <= ny <= (1.0 - self.edge_margin)):
            return False, False, True
        return True, False, False

    def check(self, exercise_id: str, landmarks: Optional[dict], img_shape: tuple, timestamp: float) -> OcclusionGateResult:
        if exercise_id != self._last_exercise:
            self._occlusion_since = None
            self._last_exercise = exercise_id

        if not landmarks:
            if self._occlusion_since is None:
                self._occlusion_since = timestamp
            elapsed = max(0.0, timestamp - self._occlusion_since)
            if elapsed > self.max_occlusion_sec:
                return OcclusionGateResult(
                    assessable=False,
                    status="UNASSESSABLE",
                    reason="Không thể đánh giá: Không phát hiện đủ khung xương người tập",
                    occlusion_duration_sec=elapsed,
                )
            return OcclusionGateResult(assessable=True, status="OK", occlusion_duration_sec=elapsed)

        chains = self.required_chains.get(exercise_id)
        if not chains:
            self._occlusion_since = None
            return OcclusionGateResult(assessable=True, status="OK")

        h = float(img_shape[0]) if len(img_shape) >= 2 and img_shape[0] > 0 else 720.0
        w = float(img_shape[1]) if len(img_shape) >= 2 and img_shape[1] > 0 else 1280.0
        ex_cfg = BIOMECHANICS_CONFIG.get(exercise_id, {})
        min_vis = min(self.min_visibility, float(ex_cfg.get("vis_min", self.min_visibility)))

        best_missing: Optional[List[int]] = None
        best_oob: Optional[List[int]] = None

        for chain in chains:
            missing = []
            oob = []
            for idx in chain:
                ok, is_occ, is_oob = self._check_joint(landmarks, idx, w, h, min_vis)
                if not ok:
                    if is_oob:
                        oob.append(idx)
                    else:
                        missing.append(idx)
            if not missing and not oob:
                self._occlusion_since = None
                return OcclusionGateResult(assessable=True, status="OK")

            total_bad = len(missing) + len(oob)
            best_total = len(best_missing or []) + len(best_oob or [])
            if best_missing is None or total_bad < best_total:
                best_missing = missing
                best_oob = oob

        if self._occlusion_since is None:
            self._occlusion_since = timestamp
        elapsed = max(0.0, timestamp - self._occlusion_since)

        if elapsed > self.max_occlusion_sec:
            missing_list = best_missing or []
            oob_list = best_oob or []
            if oob_list and not missing_list:
                names = ", ".join(JOINT_NAMES_VI.get(i, f"khớp {i}") for i in oob_list[:2])
                reason = f"Không thể đánh giá: Khớp {names} nằm sát hoặc ngoài biên ảnh"
            else:
                target_list = missing_list or oob_list
                names = ", ".join(JOINT_NAMES_VI.get(i, f"khớp {i}") for i in target_list[:2])
                reason = f"Không thể đánh giá: Khuất khớp {names}"
            return OcclusionGateResult(
                assessable=False,
                status="UNASSESSABLE",
                reason=reason,
                missing_joints=missing_list,
                out_of_bounds_joints=oob_list,
                occlusion_duration_sec=elapsed,
            )

        return OcclusionGateResult(
            assessable=True,
            status="OK",
            missing_joints=best_missing or [],
            out_of_bounds_joints=best_oob or [],
            occlusion_duration_sec=elapsed,
        )
