/**
 * ============================================================================
 * STREAKFIT BIOMECHANICS CORE ENGINE SDK (v2.0 - UI-Agnostic Standalone Core)
 * ============================================================================
 * Pure Computer Vision, Signal Filtering (1€ Filter), Isotropic Metric Geometry,
 * Scale-Invariant Anthropometric Exercise FSM, Dual-Engine Pose Transport
 * (60 FPS Local MediaPipe WebGL GPU + Binary WebSocket Stream Fallback),
 * and Object-Fit-Synced Canvas Skeleton Renderer.
 *
 * ARCHITECTURAL GUARANTEE:
 * - ZERO hardcoded DOM IDs or CSS classes inside this engine.
 * - Any UI (HTML/CSS/Tailwind/React/Vue/Custom) can be replaced freely without
 *   ever breaking pose tracking, rep counting, or biomechanical telemetry.
 * ============================================================================
 */
(function (global) {
  'use strict';

  /* ------------------------------------------------------------------------
   * 1. ANATOMICAL TOPOLOGY & CONSTANTS (MediaPipe BlazePose 33 Keypoints)
   * ------------------------------------------------------------------------ */
  const POSE_CONNECTIONS = [
    [0, 11], [0, 12],                                 // Head-to-Shoulders axis
    [11, 12], [11, 13], [13, 15],                     // Clavicle & Left Arm
    [12, 14], [14, 16],                               // Right Arm
    [11, 23], [12, 24], [23, 24],                     // Torso & Pelvis
    [23, 25], [25, 27], [27, 29], [29, 31], [27, 31], // Left Lower Limb
    [24, 26], [26, 28], [28, 30], [30, 32], [28, 32]  // Right Lower Limb
  ];

  const ATHLETIC_JOINTS = new Set([
    0, 11, 12, 13, 14, 15, 16,
    23, 24, 25, 26, 27, 28, 29, 30, 31, 32
  ]);

  /* Synchronized 1:1 with core_ai/biomechanics_config.json (verified by test_parity_py_js.py) */
  const BIOMECHANICS_CONFIG = {
    "schema_version": "2.1",
    "filter": {
      "min_cutoff": 1.35,
      "beta": 6.0,
      "d_cutoff": 1.0,
      "ema_alpha": 0.35,
      "max_gap_sec": 0.35,
      "vis_reset_thresh": 0.15
    },
    "occlusion_gate": {
      "min_visibility": 0.30,
      "edge_margin": 0.02,
      "max_occlusion_sec": 0.25,
      "required_chains": {
        "squat": [[11, 23, 25, 27], [12, 24, 26, 28]],
        "pushup": [[11, 13, 15, 23, 27], [12, 14, 16, 24, 28]],
        "situp": [[11, 23, 25, 27], [12, 24, 26, 28]],
        "pike_pushup": [[11, 13, 15, 23, 27], [12, 14, 16, 24, 28]],
        "good_morning": [[11, 23, 25, 27], [12, 24, 26, 28]]
      }
    },
    "fusion": {
      "softmax_temp": 12.0,
      "glitch_diff_deg": 25.0,
      "glitch_jump_deg": 30.0,
      "glitch_stable_deg": 18.0,
      "glitch_penalty": 0.10,
      "max_slew_deg_per_sec": 450.0,
      "slew_max_dt_sec": 0.12
    },
    "squat": {
      "vis_min": 0.30,
      "vis_bilateral_thresh": 0.50,
      "min_valid_angle": 12.0,
      "single_side_symmetry": 96.0,
      "baseline_knee_min": 152.0,
      "baseline_thigh_ratio_min": 0.45,
      "baseline_torso_max": 35.0,
      "chair_thigh_ratio_max": 0.42,
      "ankle_below_knee_torso_factor": 0.12,
      "down_enter_angle": 138.0,
      "valid_depth_min": 15.0,
      "valid_depth_max": 98.5,
      "target_depth_angle": 95.0,
      "world_valid_depth_max": 90.0,
      "world_target_depth_angle": 85.0,
      "down_to_up_delta": 12.0,
      "down_to_up_min_angle": 105.0,
      "bottom_to_up_delta": 10.0,
      "bottom_to_up_min_angle": 102.0,
      "lockout_angle": 145.0,
      "min_rep_duration_sec": 0.35,
      "rep_cooldown_sec": 0.35,
      "min_attempt_angle": 128.0,
      "torso_lean_max": 45.0,
      "torso_fail_ratio": 0.40,
      "prone_abort_torso_angle": 72.0,
      "frontal_vis_min": 0.55,
      "frontal_sh_span_factor": 0.50,
      "frontal_ankle_span_factor": 0.35,
      "valgus_knee_max_angle": 120.0,
      "valgus_knee_to_ankle_ratio": 0.72,
      "valgus_fail_ratio": 0.45,
      "technique_visibility_min": 0.70,
      "single_leg_visibility_min": 0.85,
      "depth_consistency_ratio": 0.04,
      "heel_rise_min_deg": 18.0,
      "heel_rise_hold_sec": 0.12,
      "technique_sample_gap_sec": 0.18,
      "standing_knee_tolerance_deg": 10.0,
      "standing_hip_tolerance_deg": 15.0,
      "fsm_timeout_sec": 5.0,
      "lost_person_timeout_sec": 1.0,
      "calories_per_rep": 0.35
    },
    "pushup": {
      "vis_min": 0.22,
      "vis_bilateral_thresh": 0.35,
      "min_valid_angle": 38.0,
      "single_side_symmetry": 95.0,
      "plank_chain_vis_min": 0.35,
      "front_view_sh_factor": 0.52,
      "front_view_arm_vis_min": 0.28,
      "upright_torso_min_deg": 36.0,
      "wrist_drift_max": 0.18,
      "wrist_anchor_vis_min": 0.30,
      "wrist_point_vis_min": 0.65,
      "arm_chain_vis_min": 0.40,
      "arm_chain_max_gap_sec": 0.35,
      "front_wrist_drift_shoulder_ratio": 0.30,
      "front_wrist_drift_hold_sec": 0.10,
      "baseline_elbow_min": 140.0,
      "down_enter_angle": 126.0,
      "valid_depth_min": 38.0,
      "valid_depth_max": 98.5,
      "target_depth_angle": 95.0,
      "down_to_up_delta": 12.0,
      "down_to_up_min_angle": 95.0,
      "bottom_to_up_delta": 10.0,
      "bottom_to_up_min_angle": 100.0,
      "lockout_angle": 142.0,
      "min_rep_duration_sec": 0.48,
      "rep_cooldown_sec": 0.35,
      "min_attempt_angle": 116.0,
      "plank_body_min_angle": 145.0,
      "plank_fail_ratio": 0.35,
      "posture_max_sample_gap_sec": 0.12,
      "posture_min_coverage": 0.6,
      "fsm_timeout_sec": 5.0,
      "lost_person_timeout_sec": 1.0,
      "calories_per_rep": 0.42
    },
    "situp": {
      "display_name": "Gập Bụng (Sit-up)",
      "primary_triplets": [[11, 23, 25], [12, 24, 26]],
      "vis_min": 0.25,
      "vis_bilateral_thresh": 0.40,
      "min_valid_angle": 18.0,
      "single_side_symmetry": 95.0,
      "down_enter_angle": 112.0,
      "valid_depth_min": 20.0,
      "valid_depth_max": 68.0,
      "target_depth_angle": 55.0,
      "down_to_up_delta": 10.0,
      "down_to_up_min_angle": 75.0,
      "bottom_to_up_delta": 10.0,
      "bottom_to_up_min_angle": 75.0,
      "lockout_angle": 118.0,
      "min_attempt_angle": 98.0,
      "min_rep_duration_sec": 0.40,
      "rep_cooldown_sec": 0.30,
      "foot_lift_torso_ratio": 0.18,
      "foot_lift_fail_ratio": 0.25,
      "fsm_timeout_sec": 5.0,
      "lost_person_timeout_sec": 1.0,
      "calories_per_rep": 0.25
    },
    "pike_pushup": {
      "display_name": "Pike Push-up (Vai)",
      "primary_triplets": [[11, 13, 15], [12, 14, 16]],
      "secondary_triplets": [[11, 23, 27], [12, 24, 28]],
      "vis_min": 0.25,
      "vis_bilateral_thresh": 0.40,
      "min_valid_angle": 35.0,
      "single_side_symmetry": 95.0,
      "down_enter_angle": 132.0,
      "valid_depth_min": 35.0,
      "valid_depth_max": 100.0,
      "target_depth_angle": 92.0,
      "down_to_up_delta": 10.0,
      "down_to_up_min_angle": 102.0,
      "bottom_to_up_delta": 10.0,
      "bottom_to_up_min_angle": 102.0,
      "lockout_angle": 145.0,
      "min_attempt_angle": 122.0,
      "min_rep_duration_sec": 0.45,
      "rep_cooldown_sec": 0.30,
      "hip_angle_max": 125.0,
      "posture_fail_ratio": 0.35,
      "fsm_timeout_sec": 5.0,
      "lost_person_timeout_sec": 1.0,
      "calories_per_rep": 0.40
    },
    "good_morning": {
      "display_name": "Bodyweight Good Morning (Lưng)",
      "primary_triplets": [[11, 23, 25], [12, 24, 26]],
      "secondary_triplets": [[23, 25, 27], [24, 26, 28]],
      "vis_min": 0.28,
      "vis_bilateral_thresh": 0.45,
      "min_valid_angle": 40.0,
      "single_side_symmetry": 95.0,
      "down_enter_angle": 142.0,
      "valid_depth_min": 42.0,
      "valid_depth_max": 105.0,
      "target_depth_angle": 95.0,
      "down_to_up_delta": 10.0,
      "down_to_up_min_angle": 110.0,
      "bottom_to_up_delta": 10.0,
      "bottom_to_up_min_angle": 110.0,
      "lockout_angle": 155.0,
      "min_attempt_angle": 130.0,
      "min_rep_duration_sec": 0.45,
      "rep_cooldown_sec": 0.30,
      "knee_min_angle": 135.0,
      "posture_fail_ratio": 0.30,
      "fsm_timeout_sec": 5.0,
      "lost_person_timeout_sec": 1.0,
      "calories_per_rep": 0.32
    }
  };

  /* ------------------------------------------------------------------------
   * 2. ADAPTIVE SIGNAL PROCESSING: 1€ FILTER (Casiez et al., CHI 2012)
   *    Calibrated for normalized [0, 1] coordinates (minCutoff=1.35, beta=6.0).
   * ------------------------------------------------------------------------ */
  class LowPassFilter1D {
    constructor(alpha = 0.5) {
      this.alpha = alpha;
      this.prev = null;
    }
    reset() {
      this.prev = null;
    }
    filter(x, alpha) {
      if (alpha !== undefined) this.alpha = alpha;
      if (this.prev === null || !Number.isFinite(this.prev)) {
        this.prev = x;
        return x;
      }
      const out = this.alpha * x + (1.0 - this.alpha) * this.prev;
      this.prev = out;
      return out;
    }
  }

  class OneEuroFilter1D {
    constructor(
      minCutoff = BIOMECHANICS_CONFIG.filter.min_cutoff,
      beta = BIOMECHANICS_CONFIG.filter.beta,
      dCutoff = BIOMECHANICS_CONFIG.filter.d_cutoff,
      maxGapSec = BIOMECHANICS_CONFIG.filter.max_gap_sec
    ) {
      this.minCutoff = minCutoff;
      this.beta = beta;
      this.dCutoff = dCutoff;
      this.maxGapSec = maxGapSec;
      this.xFilter = new LowPassFilter1D();
      this.dxFilter = new LowPassFilter1D();
      this.tPrev = null;
    }

    _alpha(cutoff, dt) {
      const r = 2.0 * Math.PI * cutoff * dt;
      return r / (r + 1.0);
    }

    reset() {
      this.tPrev = null;
      this.xFilter.reset();
      this.dxFilter.reset();
    }

    filter(x, tSec) {
      if (!Number.isFinite(x)) return 0;
      if (this.tPrev === null) {
        this.tPrev = tSec;
        this.xFilter.prev = x;
        this.dxFilter.prev = 0.0;
        return x;
      }
      let dt = tSec - this.tPrev;
      // Auto-reset if occluded/stale for > maxGapSec to prevent "flying limb" snap lag
      if (dt > this.maxGapSec || dt < -1e-6) {
        this.reset();
        this.tPrev = tSec;
        this.xFilter.prev = x;
        this.dxFilter.prev = 0.0;
        return x;
      }
      if (dt <= 0.0005) dt = 0.008;

      const prevX = this.xFilter.prev !== null ? this.xFilter.prev : x;
      const dx = (x - prevX) / dt;
      const edx = this.dxFilter.filter(dx, this._alpha(this.dCutoff, dt));
      const cutoff = this.minCutoff + this.beta * Math.abs(edx);
      const out = this.xFilter.filter(x, this._alpha(cutoff, dt));
      this.tPrev = tSec;
      return out;
    }
  }

  class LandmarkFilterBank {
    constructor(
      minCutoff = BIOMECHANICS_CONFIG.filter.min_cutoff,
      beta = BIOMECHANICS_CONFIG.filter.beta
    ) {
      this.minCutoff = minCutoff;
      this.beta = beta;
      this.visResetThresh = BIOMECHANICS_CONFIG.filter.vis_reset_thresh;
      this.bank = {};
    }

    resetAll() {
      this.bank = {};
    }

    filterLandmarks(rawDict, tSec, aspectRatio = 1.7778) {
      if (!rawDict) {
        this.resetAll();
        return null;
      }
      const filtered = {};
      for (const id in this.bank) {
        if (!rawDict[id]) delete this.bank[id];
      }
      for (const key in rawDict) {
        const id = Number(key);
        const pt = rawDict[key];
        if (!pt) continue;
        const vis = pt.vis !== undefined ? pt.vis : 1.0;
        const foot = id >= 29 && id <= 32;
        if (foot && (vis < BIOMECHANICS_CONFIG.squat.technique_visibility_min ||
            pt.x < 0 || pt.x > 1 || pt.y < 0 || pt.y > 1)) {
          delete this.bank[id];
          continue;
        }
        if (vis < this.visResetThresh) {
          if (this.bank[id]) {
            delete this.bank[id].anchor;
            this.bank[id].fx.reset();
            this.bank[id].fy.reset();
            this.bank[id].fz.reset();
          }
          // Keep raw occluded landmark with low vis (matching Python PoseDetector)
          filtered[id] = {
            id,
            x: pt.x,
            y: pt.y,
            nx: pt.x,
            ny: pt.y,
            mx: pt.x * aspectRatio,
            my: pt.y,
            z: pt.z !== undefined ? pt.z : 0,
            vis,
            world: pt.world || null,
            world_vis: pt.world_vis !== undefined ? pt.world_vis : vis
          };
          continue;
        }
        if (!this.bank[id]) {
          this.bank[id] = {
            fx: new OneEuroFilter1D(this.minCutoff, this.beta),
            fy: new OneEuroFilter1D(this.minCutoff, this.beta),
            fz: new OneEuroFilter1D(this.minCutoff, this.beta)
          };
        }
        let nx = this.bank[id].fx.filter(pt.x, tSec);
        let ny = this.bank[id].fy.filter(pt.y, tSec);
        // Display-only contact anchor. Scoring still sees every filtered movement.
        let drawX = nx, drawY = ny;
        if (id >= 27 && id <= 32) {
          const slot = this.bank[id], anchor = slot.anchor;
          const radius = foot ? .012 : .006;
          if (anchor && tSec > anchor.t && tSec-anchor.t <= .35) {
            const shift = Math.hypot((nx-anchor.x)*aspectRatio, ny-anchor.y);
            // Release immediately for a step, after two samples for smaller motion.
            if (shift < radius || (shift < 3*radius && !anchor.pending)) {
              drawX = anchor.x;
              drawY = anchor.y;
            }
            slot.anchor = {x:drawX, y:drawY, t:tSec, pending:shift >= radius && drawX === anchor.x && drawY === anchor.y};
          } else slot.anchor = {x:nx, y:ny, t:tSec};
        }
        const nz = pt.z !== undefined ? this.bank[id].fz.filter(pt.z, tSec) : 0;
        filtered[id] = {
          id,
          x: nx,
          y: ny,
          drawX, drawY,
          nx,
          ny,
          // Aspect-ratio-corrected isotropic metric coordinates for true 2D Euclidean angles
          mx: nx * aspectRatio,
          my: ny,
          rawY: pt.y,
          inFrame: pt.x >= 0 && pt.x <= 1 && pt.y >= 0 && pt.y <= 1,
          z: nz,
          vis,
          world: pt.world || null,
          world_vis: pt.world_vis !== undefined ? pt.world_vis : vis
        };
      }
      return filtered;
    }
  }

  /* ------------------------------------------------------------------------
   * 3. ISOTROPIC METRIC KINEMATICS GEOMETRY
   *    Uses aspect-ratio-corrected (mx, my) so 16:9 / 4:3 / 9:16 cameras
   *    produce identical true anatomical joint angles (zero projection squish).
   * ------------------------------------------------------------------------ */
  const KinematicsMath = {
    angle2D(a, b, c) {
      if (!a || !b || !c) return 180.0;
      const ax = a.mx !== undefined ? a.mx : a.x;
      const ay = a.my !== undefined ? a.my : a.y;
      const bx = b.mx !== undefined ? b.mx : b.x;
      const by = b.my !== undefined ? b.my : b.y;
      const cx = c.mx !== undefined ? c.mx : c.x;
      const cy = c.my !== undefined ? c.my : c.y;

      const bax = ax - bx, bay = ay - by;
      const bcx = cx - bx, bcy = cy - by;
      const normBA = Math.hypot(bax, bay);
      const normBC = Math.hypot(bcx, bcy);
      if (normBA < 1e-6 || normBC < 1e-6) return 0.0;

      const cosVal = Math.max(-1.0, Math.min(1.0, (bax * bcx + bay * bcy) / (normBA * normBC)));
      return (Math.acos(cosVal) * 180.0) / Math.PI;
    },

    angle3D(a, b, c) {
      if (!a || !b || !c) return null;
      const bax = a[0] - b[0], bay = a[1] - b[1], baz = a[2] - b[2];
      const bcx = c[0] - b[0], bcy = c[1] - b[1], bcz = c[2] - b[2];
      const normBA = Math.hypot(bax, bay, baz);
      const normBC = Math.hypot(bcx, bcy, bcz);
      if (normBA < 1e-6 || normBC < 1e-6) return null;
      const dot = bax * bcx + bay * bcy + baz * bcz;
      const cosVal = Math.max(-1.0, Math.min(1.0, dot / (normBA * normBC)));
      return (Math.acos(cosVal) * 180.0) / Math.PI;
    },

    verticalInclination(top, bottom) {
      if (!top || !bottom) return 0.0;
      const tx = top.mx !== undefined ? top.mx : top.x;
      const ty = top.my !== undefined ? top.my : top.y;
      const bx = bottom.mx !== undefined ? bottom.mx : bottom.x;
      const by = bottom.my !== undefined ? bottom.my : bottom.y;

      const dx = Math.abs(bx - tx);
      const dy = Math.abs(by - ty);
      if (dy < 1e-6) return 90.0;
      return (Math.atan2(dx, dy) * 180.0) / Math.PI;
    },

    distance2D(p1, p2) {
      if (!p1 || !p2) return 0.0;
      const x1 = p1.mx !== undefined ? p1.mx : p1.x;
      const y1 = p1.my !== undefined ? p1.my : p1.y;
      const x2 = p2.mx !== undefined ? p2.mx : p2.x;
      const y2 = p2.my !== undefined ? p2.my : p2.y;
      return Math.hypot(x2 - x1, y2 - y1);
    },

    midpoint(p1, p2) {
      if (p1 && p2) {
        return {
          x: (p1.x + p2.x) * 0.5,
          y: (p1.y + p2.y) * 0.5,
          nx: ((p1.nx ?? p1.x) + (p2.nx ?? p2.x)) * 0.5,
          ny: ((p1.ny ?? p1.y) + (p2.ny ?? p2.y)) * 0.5,
          mx: ((p1.mx ?? p1.x) + (p2.mx ?? p2.x)) * 0.5,
          my: ((p1.my ?? p1.y) + (p2.my ?? p2.y)) * 0.5,
          vis: Math.min(p1.vis ?? 1, p2.vis ?? 1)
        };
      }
      return p1 || p2 || null;
    },

    fuseBilateralAngle(
      lAngle,
      rAngle,
      lVis,
      rVis,
      visThresh = 0.50,
      minValidAngle = 12.0,
      singleSideSymmetry = 96.0,
      prevAngle = null
    ) {
      const cfg = BIOMECHANICS_CONFIG.fusion;
      const lOk = (lVis >= visThresh) && (lAngle >= minValidAngle);
      const rOk = (rVis >= visThresh) && (rAngle >= minValidAngle);

      if (lOk && rOk) {
        const dv = Math.max(-2.0, Math.min(2.0, lVis - rVis));
        let wL = 1.0 / (1.0 + Math.exp(-cfg.softmax_temp * dv));
        let wR = 1.0 - wL;

        if (prevAngle !== null && prevAngle !== undefined && Math.abs(lAngle - rAngle) > cfg.glitch_diff_deg) {
          const dL = Math.abs(lAngle - prevAngle);
          const dR = Math.abs(rAngle - prevAngle);
          if (dL > cfg.glitch_jump_deg && dR < cfg.glitch_stable_deg) {
            wL *= cfg.glitch_penalty;
          } else if (dR > cfg.glitch_jump_deg && dL < cfg.glitch_stable_deg) {
            wR *= cfg.glitch_penalty;
          }
          const wSum = wL + wR;
          if (wSum > 0) {
            wL /= wSum;
            wR /= wSum;
          }
        }

        const fused = wL * lAngle + wR * rAngle;
        const symmetry = Math.abs(lVis - rVis) > 0.15
          ? singleSideSymmetry
          : Math.max(0, Math.min(100, 100 - Math.abs(lAngle - rAngle) * 1.8));
        return { angle: fused, symmetry };
      }

      if (lOk && !rOk) return { angle: lAngle, symmetry: singleSideSymmetry };
      if (rOk && !lOk) return { angle: rAngle, symmetry: singleSideSymmetry };
      return { angle: lVis >= rVis ? lAngle : rAngle, symmetry: singleSideSymmetry };
    },

    applySlewRateGuard(rawAngle, prevAngle, dtSec) {
      if (prevAngle === null || prevAngle === undefined || dtSec === null || dtSec === undefined) {
        return rawAngle;
      }
      const cfg = BIOMECHANICS_CONFIG.fusion;
      if (dtSec > 0.0 && dtSec <= cfg.slew_max_dt_sec) {
        const maxDelta = cfg.max_slew_deg_per_sec * dtSec;
        const delta = rawAngle - prevAngle;
        if (Math.abs(delta) > maxDelta) {
          return prevAngle + (delta >= 0 ? maxDelta : -maxDelta);
        }
      }
      return rawAngle;
    }
  };

  /* ------------------------------------------------------------------------
   * 4. PLUGGABLE EXERCISE BIOMECHANICS EVALUATORS
   * ------------------------------------------------------------------------ */
  const DEPTH_MESSAGES = {
    "pose": "Mất dấu người tập gần đáy.",
    "joints": "Hông hoặc gối chưa đủ rõ ở đáy.",
    "ankles": "Thiếu mốc cổ chân để đo độ sâu.",
    "disagree": "Hai chân cho kết quả độ sâu 3D trái nhau.",
    "projection": "Độ sâu 2D và 3D trái nhau ở góc chéo.",
    "world": "Thiếu dữ liệu 3D ở đáy.",
    "timing": "Khoảng cách giữa các mẫu ở đáy quá dài.",
    "single": "Chưa đủ mẫu liên tiếp của cùng một chân."
};

  class SquatTechnique {
    constructor(cfg) {
      this.cfg = cfg;
      this.standing = null;
      this.references = [null,null];
      this.history = [[],[]];
      this.clearRep();
    }

    breakFootTrack() {
      for (const h of this.heels) h.run = h.last = null;
    }

    gap(now, reason='pose') {
      this.gaps.push({time:now,reason});
      this.previousDepth = null;
      this.breakFootTrack();
    }

    clearRep() {
      this.bottom = null;
      this.previousDepth = null;
      this.depthConfirmed = false;
      this.depthGap = false;
      this.depthPeak = null;
      this.depthWindow = [];
      this.depthSamples = 0;
      this.turn = [];
      this.fastBottom = false;
      this.depthSupported = null;
      this.heels = [0,1].map(() => ({run:null,last:null,duration:0,observed:0,peak:null}));
      this.gaps = [];
      this.singleSamples = {left:0,right:0};
      this.singleSupported = false;
      this.bridged = false;
    }

    frontalBody(lm) {
      const heights = [], lengths = [];
      this.sampleIssue = 'joints';
      const quality = p => p && p.inFrame !== false && p.world?.length === 3 && p.world.every(Number.isFinite)
        ? Math.min(p.vis ?? 0, p.world_vis ?? p.vis ?? 0) : 0;
      let vis = 1;
      for (const i of [23,24]) {
        const hip = lm[i], knee = lm[i+2], ankle = lm[i+4];
        const q = Math.min(quality(hip), quality(knee));
        if (q < this.cfg.technique_visibility_min) continue;
        vis = Math.min(vis,q);
        heights.push(hip.world[1]-knee.world[1]);
        if (quality(ankle) < this.cfg.technique_visibility_min) continue;
        const distance = (a,b) => Math.hypot(...a.world.map((v,j) => v-b.world[j]));
        const thigh = distance(hip,knee), shin = distance(knee,ankle);
        if (Math.min(thigh,shin)>1e-6)
          lengths.push({length:thigh+shin,side:i===23?'left':'right',q:Math.min(q,quality(ankle))});
      }
      if (!lengths.length) {
        if (heights.length) this.sampleIssue = 'ankles';
        return null;
      }
      if (heights.length===1) {
        const {length,side,q} = lengths[0];
        return q < this.cfg.single_leg_visibility_min ? null : {vis:q,offset:heights[0]/length,hipAngle:null,side};
      }
      const scale = Math.max(...lengths.map(v=>v.length));
      if (heights[0]*heights[1]<0 && Math.max(...heights.map(Math.abs))>this.cfg.depth_consistency_ratio*scale) {
        this.sampleIssue = 'disagree';
        return null;
      }
      const height = heights[0]*heights[1]<0 ? (heights[0]+heights[1])/2
        : (Math.abs(heights[0])<=Math.abs(heights[1]) ? heights[0] : heights[1]);
      const offset = height/scale;
      return {vis,offset,hipAngle:null,side:'front'};
    }

    sample(sides, frontal) {
      const visible = (...points) => points.every(p => p && p.inFrame !== false && p.vis >= this.cfg.technique_visibility_min);
      let body = null;
      const feet = sides.map(([shoulder, hip, knee, ankle, heel, toe], side) => {
        if (!visible(hip, knee, ankle)) return null;
        const leg = KinematicsMath.distance2D(hip, knee) + KinematicsMath.distance2D(knee, ankle);
        if (leg <= 0) return null;
        const vis = Math.min(hip.vis, knee.vis, ankle.vis);
        if (!body || vis > body.vis) {
          body = {
            vis, side, offset: ((hip.rawY ?? hip.my) - (knee.rawY ?? knee.my)) / leg,
            hipAngle: visible(shoulder) ? KinematicsMath.angle2D(shoulder, hip, knee) : null
          };
        }
        if (!visible(heel, toe) || Math.abs(toe.mx - heel.mx) < (frontal ? .22 : .14) * leg) return null;
        const tilt = Math.atan2(toe.my - heel.my, Math.abs(toe.mx - heel.mx)) * 180 / Math.PI;
        return {tilt, length: KinematicsMath.distance2D(heel,toe), heel:heel.my, toe:toe.my, ankle:ankle.my, toeX:toe.mx};
      });
      return { body: frontal ? null : body, feet };
    }

    calibrate(kneeAngle, { body, feet }) {
      if (body?.hipAngle != null) this.standing = [kneeAngle, body.hipAngle];
      feet.forEach((foot,i) => {
        const samples = this.history[i];
        if (!foot) { samples.length = 0; this.references[i] = null; return; }
        const refFoot = this.references[i] || samples[0];
        if (refFoot && Math.hypot(foot.toeX-refFoot.toeX,foot.toe-refFoot.toe) > .30*refFoot.length) {
          samples.length = 0;
          this.references[i] = null;
        }
        samples.push(foot);
        if (samples.length > 7) samples.shift();
        if (samples.length < 3) return;
        const ref = {};
        for (const key of Object.keys(foot)) {
          const values = samples.map(f => f[key]).sort((a,b) => a-b);
          const mid = values.length >> 1;
          ref[key] = (values[mid]+values[(values.length-1)>>1])/2;
        }
        if (samples.filter(f => Math.abs(f.tilt-ref.tilt) <= 4).length >= 3) this.references[i] = ref;
      });
    }

    _support(offset) {
      this.depthSupported = Math.max(this.depthSupported ?? -Infinity, offset);
      this.depthConfirmed = this.depthSupported >= 0;
    }

    observe(now, kneeAngle, { body, feet, issue='joints' }) {
      // Mirror SquatTechnique.observe. Positive offsets are below the knee.
      let previous = this.previousDepth;
      if (previous && !(now > previous.now && now - previous.now <= this.cfg.technique_sample_gap_sec)) {
        this.gaps.push({time:previous.now,reason:'timing'}, {time:now,reason:'timing'});
        previous = null;
      }
      this.previousDepth = body ? { now, body } : null;
      if (!body) {
        this.gaps.push({time:now,reason:issue});
        if (issue==='disagree' || issue==='projection') this.depthWindow = [];
        this.turn = [];
      } else {
        this.depthSamples++;
        const single = body.side==='left' || body.side==='right';
        if (single) this.singleSamples[body.side]++;
        if (!previous || previous.body.side !== body.side) this.turn = [];
        this.turn.push({t:now, y:body.offset, k:kneeAngle, v:body.vis});
        if (this.turn.length > 3) this.turn.shift();
        if (!single && this.turn.length === 3) {
          const [a,b,c] = this.turn, margin = this.cfg.depth_consistency_ratio;
          if (b.y > Math.max(a.y,c.y) && c.t-a.t >= .12) {
            if (b.y >= 0 && Math.max(a.y,c.y) >= -margin &&
                Math.min(a.v,b.v,c.v) >= .85 && b.k <= 100 &&
                b.k <= Math.min(a.k,c.k)+12 && Math.max(a.k,c.k)-b.k >= 8 &&
                Math.max((b.y-a.y)/(b.t-a.t),(b.y-c.y)/(c.t-b.t)) <= 3) {
              this.fastBottom = true;
              this._support(b.y);
            }
          }
        }
        this.depthWindow = this.depthWindow.filter(s => now > s.now && now-s.now <= .30 && s.body.side === body.side);
        this.depthWindow.push({now,body});
        const margin = this.cfg.depth_consistency_ratio;
        if (this.depthWindow.length >= 3) {
          if (single) this.singleSupported = true;
          const offsets = this.depthWindow.slice(-3).map(s=>s.body.offset).sort((a,b)=>a-b);
          this._support(offsets[2]-offsets[0] <= margin ? offsets[1] : offsets[0]);
        }
        if (!single && !previous && this.depthWindow.length >= 2) {
          const prior = this.depthWindow[this.depthWindow.length-2];
          if (now-prior.now <= .15 && Math.min(prior.body.vis,body.vis) >= .85 &&
              Math.min(prior.body.offset,body.offset)>=0 && Math.abs(prior.body.offset-body.offset)<=margin &&
              kneeAngle<=100 && this.bottom && this.bottom.knee<kneeAngle &&
              prior.now<this.bottom.time && this.bottom.time<now) {
            this.bridged = true;
            this._support(Math.min(prior.body.offset,body.offset));
          }
        }
        this.depthPeak = Math.max(this.depthPeak ?? -Infinity, body.offset);
        if (!single && previous && previous.body.side === body.side) {
          const a = previous.body.offset, b = body.offset;
          this._support(Math.abs(a-b)<=margin ? (a+b)/2 : Math.min(a,b));
        }
      }
      if (!this.bottom || kneeAngle < this.bottom.knee) this.bottom = { time: now, knee: kneeAngle, body };
      this.heels.forEach((h,i) => {
        const foot = feet[i], ref = this.references[i];
        if (!foot || !ref || foot.length/ref.length < .75 || foot.length/ref.length > 1.25 ||
            Math.abs(foot.toeX-ref.toeX) > .30*ref.length) {
          h.run = h.last = null;
          return;
        }
        const rise = foot.tilt-ref.tilt;
        const dt = h.last === null ? Infinity : now-h.last;
        const continuous = dt > 0 && dt <= this.cfg.technique_sample_gap_sec;
        h.last = now;
        if (continuous) h.observed += dt;
        h.peak = Math.max(h.peak || 0,rise);
        const lifted = ref.heel-foot.heel >= .12*ref.length && Math.abs(ref.toe-foot.toe) <= .15*ref.length &&
          ref.ankle-foot.ankle >= .05*ref.length;
        if (!lifted || rise < this.cfg.heel_rise_min_deg) { h.run = null; return; }
        if (h.run === null || !continuous) h.run = now;
        h.duration = Math.max(h.duration,now-h.run);
      });
    }

    detail(start, now, kneeAngle, { body }) {
      const round = (value, unit) => value == null ? null : Math.round(value * unit) / unit;
      const hip = body?.hipAngle ?? null;
      const baseline = this.standing;
      let standingCheck = 'unassessed';
      if (hip !== null && baseline) {
        standingCheck = kneeAngle >= baseline[0] - this.cfg.standing_knee_tolerance_deg
          && hip >= baseline[1] - this.cfg.standing_hip_tolerance_deg ? 'near_standing' : 'not_confirmed_at_count';
      }
      const distance = g => Math.abs(g.time-this.bottom.time);
      const nearby = this.gaps.filter(g => distance(g)<=this.cfg.technique_sample_gap_sec);
      let reason = nearby.sort((a,b)=>distance(a)-distance(b))[0]?.reason ?? null;
      if (this.depthSamples && this.singleSamples.left+this.singleSamples.right===this.depthSamples && !this.singleSupported)
        reason = 'single';
      this.depthGap = !!reason;
      for (const h of this.heels) h.check = h.duration >= this.cfg.heel_rise_hold_sec ? 'heel_rise'
        : h.observed >= .60*(now-start) ? 'no_sustained_rise' : 'unassessed';
      const [left,right] = this.heels;
      const heel = (left.check === 'heel_rise') !== (right.check === 'heel_rise')
        ? (left.check === 'heel_rise' ? left : right) : (left.observed >= right.observed ? left : right);
      return {
        start_sec: round(start, 1000),
        bottom_sec: round(this.bottom.time, 1000),
        counted_sec: round(now, 1000),
        descent_sec: round(this.bottom.time - start, 1000),
        ascent_to_count_sec: round(now - this.bottom.time, 1000),
        depth_check: this.depthConfirmed ? 'below' : (!this.depthGap && this.depthSupported !== null && this.depthPeak <= this.cfg.depth_consistency_ratio ? 'above' : 'unassessed'),
        fast_bottom: this.fastBottom,
        depth_peak_ratio: round(this.depthPeak, 10000),
        depth_supported_ratio: round(this.depthSupported,100000),
        depth_samples: this.depthSamples,
        depth_gap_reason: reason,
        depth_gap_count: nearby.length,
        depth_bridged: this.bridged,
        single_leg_samples: {...this.singleSamples},
        hip_below_knee_leg_ratio: round(this.bottom.body?.offset, 1000),
        hip_bottom_deg: round(this.bottom.body?.hipAngle, 10),
        knee_at_count_deg: round(kneeAngle, 10),
        hip_at_count_deg: round(hip, 10),
        standing_knee_deg: round(baseline?.[0], 10),
        standing_hip_deg: round(baseline?.[1], 10),
        standing_check: standingCheck,
        heel_checks: {left:left.check, right:right.check},
        heel_check: heel.check,
        heel_side: heel.peak === null ? null : heel === left ? 'left' : 'right',
        heel_max_change_deg: round(heel.peak,10),
        heel_rise_sec: round(heel.duration,1000),
        heel_observed_sec: round(heel.observed,1000)
      };
    }
  }

  class SquatBiomechanicsEvaluator {
    constructor(options = {}) {
      this.cfg = BIOMECHANICS_CONFIG.squat;
      const dm = options.depthMode || 'image_2d';
      this.depthMode = (dm === 'world_3d' || dm === 'auto') ? dm : 'image_2d';
      this.meta = {
        id: 'squat',
        stepIndex: 1,
        totalSteps: 2,
        name: 'Squat Kỹ Thuật',
        nameKey: 'bodyweight_squat',
        criteria: 'Hông ngang hoặc thấp hơn gối · Thân và bàn chân ổn định',
        criteriaKey: 'squat_criteria',
        primaryJointLabel: 'Góc khớp gối (Trái / Phải)',
        secondaryJointLabel: 'Độ nghiêng thân người (so với phương đứng)',
        badgePrimary: 'GÓC GỐI:',
        badgeSecondary: 'GÓC THÂN:',
        defaultTarget: 15,
        validDepthMin: this.cfg.valid_depth_min,
        validDepthMax: this.cfg.valid_depth_max,
        lockoutAngle: this.cfg.lockout_angle,
        caloriesPerRep: this.cfg.calories_per_rep
      };
      this.reset();
    }

    setDepthMode(mode) {
      if (mode === 'image_2d' || mode === 'world_3d' || mode === 'auto') {
        this.depthMode = mode;
      }
    }

    _estimateView(lm, torsoLen) {
      const widths = [], turns = [];
      for (const [i,j] of [[11,12],[23,24]]) {
        const a=lm[i], b=lm[j];
        if (!a || !b || Math.min(a.vis,b.vis)<.45 || a.inFrame===false || b.inFrame===false) continue;
        widths.push(Math.abs(a.mx-b.mx)/torsoLen);
        if (![a,b].every(p => p.world?.length===3 && p.world.every(Number.isFinite) &&
            Math.min(p.vis,p.world_vis ?? p.vis)>=.65)) continue;
        const dx=a.world[0]-b.world[0], dz=a.world[2]-b.world[2];
        const span=Math.hypot(dx,dz);
        if (span>.08) turns.push(Math.abs(dz)/span);
      }
      if (!widths.length) return this.detectedView;
      const span=Math.max(...widths);
      if (span<(this.viewReady && this.detectedView!=='side' ? .27 : .35) || (turns.length===2 && Math.min(...turns)>.86)) return 'side';
      if (!turns.length && [11,12,23,24].some(i => lm[i]?.world)) return 'diagonal';
      if (widths.length===2 && span>=.55 && Math.min(...widths)>=.28 &&
          (!turns.length || Math.max(...turns)<.38)) return 'front';
      return 'diagonal';
    }

    _updateView(candidate) {
      this.viewCount = candidate===this.pendingView ? this.viewCount+1 : 1;
      this.pendingView = candidate;
      if (!this.viewReady || this.viewCount>=3) {
        if (candidate!==this.detectedView) {
          this.technique = new SquatTechnique(this.cfg);
          this.hasStandingBaseline = false;
          this.prevFilteredKnee = null;
        }
        this.detectedView = candidate;
        this.viewReady = true;
      }
    }

    _diagonalValgus(lm) {
      // Compare leg spacing along the pelvis axis, independent of camera yaw.
      const points = [23,24,25,26,27,28].map(i => lm[i]);
      if (!points.every(p => p && p.inFrame !== false && p.world?.length === 3 &&
          p.world.every(Number.isFinite) && Math.min(p.vis,p.world_vis ?? p.vis) >= this.cfg.technique_visibility_min)) return false;
      const [hip,other,left,right,ankle,far] = points.map(p => p.world);
      const dx = other[0]-hip[0], dz = other[2]-hip[2], width = Math.hypot(dx,dz);
      if (width < .08) return false;
      const span = (a,b) => ((b[0]-a[0])*dx + (b[2]-a[2])*dz)/width;
      const stance = span(ankle,far);
      return stance >= .8*width && span(left,right) > 0 &&
        span(left,right) < this.cfg.valgus_knee_to_ankle_ratio*stance &&
        span(ankle,left) > .08*stance && span(right,far) > .08*stance;
    }

    _worldKneeAngle(lm, ids) {
      const joints = ids.map((idx) => lm[idx]);
      for (const j of joints) {
        if (!j || j.inFrame===false || !Array.isArray(j.world) || j.world.length !== 3 || !j.world.every(Number.isFinite)) return null;
        const wv = j.world_vis !== undefined ? j.world_vis : j.vis;
        if (Math.min(j.vis ?? 0, wv ?? 0) < this.cfg.vis_bilateral_thresh) return null;
      }
      return KinematicsMath.angle3D(joints[0].world, joints[1].world, joints[2].world);
    }

    reset() {
      this.state = 'READY';
      this.repsCount = 0;
      this.invalidRepsCount = 0;
      this.unassessedReps = 0;
      this.minDepthAngle = 180.0;
      this.maxTorsoAngle = 0.0;
      this.downFrames = 0;
      this.postureErrorFrames = 0;
      this.valgusFrames = 0;
      this.hasStandingBaseline = false;
      this.depthViewLimited = false;
      this.depthSource = 'image_2d';
      this.detectedView = 'side';
      this.viewReady = false;
      this.viewCount = 0;
      this.technique = new SquatTechnique(this.cfg);
      this.repStartTime = 0;
      this.lastStandingTime = null;
      this.lastValidPoseTime = 0;
      this.prevFilteredKnee = null;
      this.bottomTime = 0;
      this.lastRepTime = 0;
      this.isFormCorrect = true;
      this.formScore = 100.0;
      this.repQualityScores = [];
      this.repDetails = [];
      this.feedback = 'Đứng thẳng toàn thân trước camera để bắt đầu Squat.';
      this.feedbackCode = 'READY';
      this.currentErrors = [];
    }

    interruptTracking() {
      this._abortActiveRep();
      this.hasStandingBaseline = false;
      this.technique = new SquatTechnique(this.cfg);
      this.prevFilteredKnee = null;
      this.lastStandingTime = 0;
      this.viewReady = false;
      this.viewCount = 0;
      this.lastValidPoseTime = 0;
    }

    _abortActiveRep(msg = 'Tư thế sẵn sàng. Quay ngang để đo độ sâu.', code = 'READY') {
      if (this.state !== 'READY') {
        this.technique.clearRep();
        this.state = 'READY';
        this.minDepthAngle = 180.0;
        this.maxTorsoAngle = 0.0;
        this.downFrames = 0;
        this.postureErrorFrames = 0;
        this.valgusFrames = 0;
        this.repStartTime = 0;
        this.currentErrors = [];
        this.isFormCorrect = true;
        this.feedback = msg;
        this.feedbackCode = code;
      }
    }

    evaluate(lm, nowSec, isCalibrating = false) {
      const cfg = this.cfg;

      if (!lm) {
        this.technique.breakFootTrack();
        this.technique.previousDepth = null;
        if (this.state !== 'READY') this.technique.gap(nowSec);
        this.prevFilteredKnee = null;
        if (this.state !== 'READY' && this.lastValidPoseTime > 0 && (nowSec - this.lastValidPoseTime) >= cfg.lost_person_timeout_sec) {
          this._abortActiveRep('Vui lòng đứng vào tầm nhìn camera.', 'NO_PERSON');
        } else {
          this.feedback = 'Vui lòng đứng vào tầm nhìn camera.';
          this.feedbackCode = 'NO_PERSON';
        }
        return this._packet(0, 0, 100, false, null, false);
      }

      const lHip = lm[23], lKnee = lm[25], lAnkle = lm[27], lSh = lm[11];
      const rHip = lm[24], rKnee = lm[26], rAnkle = lm[28], rSh = lm[12];

      const lVis = (lHip && lKnee && lAnkle) ? (lHip.vis + lKnee.vis + lAnkle.vis) / 3 : 0;
      const rVis = (rHip && rKnee && rAnkle) ? (rHip.vis + rKnee.vis + rAnkle.vis) / 3 : 0;

      if (lVis < cfg.vis_min && rVis < cfg.vis_min) {
        this.technique.breakFootTrack();
        this.technique.previousDepth = null;
        if (this.state !== 'READY') this.technique.gap(nowSec,'joints');
        this.prevFilteredKnee = null;
        if (this.state !== 'READY' && this.lastValidPoseTime > 0 && (nowSec - this.lastValidPoseTime) >= cfg.lost_person_timeout_sec) {
          this._abortActiveRep(
            isCalibrating
              ? 'Đang hiệu chuẩn: Lùi lại 1.8m để thấy toàn thân...'
              : 'Vui lòng lùi lại để camera thấy rõ hông, đầu gối và cổ chân.',
            isCalibrating ? 'CALIBRATING' : 'VISIBILITY_WARN'
          );
        } else {
          this.feedback = isCalibrating
            ? 'Đang hiệu chuẩn: Lùi lại 1.8m để thấy toàn thân...'
            : 'Vui lòng lùi lại để camera thấy rõ hông, đầu gối và cổ chân.';
          this.feedbackCode = isCalibrating ? 'CALIBRATING' : 'VISIBILITY_WARN';
        }
        return this._packet(0, 0, 100, false, null, true);
      }

      if (this.lastValidPoseTime > 0 && nowSec-this.lastValidPoseTime >= cfg.lost_person_timeout_sec) {
        this.interruptTracking();
      }
      const dtSec = this.lastValidPoseTime > 0 ? (nowSec - this.lastValidPoseTime) : null;
      this.lastValidPoseTime = nowSec;

      // Scale-Invariant Isotropic Anthropometric Proportions (1:1 synced with Python)
      const midSh = KinematicsMath.midpoint(lSh, rSh);
      const midHip = KinematicsMath.midpoint(lHip, rHip);
      const torsoLen = (midSh && midHip) ? Math.max(0.08, KinematicsMath.distance2D(midSh, midHip)) : 0.25;
      if (this.state === 'READY' && (!this.hasStandingBaseline ||
          (this.prevFilteredKnee ?? 180) >= cfg.baseline_knee_min)) {
        this._updateView(this._estimateView(lm, torsoLen));
      }

      // Smooth Softmax Bilateral Joint Angle Fusion + Angular Slew-Rate Guard (View-Adaptive 2D/3D)
      let lKA = (lHip && lKnee && lAnkle) ? KinematicsMath.angle2D(lHip, lKnee, lAnkle) : 180.0;
      let rKA = (rHip && rKnee && rAnkle) ? KinematicsMath.angle2D(rHip, rKnee, rAnkle) : 180.0;
      let angleLeftVis = lVis;
      let angleRightVis = rVis;
      this.depthSource = 'image_2d';
      const wantWorld3D = this.state !== 'READY' ? this.repDepthSource === 'world_3d' : (
        this.depthMode === 'world_3d' ||
        (this.depthMode === 'auto' && (this.detectedView === 'front' || this.detectedView === 'diagonal'))
      );
      if (wantWorld3D) {
        const leftWorld = this._worldKneeAngle(lm, [23, 25, 27]);
        const rightWorld = this._worldKneeAngle(lm, [24, 26, 28]);
        if (leftWorld !== null || rightWorld !== null) {
          this.depthSource = 'world_3d';
          lKA = leftWorld ?? 0.0;
          rKA = rightWorld ?? 0.0;
          angleLeftVis = leftWorld !== null ? lVis : 0.0;
          angleRightVis = rightWorld !== null ? rVis : 0.0;
        }
      }

      if (this.state !== 'READY' && this.repDepthSource === 'world_3d' && this.depthSource !== 'world_3d') {
        this.depthSource = this.repDepthSource;
        if (nowSec - this.lastWorldTime >= cfg.lost_person_timeout_sec) {
          this.interruptTracking();
          this.depthViewLimited = true;
          this.feedback = 'Mất đo 3D. Đứng thẳng để bắt đầu lại.';
          this.feedbackCode = 'VISIBILITY_WARN';
          return this._packet(0,0,100,false,null,true);
        }
        this.depthViewLimited = true;
        this.technique.previousDepth = null;
        if (this.state !== 'UP' || (this.prevFilteredKnee ?? 0) < cfg.min_attempt_angle) this.technique.gap(nowSec,'world');
        this.technique.breakFootTrack();
        this.feedback = 'Đang chờ dữ liệu 3D.';
        this.feedbackCode = 'VISIBILITY_WARN';
        return this._packet(this.prevFilteredKnee ?? 0,0,100,false,null,true);
      }
      if (this.depthSource === 'world_3d') this.lastWorldTime = nowSec;
      const fusedKnee = KinematicsMath.fuseBilateralAngle(
        lKA, rKA, angleLeftVis, angleRightVis,
        cfg.vis_bilateral_thresh, cfg.min_valid_angle, cfg.single_side_symmetry,
        this.prevFilteredKnee
      );
      const kneeAngle = KinematicsMath.applySlewRateGuard(fusedKnee.angle, this.prevFilteredKnee, dtSec);
      this.prevFilteredKnee = kneeAngle;
      const symmetryScore = fusedKnee.symmetry;

      // Visibility-prioritized torso inclination (1:1 synced with Python)
      const lTA = (lSh && lHip) ? KinematicsMath.verticalInclination(lSh, lHip) : 0.0;
      const rTA = (rSh && rHip) ? KinematicsMath.verticalInclination(rSh, rHip) : 0.0;
      let torsoAngle = 0.0;
      if (lVis >= cfg.vis_bilateral_thresh && rVis >= cfg.vis_bilateral_thresh && lSh && lHip && rSh && rHip) {
        torsoAngle = Math.abs(lVis - rVis) > 0.15 ? (lVis >= rVis ? lTA : rTA) : (lTA + rTA) * 0.5;
      } else if (lVis >= rVis && lSh && lHip) {
        torsoAngle = lTA;
      } else if (rSh && rHip) {
        torsoAngle = rTA;
      }

      if (isCalibrating) {
        this.state = 'READY';
        this.minDepthAngle = 180.0;
        this.feedback = 'Đang hiệu chuẩn khung xương... Giữ tư thế đứng thẳng.';
        this.feedbackCode = 'CALIBRATING';
        return this._packet(kneeAngle, torsoAngle, symmetryScore, false, null, true);
      }

      let avgHipMy, avgKneeMy, avgAnkleMy;
      if (lVis > cfg.vis_min && rVis > cfg.vis_min && lHip && rHip && lKnee && rKnee && lAnkle && rAnkle) {
        avgHipMy = (lHip.my + rHip.my) * 0.5;
        avgKneeMy = (lKnee.my + rKnee.my) * 0.5;
        avgAnkleMy = (lAnkle.my + rAnkle.my) * 0.5;
      } else if (lVis >= rVis && lHip && lKnee && lAnkle) {
        avgHipMy = lHip.my; avgKneeMy = lKnee.my; avgAnkleMy = lAnkle.my;
      } else {
        avgHipMy = rHip.my; avgKneeMy = rKnee.my; avgAnkleMy = rAnkle.my;
      }

      const thighToTorsoRatio = (avgKneeMy - avgHipMy) / torsoLen;
      const ankleBelowKnee = avgAnkleMy > (avgKneeMy + cfg.ankle_below_knee_torso_factor * torsoLen);

      // Match SquatEvaluator: only evaluate valgus with an oblique 3D view.
      this.depthViewLimited = false;
      const hasKneeValgus = this.detectedView === 'diagonal' && this.depthSource === 'world_3d' &&
          kneeAngle < cfg.valgus_knee_max_angle && this._diagonalValgus(lm);

      let repJustCompleted = false;
      let lastRepDetail = null;

      // Prone / Floor-Transition Anti-Cheat (rejects lying down into plank during Squat mode)
      if (torsoAngle > cfg.prone_abort_torso_angle || (!ankleBelowKnee && thighToTorsoRatio < 0.25)) {
        this._abortActiveRep('Vui lòng đứng thẳng người trước camera để tập Squat.', 'READY');
        this.hasStandingBaseline = false;
        this.feedback = 'Vui lòng đứng thẳng người trước camera để tập Squat.';
        this.feedbackCode = 'READY';
        this.isFormCorrect = true;
        return this._packet(kneeAngle, torsoAngle, symmetryScore, false, null, true);
      }

      // Sitting / Chair Anti-Cheat Gating before standing baseline
      if (this.state === 'READY' && !this.hasStandingBaseline) {
        if ((thighToTorsoRatio < cfg.chair_thigh_ratio_max && kneeAngle < cfg.down_enter_angle) || !ankleBelowKnee) {
          this.feedback = 'Đứng thẳng người hoàn toàn trước camera để bắt đầu Squat.';
          this.feedbackCode = 'READY';
          this.isFormCorrect = true;
          return this._packet(kneeAngle, torsoAngle, symmetryScore, false, null, true);
        }
      }

      // FSM Timeout Guard (5.0s)
      if (this.state !== 'READY' && this.repStartTime > 0 && (nowSec - this.repStartTime) >= cfg.fsm_timeout_sec) {
        this._abortActiveRep('Tư thế sẵn sàng. Quay ngang để đo độ sâu.', 'READY');
        return this._packet(kneeAngle, torsoAngle, symmetryScore, false, null, true);
      }

      // 5-State Hysteresis FSM (1:1 synced with Python SquatEvaluator)
      const front = this.detectedView === 'front';
      const sample = this.technique.sample([
        [lSh, lHip, lKnee, lAnkle, lm[29], lm[31]],
        [rSh, rHip, rKnee, rAnkle, lm[30], lm[32]]
      ], front);
      sample.issue = front ? 'world' : 'joints';
      const diagonal3D = this.detectedView === 'diagonal' && this.depthSource === 'world_3d';
      if ((front || diagonal3D) && this.depthSource === 'world_3d') {
        const projected = sample.body;
        sample.body = this.technique.frontalBody(lm);
        sample.issue = this.technique.sampleIssue;
        if (diagonal3D && projected && sample.body && projected.offset*sample.body.offset < 0 &&
            Math.min(Math.abs(projected.offset),Math.abs(sample.body.offset)) > cfg.depth_consistency_ratio) {
          sample.body = null;
          sample.issue = 'projection';
        }
      }
      this.depthViewLimited = (front || diagonal3D) && !sample.body;
      if (this.state !== 'READY') this.technique.observe(nowSec, kneeAngle, sample);
      if (this.state === 'READY') {
        if (
          kneeAngle >= cfg.baseline_knee_min &&
          thighToTorsoRatio >= cfg.baseline_thigh_ratio_min &&
          torsoAngle <= cfg.baseline_torso_max &&
          ankleBelowKnee
        ) {
          this.hasStandingBaseline = true;
          this.technique.calibrate(kneeAngle, sample);
          this.lastStandingTime = nowSec;
          this.feedback = front && sample.body ? 'Đã nhận diện chính diện. Đang đo độ sâu 3D.' : 'Tư thế sẵn sàng.';
          this.feedbackCode = 'READY';
          this.isFormCorrect = true;
        } else if (kneeAngle < cfg.down_enter_angle) {
          if (!this.hasStandingBaseline) {
            this.feedback = 'Hãy đứng thẳng người trước để khóa chuẩn tư thế Squat.';
            this.feedbackCode = 'READY';
            this.isFormCorrect = true;
          } else if ((nowSec - this.lastRepTime) >= cfg.rep_cooldown_sec) {
            this.state = 'DOWN';
            this.repDepthSource = this.depthSource;
            this.repDepthUncertain = false;
            this.technique.clearRep();
            this.technique.observe(nowSec, kneeAngle, sample);
            this.repStartTime = this.lastStandingTime > this.lastRepTime && nowSec - this.lastStandingTime <= .25
              ? this.lastStandingTime : nowSec;
            this.bottomTime = nowSec;
            this.minDepthAngle = kneeAngle;
            this.bottomSymmetry = symmetryScore;
            this.maxTorsoAngle = torsoAngle;
            this.downFrames = 1;
            this.postureErrorFrames = torsoAngle > cfg.torso_lean_max ? 1 : 0;
            this.valgusFrames = hasKneeValgus ? 1 : 0;
            this.upFrames = this.upValgus = this.upLean = 0;
            this.currentErrors = [];
            this.isFormCorrect = torsoAngle <= cfg.torso_lean_max && !hasKneeValgus;
            this.feedback = 'Đang hạ trọng tâm... Giữ ngực mở, lưng thẳng.';
            this.feedbackCode = 'DESCENDING';
          }
        }
      } else if (this.state === 'DOWN') {
        this.repDepthUncertain ||= this.depthSource !== this.repDepthSource;
        this.downFrames++;
        if (kneeAngle < this.minDepthAngle) {
          this.minDepthAngle = kneeAngle;
          this.bottomSymmetry = symmetryScore;
          this.bottomTime = nowSec;
        }
        if (torsoAngle > this.maxTorsoAngle) this.maxTorsoAngle = torsoAngle;

        if (torsoAngle > cfg.torso_lean_max) {
          this.postureErrorFrames++;
          this.isFormCorrect = false;
          this.feedback = 'Lưng nghiêng quá mức! Mở ngực và siết cơ bụng.';
          this.feedbackCode = 'FORM_WARN';
        }
        if (hasKneeValgus) {
          this.valgusFrames++;
          this.isFormCorrect = false;
          if (torsoAngle <= cfg.torso_lean_max) {
            this.feedback = 'Mở rộng đầu gối theo hướng mũi chân (tránh chụm gối)!';
            this.feedbackCode = 'FORM_WARN';
          }
        }

        if (this.technique.depthConfirmed && !this.repDepthUncertain && this.minDepthAngle >= cfg.min_valid_angle) {
          this.state = 'BOTTOM';
          if (torsoAngle <= cfg.torso_lean_max && !hasKneeValgus) {
            this.isFormCorrect = true;
            this.feedback = 'Đủ độ sâu.';
            this.feedbackCode = 'GOOD_DEPTH';
          }
        } else if (kneeAngle > this.minDepthAngle + cfg.down_to_up_delta && kneeAngle > cfg.down_to_up_min_angle) {
          this.state = 'UP';
          this.feedback = 'Đang đẩy người lên...';
          this.feedbackCode = 'ASCENDING';
        }
      } else if (this.state === 'BOTTOM') {
        this.repDepthUncertain ||= this.depthSource !== this.repDepthSource;
        this.downFrames++;
        if (kneeAngle < this.minDepthAngle) {
          this.minDepthAngle = kneeAngle;
          this.bottomSymmetry = symmetryScore;
          this.bottomTime = nowSec;
        }
        if (torsoAngle > this.maxTorsoAngle) this.maxTorsoAngle = torsoAngle;
        if (torsoAngle > cfg.torso_lean_max) this.postureErrorFrames++;
        if (hasKneeValgus) this.valgusFrames++;

        if (kneeAngle > Math.max(cfg.bottom_to_up_min_angle, this.minDepthAngle + cfg.bottom_to_up_delta)) {
          this.state = 'UP';
          this.feedback = 'Đang đẩy người lên... Duỗi thẳng hông và gối.';
          this.feedbackCode = 'ASCENDING';
        }
      } else if (this.state === 'UP') {
        this.repDepthUncertain ||= this.depthSource !== this.repDepthSource;
        if (kneeAngle < this.minDepthAngle) {
          this.minDepthAngle = kneeAngle;
          this.bottomSymmetry = symmetryScore;
        }

        this.upFrames++;
        if (hasKneeValgus) this.upValgus++;
        if (torsoAngle > cfg.torso_lean_max) this.upLean++;
        this.maxTorsoAngle = Math.max(this.maxTorsoAngle,torsoAngle);
        const base = this.technique.standing;
        const extended = kneeAngle >= Math.max(cfg.lockout_angle, base ? base[0]-cfg.standing_knee_tolerance_deg : cfg.baseline_knee_min)
          && (!base || sample.body?.hipAngle == null || sample.body.hipAngle >= base[1]-cfg.standing_hip_tolerance_deg);
        if (extended) {
          const duration = nowSec - this.repStartTime;
          if (duration >= cfg.min_rep_duration_sec && this.minDepthAngle < cfg.min_attempt_angle) {
            this.lastRepTime = nowSec;
            const postureRatio = this.downFrames > 0 ? (this.postureErrorFrames / this.downFrames) : 0;
            const valgusRatio = this.downFrames > 0 ? (this.valgusFrames / this.downFrames) : 0;
            const unnaturalDepth = this.minDepthAngle < cfg.min_valid_angle;
            const postureFailed = postureRatio > cfg.torso_fail_ratio || this.upLean/this.upFrames > cfg.torso_fail_ratio;
            const valgusFailed = valgusRatio > cfg.valgus_fail_ratio || this.upValgus/this.upFrames > cfg.valgus_fail_ratio;
            const repNum = this.repDetails.length + 1;
            const technique = this.technique.detail(this.repStartTime, nowSec, kneeAngle, sample);
            technique.depth_method = front ? 'front_3d' : diagonal3D ? 'diagonal_3d' : 'image_2d';

            const shallowDepth = technique.depth_check === 'above';
            const depthScore = shallowDepth ? 0 : 100;
            const spineScore = Math.max(25.0, 100.0 - Math.max(0.0, this.maxTorsoAngle - 28.0) * 2.0);
            const repQuality = Math.round((0.50 * depthScore + 0.35 * spineScore + 0.15 * this.bottomSymmetry) * 10) / 10;

            if (unnaturalDepth || this.repDepthUncertain || (technique.depth_check === 'unassessed' && !valgusFailed && !postureFailed && technique.heel_check !== 'heel_rise')) {
              this.unassessedReps++;
              this.isFormCorrect = false;
              this.feedback = unnaturalDepth ? 'Góc gối bất thường. Kiểm tra xem chân có bị che không.'
                : this.repDepthUncertain ? 'Nguồn đo góc gối đã đổi giữa 2D và 3D trong lần này.'
                : technique.depth_gap_reason ? DEPTH_MESSAGES[technique.depth_gap_reason]
                : !technique.depth_samples ? (front ? 'Thiếu dữ liệu 3D nhất quán giữa hai chân. Thử quay ngang.' : 'Không có khung hình đủ rõ hông, gối và cổ chân.')
                : 'Chưa đủ mẫu ổn định ở đáy.';
              this.feedbackCode = 'REP_UNASSESSED';
              lastRepDetail = {
                rep_num: repNum, result: 'UNASSESSED',
                error_code: unnaturalDepth ? 'OCCLUSION' : 'DEPTH_UNCERTAIN',
                depth_issue: unnaturalDepth ? 'occlusion' : this.repDepthUncertain ? 'source'
                  : technique.depth_gap_reason || (!technique.depth_samples ? (front ? 'front' : 'legs') : 'brief'),
                reason: this.feedback, minAngle: Math.round(this.minDepthAngle * 10) / 10,
                durationSec: Math.round(duration * 100) / 100, time_stamp: Math.round(nowSec * 100) / 100
              };
            } else if (shallowDepth) {
              this.invalidRepsCount++;
              this.isFormCorrect = false;
              this.feedback = 'Chưa đủ độ sâu. Hông vẫn cao hơn gối.';
              this.feedbackCode = 'FORM_WARN';
              lastRepDetail = {
                rep_num: repNum, result: 'FAIL', error_code: 'SHALLOW_DEPTH',
                reason: this.feedback, minAngle: Math.round(this.minDepthAngle * 10) / 10,
                quality: repQuality, durationSec: Math.round(duration * 100) / 100, time_stamp: Math.round(nowSec * 100) / 100
              };
            } else if (postureFailed) {
              this.invalidRepsCount++;
              this.isFormCorrect = false;
              this.feedback = `Thân nghiêng quá mức (${this.maxTorsoAngle.toFixed(0)}°). Kiểm soát thân khi hạ.`;
              this.feedbackCode = 'FORM_WARN';
              lastRepDetail = {
                rep_num: repNum, result: 'FAIL', error_code: 'TORSO_LEAN',
                reason: 'Torso lean', minAngle: Math.round(this.minDepthAngle * 10) / 10,
                quality: repQuality, durationSec: Math.round(duration * 100) / 100, time_stamp: Math.round(nowSec * 100) / 100
              };
            } else if (valgusFailed) {
              this.invalidRepsCount++;
              this.isFormCorrect = false;
              this.feedback = 'Đầu gối chụm vào trong! Hãy đẩy gối hướng theo mũi chân.';
              this.feedbackCode = 'FORM_WARN';
              lastRepDetail = {
                rep_num: repNum, result: 'FAIL', error_code: 'KNEE_VALGUS',
                reason: 'Knee valgus', minAngle: Math.round(this.minDepthAngle * 10) / 10,
                quality: repQuality, durationSec: Math.round(duration * 100) / 100, time_stamp: Math.round(nowSec * 100) / 100
              };
            } else if (technique.heel_check === 'heel_rise') {
              this.invalidRepsCount++;
              this.isFormCorrect = false;
              this.feedback = `Gót chân nhấc (bàn chân nghiêng thêm ${technique.heel_max_change_deg.toFixed(1)}°). Giữ gót ổn định trên sàn.`;
              this.feedbackCode = 'FORM_WARN';
              lastRepDetail = {
                rep_num: repNum, result: 'FAIL', error_code: 'HEEL_RISE',
                reason: 'Sustained heel rise above standing reference', minAngle: Math.round(this.minDepthAngle * 10) / 10,
                quality: repQuality, durationSec: Math.round(duration * 100) / 100, time_stamp: Math.round(nowSec * 100) / 100
              };
            } else {
              this.repsCount++;
              this.isFormCorrect = true;
              this.repQualityScores.push(repQuality);
              this.feedback = `Lần ${this.repsCount} đạt. Đủ độ sâu.`;
              this.feedbackCode = 'REP_VALID';
              lastRepDetail = {
                rep_num: repNum, result: 'PASS', error_code: 'NONE',
                minAngle: Math.round(this.minDepthAngle * 10) / 10,
                maxTorso: Math.round(this.maxTorsoAngle * 10) / 10,
                durationSec: Math.round(duration * 100) / 100,
                time_stamp: Math.round(nowSec * 100) / 100,
                quality: repQuality
              };
            }
            if (technique.depth_check === 'unassessed' || lastRepDetail.result !== 'PASS') delete lastRepDetail.quality;
            lastRepDetail.technique = technique;
            lastRepDetail.min_knee_angle = Math.round(this.minDepthAngle * 10) / 10;
            lastRepDetail.max_torso_angle = Math.round(this.maxTorsoAngle * 10) / 10;
            lastRepDetail.feedback = this.feedback;
            this.repDetails.push(lastRepDetail);
            repJustCompleted = true;
            this._updateOverallFormScore();
          }

          this.state = 'READY';
          this.minDepthAngle = 180.0;
          this.maxTorsoAngle = 0.0;
          this.downFrames = 0;
          this.postureErrorFrames = 0;
          this.valgusFrames = 0;
        }
      }

      const packet = this._packet(kneeAngle, torsoAngle, symmetryScore, repJustCompleted, lastRepDetail, true);
      if (['DOWN', 'BOTTOM', 'UP'].includes(this.state)) {
        packet.live_error = torsoAngle > cfg.torso_lean_max ? 'TORSO_LEAN' : hasKneeValgus ? 'KNEE_VALGUS' : null;
      }
      return packet;
    }

    _updateOverallFormScore() {
      const total = this.repsCount + this.invalidRepsCount;
      if (total === 0) {
        this.formScore = 100.0;
        return;
      }
      const accuracyRatio = (this.repsCount / total) * 100.0;
      if (this.repQualityScores.length > 0) {
        const avgQ = this.repQualityScores.reduce((a, b) => a + b, 0) / this.repQualityScores.length;
        this.formScore = Math.round((0.65 * accuracyRatio + 0.35 * avgQ) * 10) / 10;
      } else {
        this.formScore = Math.round(accuracyRatio * 10) / 10;
      }
    }

    _packet(primaryAngle, torsoAngle, symmetryScore, repJustCompleted, lastRepDetail, hasPerson = true) {
      const pAngle = Math.round(primaryAngle * 10) / 10;
      const isValidDepth = hasPerson && !this.depthViewLimited && this.state === 'BOTTOM' && this.technique.depthConfirmed && !this.repDepthUncertain;
      const adviseView = hasPerson && primaryAngle > 0 && this.depthViewLimited && this.hasStandingBaseline && this.feedbackCode === 'READY';
      return {
        exercise: 'squat',
        detected_view: this.detectedView,
        depth_source: this.depthSource,
        depth_mode: this.depthMode,
        active_valid_depth_max: null,
        depth_criterion: 'hip_at_or_below_knee',
        depth_view_limited: hasPerson && primaryAngle > 0 && this.depthViewLimited,
        exercise_meta: this.meta,
        has_person: hasPerson,
        state: this.state,
        reps_count: this.repsCount,
        invalid_reps_count: this.invalidRepsCount,
        unassessed_reps: this.unassessedReps,
        form_score: this.repsCount + this.invalidRepsCount ? this.formScore : null,
        is_form_correct: this.isFormCorrect,
        is_valid_depth: isValidDepth && !this.depthViewLimited,
        primary_angle: Math.round(pAngle),
        torso_angle: Math.round(torsoAngle * 10) / 10,
        symmetry_score: Math.round(symmetryScore),
        calories: Math.round(this.repsCount * this.meta.caloriesPerRep * 100) / 100,
        feedback: adviseView ? 'Chưa đủ dữ liệu 3D. Giữ cả hai chân trong khung hoặc quay ngang.' : this.feedback,
        feedback_code: adviseView ? 'SQUAT_VIEW_LIMITED' : this.feedbackCode,
        rep_just_completed: repJustCompleted,
        last_rep_detail: lastRepDetail
      };
    }
  }

  class PushupBiomechanicsEvaluator {
    constructor() {
      this.cfg = BIOMECHANICS_CONFIG.pushup;
      this.meta = {
        id: 'pushup',
        stepIndex: 2,
        totalSteps: 2,
        name: 'Hít Đất Chuẩn',
        nameKey: 'studio_exercise_name',
        criteria: `Góc khuỷu ≤ ${this.cfg.valid_depth_max}° · Trục plank ≥ ${this.cfg.plank_body_min_angle}° · Hai tay cố định sàn`,
        criteriaKey: 'studio_exercise_criteria',
        primaryJointLabel: 'Góc khuỷu tay (Trái / Phải)',
        secondaryJointLabel: 'Trục thẳng cơ thể Vai–Hông–Chân',
        badgePrimary: 'GÓC KHUỶU:',
        badgeSecondary: 'TRỤC PLANK:',
        defaultTarget: 12,
        validDepthMin: this.cfg.valid_depth_min,
        validDepthMax: this.cfg.valid_depth_max,
        lockoutAngle: this.cfg.lockout_angle,
        caloriesPerRep: this.cfg.calories_per_rep
      };
      this.reset();
    }

    reset() {
      this.state = 'READY';
      this.repsCount = 0;
      this.invalidRepsCount = 0;
      this.unassessedReps = 0;
      this.minDepthAngle = 180.0;
      this.minBodyAngle = 180.0;
      this._resetPostureWindow();
      this.baselineFrames = 0;
      this.hasPlankBaseline = false;
      this.formViewLimited = false;
      this.wristAnchorLeft = null;
      this.wristAnchorRight = null;
      this.frontWristSpan = 0;
      this.scaledDriftSample = null;
      this.repStartTime = 0;
      this.lastValidPoseTime = 0;
      this.prevFilteredElbow = null;
      this.lastRepTime = 0;
      this.isFormCorrect = true;
      this.formScore = 100.0;
      this.repQualityScores = [];
      this.repDetails = [];
      this.feedback = 'Vào tư thế Plank chống đẩy (hai tay cố định trên sàn) để bắt đầu.';
      this.feedbackCode = 'READY';
    }

    evaluate(lm, nowSec, isCalibrating = false) {
      const cfg = this.cfg;
      this.formViewLimited = false;

      if (!lm) {
        this.baselineFrames = 0;
        this.kneeSample = null;
        this.postureSample = null;
        this.scaledDriftSample = null;
        this.prevFilteredElbow = null;
        if (this.state !== 'READY' && this.lastValidPoseTime > 0 && (nowSec - this.lastValidPoseTime) >= cfg.lost_person_timeout_sec) {
          this._abortActiveRep();
          this.isFormCorrect = true;
        }
        this.feedback = 'Vui lòng đứng vào tầm nhìn camera.';
        this.feedbackCode = 'NO_PERSON';
        return this._packet(0, 175.0, 100, false, null, false);
      }

      lm = Object.fromEntries(Object.entries(lm).filter(([,p]) => p && p.inFrame !== false));
      const lSh = lm[11], lEl = lm[13], lWr = lm[15];
      const rSh = lm[12], rEl = lm[14], rWr = lm[16];
      const lHip = lm[23], rHip = lm[24];
      const lKnee = lm[25], rKnee = lm[26];
      const lAnkle = lm[27], rAnkle = lm[28];
      const nose = lm[0];

      const lVis = (lSh && lEl && lWr) ? (lSh.vis + lEl.vis + lWr.vis) / 3 : 0;
      const rVis = (rSh && rEl && rWr) ? (rSh.vis + rEl.vis + rWr.vis) / 3 : 0;

      // 1. Visibility Guard: Cancel any active rep immediately if arms leave frame
      if (lVis < cfg.vis_min && rVis < cfg.vis_min) {
        this.prevFilteredElbow = null;
        this._abortActiveRep();
        this.feedback = 'Vui lòng giữ cánh tay và bàn tay nằm trong khung hình camera.';
        this.feedbackCode = 'VISIBILITY_WARN';
        return this._packet(0, 175.0, 100, false, null, true);
      }

      const leftChain = lSh && lEl && lWr ? Math.min(lSh.vis, lEl.vis, lWr.vis) : 0;
      const rightChain = rSh && rEl && rWr ? Math.min(rSh.vis, rEl.vis, rWr.vis) : 0;
      if (Math.max(leftChain, rightChain) < cfg.arm_chain_vis_min) {
        this.prevFilteredElbow = null;
        this.baselineFrames = 0;
        this.kneeSample = null;
        this.postureSample = null;
        this.scaledDriftSample = null;
        if (nowSec - this.lastValidPoseTime >= cfg.arm_chain_max_gap_sec) {
          this._abortActiveRep();
          this.hasPlankBaseline = false;
        }
        this.feedback = 'Chưa đo được góc khuỷu. Đặt camera để thấy vai, khuỷu và cổ tay.';
        this.feedbackCode = 'VISIBILITY_WARN';
        return this._packet(0, 175.0, 100, false, null, true);
      }

      const elapsed = nowSec - this.lastValidPoseTime;
      if (elapsed > cfg.arm_chain_max_gap_sec) this.baselineFrames = 0;
      if (this.lastValidPoseTime > 0 && (elapsed <= 0 || elapsed >= cfg.lost_person_timeout_sec ||
          (this.state !== 'READY' && elapsed > cfg.arm_chain_max_gap_sec))) {
        this._abortActiveRep();
        this.hasPlankBaseline = false;
        this.prevFilteredElbow = null;
        this.lastValidPoseTime = 0;
      }
      const dtSec = this.lastValidPoseTime > 0 ? (nowSec - this.lastValidPoseTime) : null;
      this.lastValidPoseTime = nowSec;

      // 2. Smooth Softmax Bilateral Elbow Fusion + Angular Slew-Rate Guard
      const lA = (lSh && lEl && lWr) ? KinematicsMath.angle2D(lSh, lEl, lWr) : 180.0;
      const rA = (rSh && rEl && rWr) ? KinematicsMath.angle2D(rSh, rEl, rWr) : 180.0;
      const fusedElbow = KinematicsMath.fuseBilateralAngle(
        lA, rA,
        leftChain >= cfg.arm_chain_vis_min ? lVis : 0,
        rightChain >= cfg.arm_chain_vis_min ? rVis : 0,
        cfg.vis_bilateral_thresh, cfg.min_valid_angle, cfg.single_side_symmetry,
        this.prevFilteredElbow
      );
      const liveElbow = KinematicsMath.applySlewRateGuard(fusedElbow.angle, this.prevFilteredElbow, dtSec);
      this.prevFilteredElbow = liveElbow;
      const symmetryScore = fusedElbow.symmetry;

      // A knee cannot substitute for the ankle in plank alignment.
      const pVis = cfg.plank_chain_vis_min;
      const lLower = lAnkle, rLower = rAnkle;
      const lPlankOk = [lSh,lHip,lAnkle].every(p => p && p.vis >= pVis);
      const rPlankOk = [rSh,rHip,rAnkle].every(p => p && p.vis >= pVis);
      let bodyAngle = 175.0;
      let hasFullPlankChain = false;
      let ankleChainVisible = false;
      if (lVis >= rVis && lPlankOk) {
        bodyAngle = KinematicsMath.angle2D(lSh, lHip, lLower);
        hasFullPlankChain = true;
        ankleChainVisible = lLower === lAnkle && lSh.vis >= pVis;
      } else if (rPlankOk) {
        bodyAngle = KinematicsMath.angle2D(rSh, rHip, rLower);
        hasFullPlankChain = true;
        ankleChainVisible = rLower === rAnkle && rSh.vis >= pVis;
      } else if (lPlankOk) {
        bodyAngle = KinematicsMath.angle2D(lSh, lHip, lLower);
        hasFullPlankChain = true;
        ankleChainVisible = lLower === lAnkle && lSh.vis >= pVis;
      }

      if (isCalibrating) {
        this._abortActiveRep();
        this.feedback = 'Đang hiệu chuẩn khung xương... Vào tư thế Plank thẳng người.';
        this.feedbackCode = 'CALIBRATING';
        return this._packet(liveElbow, bodyAngle, symmetryScore, false, null, true);
      }

      // 3. Scale-Invariant Viewpoint & Anti-Cheat Sitting/Standing Rejection (1:1 synced with Python)
      const midSh = KinematicsMath.midpoint(lSh, rSh);
      const midHip = KinematicsMath.midpoint(lHip, rHip);
      const hasHips = Boolean((lHip && lHip.vis >= 0.25) || (rHip && rHip.vis >= 0.25));

      const shSpan = (lSh && rSh) ? KinematicsMath.distance2D(lSh, rSh) : 0.2;
      const torsoLen = (midSh && midHip && hasHips) ? Math.max(0.08, KinematicsMath.distance2D(midSh, midHip)) : 0.30;
      const isFrontView = (shSpan > torsoLen * cfg.front_view_sh_factor) && (lVis >= cfg.vis_min && rVis >= cfg.vis_min);
      this.formViewLimited = isFrontView || !ankleChainVisible;

      let isSittingOrUpright = false;
      if (hasHips && midSh && midHip) {
        const torsoInclination = KinematicsMath.verticalInclination(midSh, midHip);
        if (!isFrontView && torsoInclination < cfg.upright_torso_min_deg) {
          isSittingOrUpright = true;
        } else if (isFrontView) {
          const lWrRaised = Boolean(lWr && lWr.vis > 0.20 && lWr.ny < midSh.ny - 0.03);
          const rWrRaised = Boolean(rWr && rWr.vis > 0.20 && rWr.ny < midSh.ny - 0.03);
          const wristsAboveHips = Boolean((lWr && lWr.ny < midHip.ny - 0.02) || (rWr && rWr.ny < midHip.ny - 0.02));
          const uprightTallTorso = (midHip.ny - midSh.ny) > 0.24 && torsoInclination < 28.0 && wristsAboveHips;
          if (lWrRaised || rWrRaised || uprightTallTorso) {
            isSittingOrUpright = true;
          }
        }
      } else if (midSh) {
        if (lVis < cfg.front_view_arm_vis_min || rVis < cfg.front_view_arm_vis_min) {
          isSittingOrUpright = true;
        }
        if (!this.hasPlankBaseline) {
          if ((lWr && lWr.ny < midSh.ny + 0.06) || (rWr && rWr.ny < midSh.ny + 0.06)) {
            isSittingOrUpright = true;
          }
          if (nose && nose.vis > 0.25 && (midSh.ny - nose.ny) > 0.09) {
            isSittingOrUpright = true;
          }
        } else {
          if ((lWr && lWr.ny < midSh.ny - 0.04) || (rWr && rWr.ny < midSh.ny - 0.04)) {
            isSittingOrUpright = true;
          }
        }
      }

      if (isSittingOrUpright) {
        this._abortActiveRep();
        this.hasPlankBaseline = false;
        this.feedback = 'Vào tư thế chống đẩy (nằm sấp song song mặt sàn) để bắt đầu.';
        this.feedbackCode = 'READY';
        this.isFormCorrect = true;
        return this._packet(liveElbow, bodyAngle, symmetryScore, false, null, true);
      }

      if (isFrontView && (lVis < cfg.front_view_arm_vis_min || rVis < cfg.front_view_arm_vis_min)) {
        this._abortActiveRep();
        this.feedback = 'Vui lòng giữ cả hai tay trong khung hình camera.';
        this.feedbackCode = 'VISIBILITY_WARN';
        return this._packet(liveElbow, bodyAngle, symmetryScore, false, null, true);
      }

      // 4. Wrist Floor-Anchor Anti-Cheat
      if (this.state !== 'READY' || (this.hasPlankBaseline && liveElbow < cfg.down_enter_angle)) {
        const legs = [[lHip,lKnee,lAnkle],[rHip,rKnee,rAnkle]]
          .filter(chain => chain.every(p => p && p.vis >= .55))
          .sort((a,b) => Math.min(...b.map(p => p.vis)) - Math.min(...a.map(p => p.vis)));
        if (!this.formViewLimited && legs.length && KinematicsMath.angle2D(...legs[0]) < 145) {
          const prev = this.kneeSample;
          const start = prev && nowSec > prev.t && nowSec-prev.t <= cfg.posture_max_sample_gap_sec ? prev.start : nowSec;
          this.kneeSample = {start, t:nowSec};
          this.kneeFlexion ||= nowSec-start >= .24;
        } else this.kneeSample = null;
        let wristMovedExcessively = false;
        let scaledDrift = 0;
        for (const [anchor, wrist] of [[this.wristAnchorLeft, lWr], [this.wristAnchorRight, rWr]]) {
          if (!anchor || !wrist || wrist.vis < cfg.wrist_point_vis_min) continue;
          if (Math.hypot(wrist.mx - anchor.mx, wrist.my - anchor.my) > cfg.wrist_drift_max) wristMovedExcessively = true;
          if (this.frontWristSpan > 0) {
            const metricDrift = Math.hypot(wrist.mx - anchor.mx, wrist.my - anchor.my);
            scaledDrift = Math.max(scaledDrift, metricDrift / this.frontWristSpan);
          }
        }
        if (this._sustainedWristDrift(nowSec, scaledDrift)) wristMovedExcessively = true;
        if (wristMovedExcessively) {
          this._abortActiveRep();
          this.hasPlankBaseline = false;
          this.feedback = 'Hai bàn tay cần cố định trên mặt sàn khi thực hiện Hít đất.';
          this.feedbackCode = 'WRIST_MOVED';
          this.isFormCorrect = false;
          return this._packet(liveElbow, bodyAngle, symmetryScore, false, null, true);
        }
      }

      const elbowAngle = liveElbow;

      // A folded torso while setting up is not a starting plank.
      if (this.state === 'READY' && !isFrontView && hasFullPlankChain &&
          bodyAngle < cfg.plank_body_min_angle) {
        this.hasPlankBaseline = false;
      }
      if (!this.hasPlankBaseline) {
        const ready = elbowAngle >= cfg.baseline_elbow_min &&
          (isFrontView || !hasFullPlankChain || bodyAngle >= cfg.plank_body_min_angle);
        this.baselineFrames = ready ? this.baselineFrames + 1 : 0;
        if (this.baselineFrames >= 3) {
          this.baselineFrames = 0;
          this.hasPlankBaseline = true;
          this._captureWristAnchors(lWr, rWr);
          this.state = 'READY';
          this.feedback = 'Tư thế Plank đã khóa! Hạ ngực xuống để bắt đầu.';
          this.feedbackCode = 'READY';
        } else {
          this.state = 'READY';
          this.feedback = 'Duỗi thẳng tay vào tư thế Plank để bắt đầu Hít đất.';
          this.feedbackCode = 'READY';
          return this._packet(elbowAngle, bodyAngle, symmetryScore, false, null, true);
        }
      }

      // FSM Timeout Guard (5.0s)
      if (this.state !== 'READY' && this.repStartTime > 0 && (nowSec - this.repStartTime) >= cfg.fsm_timeout_sec) {
        this._abortActiveRep();
        this.isFormCorrect = true;
        this.feedback = 'Tư thế Plank sẵn sàng. Hạ người kiểm soát.';
        this.feedbackCode = 'READY';
        return this._packet(elbowAngle, bodyAngle, symmetryScore, false, null, true);
      }

      // 6. 5-State Hysteresis FSM for Push-up (1:1 synced with Python PushupEvaluator)
      let repJustCompleted = false;
      let lastRepDetail = null;

      if (this.state === 'READY') {
        if (elbowAngle >= cfg.lockout_angle) {
          this._captureWristAnchors(lWr, rWr);
          this.feedback = 'Tư thế Plank sẵn sàng. Hạ người kiểm soát.';
          this.feedbackCode = 'READY';
          this.isFormCorrect = true;
        } else if (elbowAngle < cfg.down_enter_angle && (nowSec - this.lastRepTime) >= cfg.rep_cooldown_sec) {
          this.state = 'DOWN';
          this.repStartTime = nowSec;
          this.minDepthAngle = elbowAngle;
          this.bottomSymmetry = symmetryScore;
          this.minBodyAngle = !isFrontView && hasFullPlankChain ? bodyAngle : 180.0;
          this._resetPostureWindow();
          const observedAngle = !isFrontView && hasFullPlankChain ? bodyAngle : null;
          this._observePosture(nowSec, observedAngle);
          const hasSag = observedAngle !== null && observedAngle < cfg.plank_body_min_angle;
          this.scaledDriftSample = null;
          this.frontWristSpan = isFrontView && lSh && rSh && lWr && rWr &&
            Math.min(lVis, rVis) >= cfg.wrist_anchor_vis_min ? shSpan : 0;
          this.feedback = 'Đang hạ ngực... Giữ trục lưng - hông thẳng.';
          this.feedbackCode = 'DESCENDING';
          this.isFormCorrect = !hasSag;
        }
      } else if (this.state === 'DOWN') {
        this._observePosture(nowSec, !isFrontView && hasFullPlankChain ? bodyAngle : null);
        if (elbowAngle < this.minDepthAngle) {
          this.minDepthAngle = elbowAngle;
          this.bottomSymmetry = symmetryScore;
        }
        if (!isFrontView && hasFullPlankChain && bodyAngle < this.minBodyAngle) this.minBodyAngle = bodyAngle;

        const hasSagging = !isFrontView && hasFullPlankChain && bodyAngle < cfg.plank_body_min_angle;
        if (hasSagging) {
          this.isFormCorrect = false;
          this.feedback = 'Tránh võng lưng hoặc nhô mông! Siết chặt cơ bụng.';
          this.feedbackCode = 'FORM_WARN';
        }

        if (this.minDepthAngle <= cfg.valid_depth_max && this.minDepthAngle >= cfg.valid_depth_min) {
          this.state = 'BOTTOM';
          if (!hasSagging && this.isFormCorrect) {
            this.feedback = 'Đã hạ ngực đủ sâu.';
            this.feedbackCode = 'GOOD_DEPTH';
            this.isFormCorrect = true;
          }
        } else if (elbowAngle > this.minDepthAngle + cfg.down_to_up_delta && elbowAngle > cfg.down_to_up_min_angle) {
          this.state = 'UP';
          this.feedback = 'Đang đẩy người lên...';
          this.feedbackCode = 'ASCENDING';
        }
      } else if (this.state === 'BOTTOM') {
        this._observePosture(nowSec, !isFrontView && hasFullPlankChain ? bodyAngle : null);
        if (elbowAngle < this.minDepthAngle) {
          this.minDepthAngle = elbowAngle;
          this.bottomSymmetry = symmetryScore;
        }
        if (!isFrontView && hasFullPlankChain && bodyAngle < this.minBodyAngle) this.minBodyAngle = bodyAngle;

        if (elbowAngle > Math.max(cfg.bottom_to_up_min_angle, this.minDepthAngle + cfg.bottom_to_up_delta)) {
          this.state = 'UP';
          this.feedback = 'Đang đẩy người lên... Khóa thẳng khuỷu tay.';
          this.feedbackCode = 'ASCENDING';
        }
      } else if (this.state === 'UP') {
        this.descent ??= [this.postureObservedSec,this.postureErrorSec,this.postureLastSec];
        this._observePosture(nowSec, this.formViewLimited ? null : bodyAngle);
        if (!this.formViewLimited) this.minBodyAngle = Math.min(this.minBodyAngle, bodyAngle);
        if (elbowAngle < this.minDepthAngle) {
          this.minDepthAngle = elbowAngle;
          this.bottomSymmetry = symmetryScore;
        }

        if (elbowAngle >= cfg.lockout_angle) {
          const duration = this.repStartTime > 0 ? (nowSec - this.repStartTime) : 0.5;
          if (
            this.minDepthAngle < cfg.min_attempt_angle &&
            (nowSec - this.lastRepTime) >= cfg.rep_cooldown_sec &&
            duration >= cfg.min_rep_duration_sec
          ) {
            this.lastRepTime = nowSec;
            const postureWindowSec = Math.max(0, this.postureLastSec - this.repStartTime);
            const postureAssessed = this.postureObservedSec > 0 &&
              this.postureObservedSec >= cfg.posture_min_coverage * postureWindowSec;
            const [obs,err,end] = this.descent;
            let worstRatio = postureAssessed ? this._postureRatio() : 0;
            for (const [covered,bad,duration] of [[obs,err,end-this.repStartTime],
              [this.postureObservedSec-obs,this.postureErrorSec-err,this.postureLastSec-end]]) {
              if (covered >= Math.max(.12,cfg.posture_min_coverage*duration)) worstRatio = Math.max(worstRatio,bad/covered);
            }
            const postureFailed = worstRatio > cfg.plank_fail_ratio;
            const unnaturalAngle = this.minDepthAngle < cfg.valid_depth_min;
            const shallowDepth = this.minDepthAngle > cfg.valid_depth_max;
            const repNum = this.repDetails.length + 1;

            const depthScore = shallowDepth
              ? Math.max(30.0, 100.0 - (this.minDepthAngle - cfg.target_depth_angle) * 2.4)
              : Math.min(100.0, 92.0 + Math.max(0.0, (cfg.target_depth_angle - this.minDepthAngle) * 0.4));
            const plankScore = postureAssessed
              ? Math.max(30.0, Math.min(100.0, 100.0 - Math.max(0.0, 165.0 - this.minBodyAngle) * 1.8))
              : 92.0;
            const repQuality = Math.round((0.55 * depthScore + 0.30 * plankScore + 0.15 * this.bottomSymmetry) * 10) / 10;

            if (unnaturalAngle || !(shallowDepth || postureFailed || this.kneeFlexion || postureAssessed)) {
              this.unassessedReps++;
              this.isFormCorrect = false;
              this.feedback = unnaturalAngle
                ? 'Góc khuỷu đo chưa ổn định. Giữ cánh tay trong khung hình.'
                : 'Chưa thấy đủ trục vai–hông–cổ chân. Hãy quay ngang.';
              this.feedbackCode = 'REP_UNASSESSED';
              lastRepDetail = {
                rep_num: repNum, result: 'UNASSESSED',
                error_code: unnaturalAngle ? 'UNNATURAL_ANGLE' : 'OCCLUSION',
                reason: this.feedback, minAngle: Math.round(this.minDepthAngle * 10) / 10,
                durationSec: Math.round(duration * 100) / 100, time_stamp: Math.round(nowSec * 100) / 100
              };
            } else if (shallowDepth) {
              this.invalidRepsCount++;
              this.isFormCorrect = false;
              this.feedback = `Chưa đủ độ sâu (${this.minDepthAngle.toFixed(0)}° > ${cfg.valid_depth_max}°). Hạ ngực thấp hơn!`;
              this.feedbackCode = 'FORM_WARN';
              lastRepDetail = {
                rep_num: repNum, result: 'FAIL', error_code: 'SHALLOW_DEPTH',
                reason: 'Shallow depth', minAngle: Math.round(this.minDepthAngle * 10) / 10,
                quality: repQuality, durationSec: Math.round(duration * 100) / 100, time_stamp: Math.round(nowSec * 100) / 100
              };
            } else if (postureFailed || this.kneeFlexion) {
              const kneeFailure = !postureFailed && this.kneeFlexion;
              this.invalidRepsCount++;
              this.isFormCorrect = false;
              this.feedback = kneeFailure ? 'Giữ gối duỗi khi hít đất.' : 'Võng lưng! Hãy siết cơ core giữ trục Vai - Hông - Chân thẳng hàng.';
              this.feedbackCode = 'FORM_WARN';
              lastRepDetail = {
                rep_num: repNum, result: 'FAIL', error_code: kneeFailure ? 'KNEE_FLEXION' : 'HIP_SAG',
                reason: kneeFailure ? 'Gập gối kéo dài' : 'Lệch trục thân', minAngle: Math.round(this.minDepthAngle * 10) / 10,
                quality: repQuality, durationSec: Math.round(duration * 100) / 100, time_stamp: Math.round(nowSec * 100) / 100
              };
            } else {
              this.repsCount++;
              this.isFormCorrect = true;
              this.repQualityScores.push(repQuality);
              this.feedback = `Rep ${this.repsCount} đạt ngưỡng của ứng dụng (góc khuỷu ${this.minDepthAngle.toFixed(0)}°).`;
              this.feedbackCode = 'REP_VALID';
              lastRepDetail = {
                rep_num: repNum, result: 'PASS', error_code: 'NONE',
                minAngle: Math.round(this.minDepthAngle * 10) / 10,
                minBodyAngle: Math.round(this.minBodyAngle * 10) / 10,
                durationSec: Math.round(duration * 100) / 100,
                time_stamp: Math.round(nowSec * 100) / 100,
                quality: repQuality
              };
            }
            if (lastRepDetail.result !== 'PASS') delete lastRepDetail.quality;
            lastRepDetail.posture_assessed = postureAssessed;
            lastRepDetail.min_elbow_angle = Math.round(this.minDepthAngle * 10) / 10;
            if (this.postureObservedSec > 0) {
              lastRepDetail.min_body_angle = Math.round(this.minBodyAngle * 10) / 10;
            }
            lastRepDetail.feedback = this.feedback;
            lastRepDetail.posture_error_ratio = Math.round(worstRatio * 10000) / 10000;
            lastRepDetail.posture_observed_sec = Math.round(this.postureObservedSec * 1000) / 1000;
            lastRepDetail.assessment_status = lastRepDetail.result === 'UNASSESSED' ? 'unassessed' : 'assessed';
            this.repDetails.push(lastRepDetail);
            repJustCompleted = true;
            this._updateOverallFormScore();
          }

          this.state = 'READY';
          this.minDepthAngle = 180.0;
          this.minBodyAngle = 180.0;
          this._resetPostureWindow();
          this._captureWristAnchors(lWr, rWr);
        }
      }

      const packet = this._packet(elbowAngle, bodyAngle, symmetryScore, repJustCompleted, lastRepDetail, true);
      if (this.state !== 'READY') {
        packet.live_error = this.kneeFlexion ? 'KNEE_FLEXION' :
          !this.formViewLimited && bodyAngle < cfg.plank_body_min_angle ? 'HIP_SAG' : null;
      }
      return packet;
    }

    _resetPostureWindow() {
      this.kneeSample = null;
      this.kneeFlexion = false;
      this.postureObservedSec = 0;
      this.descent = null;
      this.postureLastSec = 0;
      this.postureErrorSec = 0;
      this.postureSample = null;
    }

    _observePosture(timestamp, angle) {
      this.postureLastSec = timestamp;
      if (angle === null) {
        this.postureSample = null;
        return;
      }
      const offset = angle - this.cfg.plank_body_min_angle;
      const previous = this.postureSample;
      this.postureSample = [timestamp, offset];
      if (previous === null) return;
      const dt = timestamp - previous[0];
      if (dt <= 0 || dt > this.cfg.posture_max_sample_gap_sec) return;
      this.postureObservedSec += dt;
      const prevOffset = previous[1];
      if (prevOffset < 0 && offset < 0) {
        this.postureErrorSec += dt;
      } else if ((prevOffset < 0) !== (offset < 0)) {
        this.postureErrorSec += dt * Math.max(-prevOffset, -offset) / Math.abs(prevOffset - offset);
      }
    }

    _postureRatio() {
      return this.postureObservedSec ? this.postureErrorSec / this.postureObservedSec : 0;
    }

    _captureWristAnchors(lWr, rWr) {
      const visMin = this.cfg.wrist_point_vis_min;
      this.wristAnchorLeft = lWr && lWr.vis >= visMin ? lWr : null;
      this.wristAnchorRight = rWr && rWr.vis >= visMin ? rWr : null;
    }

    _sustainedWristDrift(now, ratio) {
      if (ratio <= this.cfg.front_wrist_drift_shoulder_ratio) {
        this.scaledDriftSample = null;
        return false;
      }
      const previous = this.scaledDriftSample;
      const start = previous && now > previous[1] && now - previous[1] <= this.cfg.posture_max_sample_gap_sec
        ? previous[0] : now;
      this.scaledDriftSample = [start, now];
      return now - start >= this.cfg.front_wrist_drift_hold_sec;
    }

    interruptTracking() {
      this._abortActiveRep();
      this.hasPlankBaseline = false;
      this.prevFilteredElbow = null;
      this.lastValidPoseTime = 0;
    }

    _abortActiveRep() {
      this.baselineFrames = 0;
      if (this.state !== 'READY') {
        this.state = 'READY';
        this.minDepthAngle = 180.0;
        this.minBodyAngle = 180.0;
        this._resetPostureWindow();
        this.repStartTime = 0;
      }
    }

    _updateOverallFormScore() {
      const total = this.repsCount + this.invalidRepsCount;
      if (total === 0) {
        this.formScore = 100.0;
        return;
      }
      const accuracyRatio = (this.repsCount / total) * 100.0;
      if (this.repQualityScores.length > 0) {
        const avgQ = this.repQualityScores.reduce((a, b) => a + b, 0) / this.repQualityScores.length;
        this.formScore = Math.round((0.65 * accuracyRatio + 0.35 * avgQ) * 10) / 10;
      } else {
        this.formScore = Math.round(accuracyRatio * 10) / 10;
      }
    }

    _packet(primaryAngle, torsoAngle, symmetryScore, repJustCompleted, lastRepDetail, hasPerson = true) {
      const pAngle = Math.round(primaryAngle * 10) / 10;
      const isValidDepth = hasPerson && pAngle >= this.meta.validDepthMin && pAngle <= this.meta.validDepthMax;
      return {
        exercise: 'pushup',
        exercise_meta: this.meta,
        has_person: hasPerson,
        form_view_limited: hasPerson && this.formViewLimited,
        state: this.state,
        reps_count: this.repsCount,
        invalid_reps_count: this.invalidRepsCount,
        unassessed_reps: this.unassessedReps,
        form_score: this.repsCount + this.invalidRepsCount ? this.formScore : null,
        is_form_correct: this.isFormCorrect,
        is_valid_depth: isValidDepth,
        primary_angle: Math.round(pAngle),
        torso_angle: Math.round(torsoAngle * 10) / 10,
        symmetry_score: Math.round(symmetryScore),
        calories: Math.round(this.repsCount * this.meta.caloriesPerRep * 100) / 100,
        feedback: this.feedback,
        feedback_code: this.feedbackCode,
        rep_just_completed: repJustCompleted,
        last_rep_detail: lastRepDetail
      };
    }
  }

  /* ------------------------------------------------------------------------
   * 5. OBJECT-FIT-SYNCED CANVAS SKELETON RENDERER
   *    Automatically aligns skeleton keypoints to <video> regardless of how
   *    any UI styles, crops (object-fit: cover/contain), or mirrors the stage!
   * ------------------------------------------------------------------------ */
  class SkeletonCanvasRenderer {

    clear(canvas) {
      this.lastDrawMs = null;
      if (!canvas) return;
      const ctx = canvas.getContext('2d');
      if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
    }

    render(canvas, video, landmarks, isFormCorrect = true, overlayMeta = null) {
      if (!canvas || !video) return;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;

      // Only retain pixels across brief detector gaps. Never score old landmarks.
      const now = performance.now();
      if (landmarks && Object.keys(landmarks).length) {
        this.lastDrawMs = now;
      } else if (overlayMeta?.targetLockStatus === 'searching' &&
                 this.lastDrawMs != null && now - this.lastDrawMs < 180) {
        return;
      } else {
        this.lastDrawMs = null;
      }

      // Auto-sync CSS object-fit & mirror transform from <video> so any UI CSS matches 1:1
      let isMirrored = false;
      if (global.getComputedStyle) {
        const vStyle = global.getComputedStyle(video);
        const cStyle = global.getComputedStyle(canvas);
        if (vStyle.objectFit && cStyle.objectFit !== vStyle.objectFit) {
          canvas.style.objectFit = vStyle.objectFit;
        }
        if (vStyle.transform && vStyle.transform !== 'none' && cStyle.transform === 'none') {
          canvas.style.transform = vStyle.transform;
        }
        const activeTransform = cStyle.transform && cStyle.transform !== 'none' ? cStyle.transform : vStyle.transform;
        if (activeTransform && (activeTransform.includes('matrix(-1') || activeTransform.includes('scaleX(-1'))) {
          isMirrored = true;
        }
      }

      const targetW = video.videoWidth || canvas.clientWidth || 1280;
      const targetH = video.videoHeight || canvas.clientHeight || 720;
      if (canvas.width !== targetW || canvas.height !== targetH) {
        canvas.width = targetW;
        canvas.height = targetH;
      }

      ctx.clearRect(0, 0, canvas.width, canvas.height);

      const w = canvas.width;
      const h = canvas.height;

      const drawHudBadges = () => {
        if (!overlayMeta) return;
        const ex = overlayMeta.exercise || 'squat';
        const viewMap = { side: 'Góc ngang', diagonal: 'Góc chéo', front: 'Chính diện' };
        const viewLabel = ex === 'squat'
          ? `${viewMap[overlayMeta.detectedView] || 'Góc ngang'} · ${overlayMeta.depthSource === 'world_3d' ? '3D' : '2D'}`
          : 'Push-up · 2D';
        const lockOk = overlayMeta.targetLockStatus === 'locked';
        const lockLabels = {
          locked: '● Đang theo dõi',
          rejected_jump: '● Đang nhận diện lại',
          partial: '● Chỉ thấy một phần cơ thể',
        };
        const lockLabel = lockLabels[overlayMeta.targetLockStatus] || '● Đứng vào khung hình';
        const lockColor = lockOk ? '#86efac' : '#fde047';

        ctx.save();
        if (isMirrored) {
          ctx.translate(w, 0);
          ctx.scale(-1, 1);
        }
        const fontSize = Math.max(13, Math.round(w / 72));
        ctx.font = `700 ${fontSize}px system-ui, -apple-system, Segoe UI, Roboto, sans-serif`;
        const padX = 12, pillH = fontSize + 14;
        const drawPill = (x, y, text, color) => {
          const tw = ctx.measureText(text).width;
          const pw = tw + padX * 2;
          ctx.fillStyle = 'rgba(15, 23, 42, 0.76)';
          ctx.strokeStyle = 'rgba(148, 163, 184, 0.35)';
          ctx.lineWidth = 1.2;
          ctx.beginPath();
          if (ctx.roundRect) ctx.roundRect(x, y, pw, pillH, 999);
          else ctx.rect(x, y, pw, pillH);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = color;
          ctx.textBaseline = 'middle';
          ctx.fillText(text, x + padX, y + pillH / 2);
          return x + pw + 10;
        };
        let nextX = 16;
        nextX = drawPill(nextX, 16, viewLabel, '#67e8f9');
        drawPill(nextX, 16, lockLabel, lockColor);
        ctx.restore();
      };

      if (!landmarks || Object.keys(landmarks).length === 0) {
        drawHudBadges();
        return;
      }

      const pts = {};
      for (const [id, raw] of Object.entries(landmarks)) {
        const vis = raw.vis ?? 1.0;
        if (vis < (Number(id) >= 29 ? BIOMECHANICS_CONFIG.squat.technique_visibility_min : .35)) continue;
        const x = raw.drawX ?? raw.nx ?? raw.x;
        const y = raw.drawY ?? raw.ny ?? raw.y;
        if (Number.isFinite(x) && Number.isFinite(y)) pts[id] = { x, y, vis };
      }

      const lineColor = overlayMeta?.assessmentLimited ? '#fbbf24' : (isFormCorrect ? '#b7f52b' : '#ff5b6e');

      ctx.save();
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.lineWidth = Math.max(3, Math.round(w / 280));
      ctx.strokeStyle = lineColor;
      ctx.shadowColor = lineColor;
      ctx.shadowBlur = 12;

      for (const [startId, endId] of POSE_CONNECTIONS) {
        if (pts[startId] && pts[endId]) {
          ctx.beginPath();
          ctx.moveTo(pts[startId].x * w, pts[startId].y * h);
          ctx.lineTo(pts[endId].x * w, pts[endId].y * h);
          ctx.stroke();
        }
      }

      const outerR = Math.max(5, Math.round(w / 200));
      const innerR = Math.max(2.5, Math.round(w / 400));
      ctx.shadowBlur = 8;

      for (const id in pts) {
        const idNum = Number(id);
        if (!ATHLETIC_JOINTS.has(idNum) && overlayMeta?.targetLockStatus !== 'partial') continue;
        const px = pts[id].x * w;
        const py = pts[id].y * h;

        ctx.beginPath();
        ctx.arc(px, py, outerR, 0, 2 * Math.PI);
        ctx.fillStyle = lineColor;
        ctx.fill();

        ctx.beginPath();
        ctx.arc(px, py, innerR, 0, 2 * Math.PI);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
      }

      // Draw live joint angle arc & degree readout next to active pivot joint
      if (overlayMeta && overlayMeta.primaryAngle > 0) {
        const ex = overlayMeta.exercise || 'squat';
        const chains = ex === 'pushup' ? [[11, 13, 15], [12, 14, 16]] : [[23, 25, 27], [24, 26, 28]];
        const validChains = chains.filter(([a, b, c]) => pts[a] && pts[b] && pts[c]);
        if (validChains.length > 0) {
          const [aId, bId, cId] = validChains.sort((c1, c2) => {
            const v1 = Math.min(pts[c1[0]].vis, pts[c1[1]].vis, pts[c1[2]].vis);
            const v2 = Math.min(pts[c2[0]].vis, pts[c2[1]].vis, pts[c2[2]].vis);
            return v2 - v1;
          })[0];
          const ax = pts[aId].x * w, ay = pts[aId].y * h;
          const bx = pts[bId].x * w, by = pts[bId].y * h;
          const cx = pts[cId].x * w, cy = pts[cId].y * h;
          const ang1 = Math.atan2(ay - by, ax - bx);
          const ang2 = Math.atan2(cy - by, cx - bx);
          let diff = ang2 - ang1;
          while (diff > Math.PI) diff -= 2 * Math.PI;
          while (diff < -Math.PI) diff += 2 * Math.PI;
          const arcColor = overlayMeta.isValidDepth ? '#4ade80' : (isFormCorrect ? '#38bdf8' : '#fb7185');
          const arcR = Math.max(22, Math.round(w / 42));
          ctx.shadowBlur = 0;
          ctx.beginPath();
          ctx.strokeStyle = arcColor;
          ctx.lineWidth = Math.max(3, Math.round(w / 320));
          ctx.arc(bx, by, arcR, ang1, ang1 + diff, diff < 0);
          ctx.stroke();

          const label = `${Math.round(overlayMeta.primaryAngle)}°`;
          const fontSize = Math.max(15, Math.round(w / 58));
          ctx.save();
          if (isMirrored) {
            ctx.translate(bx, by);
            ctx.scale(-1, 1);
            ctx.translate(-bx, -by);
          }
          ctx.font = `800 ${fontSize}px system-ui, -apple-system, Segoe UI, Roboto, sans-serif`;
          const tw = ctx.measureText(label).width;
          const lx = bx + arcR + 8;
          const ly = by - fontSize / 2 - 4;
          ctx.fillStyle = 'rgba(15, 23, 42, 0.82)';
          ctx.beginPath();
          if (ctx.roundRect) ctx.roundRect(lx - 6, ly - 3, tw + 12, fontSize + 8, 8);
          else ctx.rect(lx - 6, ly - 3, tw + 12, fontSize + 8);
          ctx.fill();
          ctx.fillStyle = arcColor;
          ctx.textBaseline = 'top';
          ctx.fillText(label, lx, ly);
          ctx.restore();
        }
      }
      ctx.restore();

      drawHudBadges();
    }
  }

  /* ------------------------------------------------------------------------
   * 6. STANDALONE STREAKFIT ENGINE CONTROLLER (Pub/Sub + Dual-Engine Transport)
   * ------------------------------------------------------------------------ */
  class StreakFitEngine {
    constructor(options = {}) {
      this.options = Object.assign({
        mediapipeBasePath: '/static/mediapipe/',
        wsPath: '/ws/live',
        initialExercise: 'squat',
        calibrationSeconds: 3,
        syncWorkout: true,
        getTargetReps: null,
        calcEloGain: null
      }, options);

      this.listeners = {
        telemetry: new Set(),
        rep: new Set(),
        stateChange: new Set(),
        calibration: new Set(),
        serverSync: new Set(),
        error: new Set()
      };

      // Pluggable Exercise Evaluators (View-Adaptive 2D/3D enabled for live Squat)
      this.evaluators = {
        squat: new SquatBiomechanicsEvaluator({ depthMode: options.squatDepthMode || 'auto' }),
        pushup: new PushupBiomechanicsEvaluator()
      };
      this.currentExercise = this.options.initialExercise || 'squat';
      this._lockedTorso = null;
      this._trackInterrupted = false;
      this._lockLastSeen = 0;
      this.targetLockStatus = 'searching';

      // Signal processing & rendering (parameters synced 1:1 with core_ai/biomechanics_config.json)
      this.filterBank = new LandmarkFilterBank(
        BIOMECHANICS_CONFIG.filter.min_cutoff,
        BIOMECHANICS_CONFIG.filter.beta
      );
      this.renderer = new SkeletonCanvasRenderer();
      this._latencySamplesMs = [];
      this._fpsSamples = [];
      this._streamLatencySamplesMs = [];
      this._streamResultTimes = [];
      this._streamSentAt = null;
      this._localPoseError = null;
      this._submittedVideoTime = null;
      this._localTrackerEpoch = 0;

      // Media & Transport state
      this.videoEl = options.videoElement || null;
      this.canvasEl = options.canvasElement || null;
      this.webcamStream = null;
      this.selectedDeviceId = '';
      this.isStreaming = false;
      this.isCalibrating = false;
      this.calibrationRemaining = 0;
      this.calibrationTimer = null;
      this.workoutSeconds = 0;
      this.workoutTimer = null;

      // GPU MediaPipe + WebSocket Watchdog state
      this.poseInstance = null;
      this.animFrameId = null;
      this.isPoseProcessing = false;
      this.poseStartTs = 0;
      this.isClientGpuActive = false;
      this.lastGpuResultTs = 0;
      this.lastInferenceLatencyMs = 8.5;
      this.fpsCounter = 0;
      this.lastFpsWindowTs = performance.now();
      this.smoothFps = 60;

      this.ws = null;
      this.isSendingWsFrame = false;
      this.wsFrameTimer = null;
      this.captureCanvas = null;
      this.captureCtx = null;

      this.lastTelemetry = null;
    }

    /* --- Event Emitter API --- */
    on(event, fn) {
      if (this.listeners[event] && typeof fn === 'function') {
        this.listeners[event].add(fn);
      }
      return () => this.off(event, fn);
    }

    off(event, fn) {
      if (this.listeners[event]) {
        this.listeners[event].delete(fn);
      }
    }

    _emit(event, payload) {
      if (!this.listeners[event]) return;
      for (const fn of this.listeners[event]) {
        try {
          fn(payload);
        } catch (err) {
          console.error(`[StreakFitEngine] Listener error on "${event}":`, err);
        }
      }
    }

    /* --- Extensibility API: Register Custom Exercises Without Touching Core --- */
    registerExercise(id, evaluatorInstance) {
      if (id && evaluatorInstance && typeof evaluatorInstance.evaluate === 'function') {
        this.evaluators[id] = evaluatorInstance;
      }
    }

    attachMedia({ videoElement, canvasElement } = {}) {
      if (videoElement !== undefined) this.videoEl = videoElement;
      if (canvasElement !== undefined) this.canvasEl = canvasElement;
      if (this.webcamStream && this.videoEl && this.videoEl.srcObject !== this.webcamStream) {
        this.videoEl.srcObject = this.webcamStream;
        this.videoEl.play().catch(() => {});
      }
    }

    setCameraDevice(deviceId) {
      this.selectedDeviceId = deviceId || '';
    }

    getActiveEvaluator() {
      return this.evaluators[this.currentExercise] || this.evaluators.squat;
    }

    getTargetReps() {
      if (typeof this.options.getTargetReps === 'function') {
        const custom = Number(this.options.getTargetReps(this.currentExercise));
        if (custom > 0) return custom;
      }
      return this.getActiveEvaluator().meta.defaultTarget || 12;
    }

    getEloPreview(reps, invalidReps) {
      if (typeof this.options.calcEloGain === 'function') {
        return Number(this.options.calcEloGain(reps, invalidReps, this.currentExercise)) || 0;
      }
      if (!reps || reps <= 0) return 0;
      const total = reps + (invalidReps || 0);
      const ratio = total > 0 ? reps / total : 1;
      const target = this.getTargetReps();
      return Math.round(8 + reps * 1.6 * ratio + (reps >= target ? 10 : 0));
    }

    setExercise(type) {
      if (!this.evaluators[type]) type = 'squat';
      this.currentExercise = type;
      this.resetMetrics();

      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        try {
          this.ws.send(JSON.stringify({ action: 'change_exercise', exercise: type }));
        } catch (e) {}
      }

      const idleSnap = this.buildSnapshot({
        exercise: type,
        exercise_meta: this.getActiveEvaluator().meta,
        has_person: this.isStreaming,
        state: 'READY',
        reps_count: 0,
        invalid_reps_count: 0,
        form_score: 100,
        is_form_correct: true,
        is_valid_depth: false,
        primary_angle: 0,
        torso_angle: 0,
        symmetry_score: 100,
        calories: 0,
        feedback: this.getActiveEvaluator().feedback,
        feedback_code: 'READY',
        rep_just_completed: false
      }, this.smoothFps, this.isClientGpuHealthy() ? 'gpu' : 'stream');

      this._emit('stateChange', {
        type: 'exerciseChanged',
        exercise: type,
        meta: this.getActiveEvaluator().meta,
        isStreaming: this.isStreaming,
        telemetry: idleSnap
      });
      this._emit('telemetry', idleSnap);
      return idleSnap;
    }

    setDepthMode(mode) {
      if (this.evaluators.squat && typeof this.evaluators.squat.setDepthMode === 'function') {
        this.evaluators.squat.setDepthMode(mode);
      }
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        try {
          this.ws.send(JSON.stringify({ action: 'set_depth_mode', mode }));
        } catch (e) {}
      }
    }

    resetMetrics() {
      this.lastTelemetry = null;
      this._resetTargetLock();
      const ev = this.getActiveEvaluator();
      if (ev) ev.reset();
    }

    _resetTargetLock() {
      this.filterBank.resetAll();
      this._lockedTorso = null;
      this._trackInterrupted = false;
      this._lockLastSeen = 0;
      this.targetLockStatus = 'searching';
      this.renderer.clear(this.canvasEl);
    }

    _extractTorso(rawDict, aspect) {
      const sides = [];
      for (const [shId, hipId] of [[11, 23], [12, 24]]) {
        const sh = rawDict[shId], hip = rawDict[hipId];
        if (!sh || !hip || Math.min(sh.vis ?? 0, hip.vis ?? 0) < 0.35) continue;
        const ax = sh.x * aspect, ay = sh.y;
        const bx = hip.x * aspect, by = hip.y;
        const span = Math.hypot(ax - bx, ay - by);
        if (Number.isFinite(span) && span >= 0.012) {
          sides.push({ x: (ax + bx) * 0.5, y: (ay + by) * 0.5, scale: span });
        }
      }
      if (!sides.length) return null;
      const n = sides.length;
      const torsoSpan = sides.reduce((s, p) => s + p.scale, 0) / n;
      let shSpan = 0;
      const lSh = rawDict[11], rSh = rawDict[12];
      if (lSh && rSh && Math.min(lSh.vis ?? 0, rSh.vis ?? 0) >= 0.35) {
        shSpan = Math.hypot((lSh.x - rSh.x) * aspect, lSh.y - rSh.y);
      }
      return {
        x: sides.reduce((s, p) => s + p.x, 0) / n,
        y: sides.reduce((s, p) => s + p.y, 0) / n,
        scale: Math.max(torsoSpan, shSpan, 0.06)
      };
    }

    _trackTorso(rawDict, nowSec, aspect) {
      // Retain the last position through gaps. Do not adopt a distant bystander
      // just because the original person has been missing for a second.
      if (this._lockedTorso && !this._trackInterrupted && nowSec - this._lockLastSeen >= 1) {
        this.getActiveEvaluator().interruptTracking();
        this.filterBank.resetAll();
        this._trackInterrupted = true;
      }
      const torso = this._extractTorso(rawDict, aspect);
      if (!torso) {
        this.targetLockStatus = 'searching';
        return false;
      }
      if (!this._lockedTorso) {
        this._lockedTorso = torso;
        this._lockLastSeen = nowSec;
        this.targetLockStatus = 'locked';
        return true;
      }
      const prev = this._lockedTorso;
      const dx = Math.abs(torso.x-prev.x)/prev.scale;
      const dy = Math.abs(torso.y-prev.y)/prev.scale;
      const scaleChange = torso.scale / prev.scale;
      if (dx > .65 || dy > 1.25 || scaleChange < .65 || scaleChange > 1.54) {
        this.targetLockStatus = 'rejected_jump';
        return false;
      }
      this._trackInterrupted = false;
      this._lockedTorso = {
        x: 0.7 * torso.x + 0.3 * prev.x,
        y: 0.7 * torso.y + 0.3 * prev.y,
        scale: 0.7 * torso.scale + 0.3 * prev.scale
      };
      this._lockLastSeen = nowSec;
      this.targetLockStatus = 'locked';
      return true;
    }

    getSessionSummary() {
      const ev = this.getActiveEvaluator();
      const reps = ev ? ev.repsCount : 0;
      const invalidReps = ev ? ev.invalidRepsCount : 0;
      const unassessedReps = ev ? ev.unassessedReps : 0;
      const formScore = ev ? Math.round(ev.formScore) : 100;
      return {
        exercise: this.currentExercise,
        exerciseName: ev ? ev.meta.name : this.currentExercise,
        reps,
        invalidReps,
        unassessedReps,
        targetReps: this.getTargetReps(),
        formScore,
        calories: ev ? Math.round(reps * ev.meta.caloriesPerRep * 10) / 10 : 0,
        durationSec: this.workoutSeconds,
        eloGain: this.getEloPreview(reps, invalidReps),
        repDetails: ev ? ev.repDetails.slice() : []
      };
    }

    getPerformanceReport() {
      const local = this.isClientGpuHealthy();
      const samples = local ? this._latencySamplesMs : this._streamLatencySamplesMs;
      const sortedLat = samples.slice().sort((a, b) => a - b);
      const pct = (arr, p) => {
        if (!arr.length) return null;
        const idx = (arr.length - 1) * (p / 100);
        const lo = Math.floor(idx), hi = Math.ceil(idx);
        return lo === hi ? arr[lo] : arr[lo] + (arr[hi] - arr[lo]) * (idx - lo);
      };
      const streamTimes = this._streamResultTimes;
      const streamSpanMs = streamTimes.length > 1 ? streamTimes.at(-1) - streamTimes[0] : 0;
      const meanFps = local
        ? (this._fpsSamples.length ? this._fpsSamples.reduce((a, b) => a + b, 0) / this._fpsSamples.length : null)
        : (streamSpanMs > 0 ? 1000 * (streamTimes.length - 1) / streamSpanMs : null);
      const roundedMs = (p) => {
        const value = pct(sortedLat, p);
        return value === null ? null : Math.round(value * 100) / 100;
      };
      return {
        engine: local ? 'webgl_gpu' : 'websocket_fallback',
        resolution: this.videoEl ? `${this.videoEl.videoWidth || 0}x${this.videoEl.videoHeight || 0}` : '0x0',
        sample_scope: local ? 'local_pose_send' : 'websocket_jpeg_roundtrip',
        local_pose_error: this._localPoseError,
        sample_count: sortedLat.length,
        fps_window_count: local ? this._fpsSamples.length : 0,
        mean_fps: meanFps === null ? null : Math.round(meanFps * 10) / 10,
        latency_p50_ms: roundedMs(50),
        latency_p95_ms: roundedMs(95)
      };
    }

    resetPerformanceCounters() {
      this._latencySamplesMs.length = 0;
      this._fpsSamples.length = 0;
      this._streamLatencySamplesMs.length = 0;
      this._streamResultTimes.length = 0;
      this.fpsCounter = 0;
      this.lastFpsWindowTs = performance.now();
    }

    isClientGpuHealthy() {
      return this.isClientGpuActive && (performance.now() - this.lastGpuResultTs < 1500);
    }

    /* --- Calibration Countdown --- */
    startCalibration(seconds = this.options.calibrationSeconds, onDone = null) {
      if (this.calibrationTimer) {
        clearInterval(this.calibrationTimer);
        this.calibrationTimer = null;
      }
      if (!seconds || seconds <= 0) {
        this.isCalibrating = false;
        this.calibrationRemaining = 0;
        this._emit('calibration', { active: false, remaining: 0, phase: 'done' });
        if (typeof onDone === 'function') onDone();
        return;
      }

      this.isCalibrating = true;
      this.calibrationRemaining = seconds;
      this._playTone(440, 0.14);
      this._emit('calibration', { active: true, remaining: this.calibrationRemaining, phase: 'tick' });

      this.calibrationTimer = setInterval(() => {
        this.calibrationRemaining--;
        if (this.calibrationRemaining > 0) {
          this._playTone(440, 0.14);
          this._emit('calibration', { active: true, remaining: this.calibrationRemaining, phase: 'tick' });
        } else if (this.calibrationRemaining === 0) {
          this._playTone(880, 0.28);
          this._emit('calibration', { active: true, remaining: 0, phase: 'go' });
        } else {
          clearInterval(this.calibrationTimer);
          this.calibrationTimer = null;
          this.isCalibrating = false;
          this._emit('calibration', { active: false, remaining: 0, phase: 'done' });
          if (typeof onDone === 'function') onDone();
        }
      }, 1000);
    }

    _playTone(freq = 440, duration = 0.12) {
      try {
        const AudioCtx = global.AudioContext || global.webkitAudioContext;
        if (!AudioCtx) return;
        const ctx = new AudioCtx();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.value = freq;
        gain.gain.setValueAtTime(0.10, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + duration);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + duration);
        setTimeout(() => { try { ctx.close(); } catch (e) {} }, Math.ceil(duration * 1000) + 100);
      } catch (e) {}
    }

    /* --- Start / Stop / Toggle Camera & Dual-Engine AI Loop --- */
    async toggle() {
      if (this.isStreaming || this.webcamStream) {
        this.stop();
        return false;
      }
      return await this.start();
    }

    async start(customVideoEl, customCanvasEl) {
      if (customVideoEl) this.videoEl = customVideoEl;
      if (customCanvasEl) this.canvasEl = customCanvasEl;

      if (!this.videoEl) {
        const err = new Error('No <video> element bound to StreakFitEngine.');
        this._emit('error', err);
        return false;
      }

      if (this.webcamStream) {
        this.stop();
      }

      try {
        const videoConstraints = {
          width: { ideal: 1280, max: 1920 },
          height: { ideal: 720, max: 1080 },
          frameRate: { ideal: 60, min: 24 }
        };
        if (this.selectedDeviceId) {
          videoConstraints.deviceId = { exact: this.selectedDeviceId };
        } else {
          videoConstraints.facingMode = 'user';
        }

        try {
          this.webcamStream = await navigator.mediaDevices.getUserMedia({
            video: videoConstraints,
            audio: false
          });
        } catch (fallbackErr) {
          this.webcamStream = await navigator.mediaDevices.getUserMedia({
            video: true,
            audio: false
          });
        }

        // In Auto mode (no explicit deviceId chosen), avoid virtual phone cams (e.g. disconnected Iriun)
        // when a physical laptop/USB webcam is available.
        if (!this.selectedDeviceId && navigator.mediaDevices?.enumerateDevices) {
          try {
            const activeLabel = this.webcamStream.getVideoTracks()[0]?.label || '';
            if (/iriun|droidcam|camo|epoccam|virtual/i.test(activeLabel)) {
              const allDevices = await navigator.mediaDevices.enumerateDevices();
              const physicalCam = allDevices.find(
                d => d.kind === 'videoinput' && d.deviceId && d.label && !/iriun|droidcam|camo|epoccam|virtual/i.test(d.label)
              );
              if (physicalCam) {
                this.webcamStream.getTracks().forEach(t => t.stop());
                this.webcamStream = await navigator.mediaDevices.getUserMedia({
                  video: {
                    width: { ideal: 1280, max: 1920 },
                    height: { ideal: 720, max: 1080 },
                    frameRate: { ideal: 60, min: 24 },
                    deviceId: { exact: physicalCam.deviceId }
                  },
                  audio: false
                });
              }
            }
          } catch (autoSwitchErr) {}
        }

        this.videoEl.srcObject = this.webcamStream;
        try {
          await this.videoEl.play();
        } catch (e) {}

        this.isStreaming = true;
        this.resetMetrics();

        // Sync initial canvas dimensions
        if (this.canvasEl && this.videoEl.videoWidth) {
          this.canvasEl.width = this.videoEl.videoWidth;
          this.canvasEl.height = this.videoEl.videoHeight;
        }
        this.videoEl.onloadedmetadata = () => {
          if (this.canvasEl && this.videoEl && this.videoEl.videoWidth) {
            this.canvasEl.width = this.videoEl.videoWidth;
            this.canvasEl.height = this.videoEl.videoHeight;
          }
        };

        // Start workout elapsed timer
        this.workoutSeconds = 0;
        if (this.workoutTimer) clearInterval(this.workoutTimer);
        this.workoutTimer = setInterval(() => {
          this.workoutSeconds++;
          this._emit('stateChange', {
            type: 'timerTick',
            workoutSeconds: this.workoutSeconds,
            formattedTime: this.formatSeconds(this.workoutSeconds),
            isStreaming: true
          });
        }, 1000);

        this._emit('stateChange', {
          type: 'cameraStarted',
          exercise: this.currentExercise,
          meta: this.getActiveEvaluator().meta,
          isStreaming: true,
          workoutSeconds: 0,
          formattedTime: '00:00'
        });

        // Start 3s Calibration
        this.startCalibration(this.options.calibrationSeconds);

        // Start Dual-Engine Pose Tracker (WebSocket stream + Local MediaPipe GPU)
        this._startDualTracker();
        return true;

      } catch (err) {
        this._emit('error', err);
        return false;
      }
    }

    stop() {
      this._localTrackerEpoch++;
      if (this.webcamStream) {
        this.webcamStream.getTracks().forEach(t => t.stop());
        this.webcamStream = null;
      }
      this.isStreaming = false;
      this.isPoseProcessing = false;
      this.isClientGpuActive = false;

      if (this.calibrationTimer) {
        clearInterval(this.calibrationTimer);
        this.calibrationTimer = null;
      }
      this.isCalibrating = false;
      this._emit('calibration', { active: false, remaining: 0, phase: 'stopped' });

      if (this.animFrameId) {
        cancelAnimationFrame(this.animFrameId);
        this.animFrameId = null;
      }
      if (this.workoutTimer) {
        clearInterval(this.workoutTimer);
        this.workoutTimer = null;
      }
      if (this.wsFrameTimer) {
        clearTimeout(this.wsFrameTimer);
        this.wsFrameTimer = null;
      }
      if (this.ws) {
        try { this.ws.close(); } catch (e) {}
        this.ws = null;
      }

      this.renderer.clear(this.canvasEl);
      this.filterBank.resetAll();

      this._emit('stateChange', {
        type: 'cameraStopped',
        exercise: this.currentExercise,
        meta: this.getActiveEvaluator().meta,
        isStreaming: false,
        workoutSeconds: this.workoutSeconds,
        formattedTime: '00:00'
      });
    }

    formatSeconds(sec) {
      const mins = Math.floor((sec || 0) / 60);
      const secs = (sec || 0) % 60;
      return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
    }

    /* --- Dual-Engine Transport (Local WebGL GPU + WebSocket Binary Fallback) --- */
    _startDualTracker() {
      this.isClientGpuActive = false;
      this.lastGpuResultTs = 0;
      this.isPoseProcessing = false;
      this.resetPerformanceCounters();
      this._streamSentAt = null;
      this._localPoseError = null;
      this._submittedVideoTime = null;

      // Local one-person tracking. Only stream frames if local inference fails.
      if (this.options.syncWorkout) this._initWebSocket();
      const fallback = () => {
        if (!this.ws) this._initWebSocket();
        else this._sendNextWsFrame();
      };

      // 2. Start Local MediaPipe BlazePose GPU Engine if loaded
      if (typeof global.Pose === 'undefined') {
        this._localPoseError = 'MediaPipe Pose script is unavailable';
        fallback();
        return;
      }

      try {
        const epoch = ++this._localTrackerEpoch;
        const running = () => this.isStreaming && this._localTrackerEpoch === epoch;
        if (!this.poseInstance) {
          this.poseInstance = new global.Pose({
            locateFile: (file) => `${this.options.mediapipeBasePath}${file}`
          });
          this.poseInstance.setOptions({
            modelComplexity: 1,
            smoothLandmarks: true,
            enableSegmentation: false,
            smoothSegmentation: false,
            minDetectionConfidence: 0.55,
            minTrackingConfidence: 0.60
          });
        }

        const pose = this.poseInstance;
        let resetPose = true, lastReset = -Infinity;
        pose.onResults((res) => { if (running()) this._onGpuPoseResults(res); });

        let processedFrame = null;
        const switchToStream = (err) => {
          if (!running()) return;
          this._localTrackerEpoch++;
          this._localPoseError = String(err?.message || err);
          this.isClientGpuActive = false;
          this.isPoseProcessing = false;
          this.poseInstance = null;
          fallback();
        };
        const loop = () => {
          if (!running()) return;

          // Allow initial model loading, then detect a stalled send without awaiting it.
          const timeoutMs = this._latencySamplesMs.length ? 2000 : 10000;
          if (this.isPoseProcessing && performance.now() - this.poseStartTs > timeoutMs) {
            switchToStream(`MediaPipe did not return within ${timeoutMs} ms`);
            return;
          }

          if (this.videoEl && this.videoEl.readyState >= 2 && this.videoEl.videoWidth > 0 && !this.isPoseProcessing) {
            const frameNumber = this.videoEl.getVideoPlaybackQuality?.().totalVideoFrames;
            const frameKey = frameNumber > 0 ? `frame:${frameNumber}` : `time:${this.videoEl.currentTime}`;
            if (frameKey !== processedFrame) {
              processedFrame = frameKey;
              this.isPoseProcessing = true;
              this.poseStartTs = performance.now();
              this._submittedVideoTime = 1 + this.videoEl.currentTime;
              // Drop the previous session's crop. If MediaPipe follows a distant
              // passerby, ask the single-pose detector to search the frame again.
              const rescan = this.targetLockStatus === 'rejected_jump' && this.poseStartTs - lastReset > 500;
              Promise.resolve().then(async () => {
                if (resetPose || rescan) {
                  resetPose = false;
                  lastReset = this.poseStartTs;
                  await pose.reset?.();
                }
                if (running()) await pose.send({ image: this.videoEl });
              }).then(() => {
                if (!running()) return;
                this.lastInferenceLatencyMs = performance.now() - this.poseStartTs;
                this._latencySamplesMs.push(this.lastInferenceLatencyMs);
                if (this._latencySamplesMs.length > 300) this._latencySamplesMs.shift();
              }).catch(switchToStream).finally(() => {
                if (running()) this.isPoseProcessing = false;
              });
            }
          }

          if (this.isStreaming) {
            this.animFrameId = requestAnimationFrame(loop);
          }
        };

        this.animFrameId = requestAnimationFrame(loop);
      } catch (initErr) {
        this._localPoseError = String(initErr?.message || initErr);
        fallback();
        console.warn('[StreakFitEngine] Local WebGL Pose fallback to WebSocket stream:', initErr);
      }
    }

    _onGpuPoseResults(results) {
      const nowMs = performance.now();
      const nowSec = this._submittedVideoTime ?? nowMs / 1000.0;
      this.isClientGpuActive = true;
      this.lastGpuResultTs = nowMs;

      this.fpsCounter++;
      if (nowMs - this.lastFpsWindowTs >= 500) {
        this.smoothFps = Math.min(60, Math.max(1, Math.round((this.fpsCounter * 1000) / (nowMs - this.lastFpsWindowTs))));
        this._fpsSamples.push(this.smoothFps);
        if (this._fpsSamples.length > 120) this._fpsSamples.shift();
        this.fpsCounter = 0;
        this.lastFpsWindowTs = nowMs;
      }

      const ev = this.getActiveEvaluator();
      const vw = (this.videoEl && this.videoEl.videoWidth) || 1280;
      const vh = (this.videoEl && this.videoEl.videoHeight) || 720;
      const aspect = vh > 0 ? vw / vh : 1.7778;

      const rawDict = {};
      const worldLms = results.poseWorldLandmarks || null;
      let athleticVisible = 0;
      let visibleCount = 0;
      const poseLandmarks = results.poseLandmarks || [];
      for (let i = 0; i < poseLandmarks.length; i++) {
        const lm = poseLandmarks[i];
        const vis = lm.visibility !== undefined ? lm.visibility : 1.0;
        if (vis >= 0.12) {
          const entry = { x: lm.x, y: lm.y, z: lm.z || 0, vis };
          if (worldLms && worldLms[i]) {
            const wlm = worldLms[i];
            entry.world = [wlm.x, wlm.y, wlm.z];
            entry.world_vis = wlm.visibility !== undefined ? wlm.visibility : vis;
          }
          rawDict[i] = entry;
          // Presence uses all 33 landmarks, independently of exercise requirements.
          if (vis >= 0.35 && lm.x >= 0 && lm.x <= 1 && lm.y >= 0 && lm.y <= 1) {
            visibleCount++;
            if (ATHLETIC_JOINTS.has(i)) athleticVisible++;
          }
        }
      }

      // Ghost-Skeleton Gate (>=4 clear athletic joints + visible core torso) + Auto Torso-Lock
      const targetOk = this._trackTorso(athleticVisible >= 4 ? rawDict : {}, nowSec, aspect);
      if (!targetOk) {
        const targetChanged = this.targetLockStatus === 'rejected_jump';
        if (targetChanged || visibleCount < 2) {
          this.filterBank.resetAll();
        }
        if (targetChanged && !this._trackInterrupted) { ev.interruptTracking(); this._trackInterrupted = true; }
        const lostPacket = ev.evaluate(null, nowSec, this.isCalibrating);
        const partial = !targetChanged && visibleCount >= 2;
        if (partial) this.targetLockStatus = 'partial';
        this.renderer.render(this.canvasEl, this.videoEl, partial ? this.filterBank.filterLandmarks(rawDict, nowSec, aspect) : null, true, {
          assessmentLimited: true,
          exercise: this.currentExercise,
          detectedView: ev.detectedView || 'side',
          depthSource: ev.depthSource || 'image_2d',
          targetLockStatus: this.targetLockStatus
        });
        const snap = this.buildSnapshot({
          ...lostPacket,
          person_visible: partial,
          has_person: false,
          feedback: partial ? 'Giữ hông và gối trong khung hình.' : targetChanged
            ? 'Đang chờ bạn trở lại vị trí tập.' : 'Vui lòng đứng vào tầm nhìn camera.',
          feedback_code: targetChanged ? 'TARGET_LOCK_HOLD' : 'NO_PERSON'
        }, this.smoothFps, 'gpu');
        this._emit('telemetry', snap);
        return;
      }

      // 1. 1€ Signal Filtering + Metric Projection (preserving 3D world landmarks)
      const filteredLm = this.filterBank.filterLandmarks(rawDict, nowSec, aspect);

      // 2. Biomechanical Evaluation (View-Adaptive 2D/3D)
      const evalPacket = ev.evaluate(filteredLm, nowSec, this.isCalibrating);

      // 3. Synchronized Skeleton Rendering + Live Joint Angle Arc & View/Lock Badges
      this.renderer.render(this.canvasEl, this.videoEl, filteredLm, evalPacket.is_form_correct, {
        exercise: evalPacket.exercise || this.currentExercise,
        primaryAngle: evalPacket.primary_angle || 0,
        torsoAngle: evalPacket.torso_angle || 0,
        isValidDepth: Boolean(evalPacket.is_valid_depth),
        assessmentLimited: evalPacket.feedback_code === 'REP_UNASSESSED' ||
          (evalPacket.is_form_correct && (evalPacket.depth_view_limited || evalPacket.form_view_limited)),
        detectedView: evalPacket.detected_view || ev.detectedView || 'side',
        depthSource: evalPacket.depth_source || ev.depthSource || 'image_2d',
        targetLockStatus: this.targetLockStatus
      });

      // 4. Standardized Telemetry Snapshot
      const snap = this.buildSnapshot({...evalPacket, person_visible: true}, this.smoothFps, 'gpu');
      this._emit('telemetry', snap);

      // 5. Rep Event & Server Sync
      if (evalPacket.rep_just_completed) {
        this._emit('rep', snap);
        if (this.options.syncWorkout && snap.last_rep_detail?.result !== 'UNASSESSED' &&
            this.ws?.readyState === WebSocket.OPEN) {
          try {
            this.ws.send(JSON.stringify({
              action: 'log_client_rep',
              exercise: this.currentExercise,
              is_valid: evalPacket.is_form_correct,
              min_depth: evalPacket.primary_angle
            }));
          } catch (e) {}
        }
      }
    }

    _initWebSocket() {
      if (!global.location || !global.WebSocket) return;
      const protocol = global.location.protocol === 'https:' ? 'wss://' : 'ws://';
      const token = this.options.syncWorkout ? global.localStorage?.getItem('streakfit_token') : '';
      const qs = new URLSearchParams({ complexity: '1' });
      if (token) qs.set('token', token);
      const wsUrl = `${protocol}${global.location.host}${this.options.wsPath}?${qs.toString()}`;

      try {
        this.ws = new WebSocket(wsUrl);
      } catch (e) {
        return;
      }

      this.ws.onopen = () => {
        try {
          this.ws.send(JSON.stringify({ action: 'change_exercise', exercise: this.currentExercise }));
        } catch (e) {}
        this.isSendingWsFrame = false;
        this._sendNextWsFrame();
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'rep_synced') {
            this._emit('serverSync', data);
          } else if (data.type === 'result') {
            this.isSendingWsFrame = false;
            if (this.wsFrameTimer) clearTimeout(this.wsFrameTimer);

            if (!this.isClientGpuHealthy()) {
              const receivedAt = performance.now();
              if (this._streamSentAt !== null) {
                this._streamLatencySamplesMs.push(receivedAt - this._streamSentAt);
                this._streamResultTimes.push(receivedAt);
                if (this._streamLatencySamplesMs.length > 300) this._streamLatencySamplesMs.shift();
                if (this._streamResultTimes.length > 300) this._streamResultTimes.shift();
              }
              this._streamSentAt = null;
              const ev = this.getActiveEvaluator();
              const prevValid = ev.repsCount;
              const prevInvalid = ev.invalidRepsCount;
              const prevUnassessed = ev.unassessedReps;
              ev.repsCount = data.reps_count || 0;
              ev.invalidRepsCount = data.invalid_reps !== undefined ? data.invalid_reps : (data.invalid_reps_count || 0);
              ev.unassessedReps = data.unassessed_reps || 0;
              if (data.form_score !== undefined) ev.formScore = data.form_score;

              const repJustDone = (ev.repsCount > prevValid) ||
                (ev.invalidRepsCount > prevInvalid) || (ev.unassessedReps > prevUnassessed);
              const repDetail = repJustDone && data.last_rep_detail ? { ...data.last_rep_detail } : null;
              if (ev.repsCount + ev.invalidRepsCount + ev.unassessedReps < prevValid + prevInvalid + prevUnassessed) {
                ev.repDetails.length = 0;
              }
              if (repDetail) {
                // Stream events use Unix time. Store both engines' events on the browser clock.
                const originSec = performance.timeOrigin / 1000;
                if (Number.isFinite(originSec)) {
                  const onBrowserClock = (value) => Math.round((value - originSec) * 1000) / 1000;
                  repDetail.time_stamp = onBrowserClock(repDetail.technique?.counted_sec ?? repDetail.time_stamp);
                  if (repDetail.technique) {
                    repDetail.technique = { ...repDetail.technique };
                    for (const key of ['start_sec', 'bottom_sec', 'counted_sec']) {
                      repDetail.technique[key] = onBrowserClock(repDetail.technique[key]);
                    }
                  }
                }
                ev.repDetails.push(repDetail);
              }

              this.renderer.render(this.canvasEl, this.videoEl, data.landmarks, data.is_form_correct, {
                exercise: this.currentExercise,
                primaryAngle: Number(data.primary_angle) || 0,
                torsoAngle: Number(data.torso_angle) || 0,
                isValidDepth: Boolean(data.is_valid_depth),
                assessmentLimited: data.has_person === false || data.feedback_code === 'REP_UNASSESSED' ||
                  (data.is_form_correct && (data.depth_view_limited || data.form_view_limited)),
                detectedView: data.detected_view || 'side',
                depthSource: data.depth_source || 'image_2d',
                targetLockStatus: data.target_lock_status || (data.has_person === false ? 'searching' : 'locked')
              });

              const snap = this.buildSnapshot({
                exercise: this.currentExercise,
                exercise_meta: ev.meta,
                has_person: data.has_person !== false,
                person_visible: data.person_visible ?? (data.has_person !== false || data.target_lock_status === 'partial'),
                state: data.state || 'READY',
                reps_count: ev.repsCount,
                invalid_reps_count: ev.invalidRepsCount,
                unassessed_reps: ev.unassessedReps,
                form_score: ev.formScore,
                is_form_correct: data.is_form_correct !== false,
                is_valid_depth: data.is_valid_depth ?? (this.currentExercise === 'pushup' && !data.depth_view_limited && data.primary_angle >= ev.meta.validDepthMin && data.primary_angle <= ev.meta.validDepthMax),
                primary_angle: Math.round(Number(data.primary_angle) || 0),
                torso_angle: Math.round((Number(data.torso_angle) || 0) * 10) / 10,
                symmetry_score: data.symmetry_score || 96,
                calories: data.calories || 0,
                feedback: this.isCalibrating ? 'Đang hiệu chuẩn khung xương...' : (data.feedback || 'Đang theo dõi...'),
                feedback_code: data.feedback_code || (data.has_person === false ? 'NO_PERSON' : (data.is_form_correct === false ? 'FORM_WARN' : 'READY')),
                depth_view_limited: Boolean(data.depth_view_limited),
                form_view_limited: Boolean(data.form_view_limited),
                detected_view: data.detected_view || 'side',
                depth_source: data.depth_source || 'image_2d',
                target_lock_status: data.target_lock_status || (data.has_person === false ? 'searching' : 'locked'),
                rep_just_completed: repJustDone,
                last_rep_detail: repDetail
              }, data.fps || 30, 'stream');

              this._emit('telemetry', snap);
              if (repJustDone) this._emit('rep', snap);
              if (data.daily_completed !== undefined) this._emit('serverSync', data);

              if (this.isStreaming) {
                this.wsFrameTimer = setTimeout(() => this._sendNextWsFrame(), 0);
              }
            }
          }
        } catch (err) {
          this.isSendingWsFrame = false;
          if (this.isStreaming && !this.isClientGpuHealthy()) {
            this.wsFrameTimer = setTimeout(() => this._sendNextWsFrame(), 0);
          }
        }
      };

      this.ws.onclose = () => {
        this.isSendingWsFrame = false;
        if (this.wsFrameTimer) clearTimeout(this.wsFrameTimer);
      };
    }

    _sendNextWsFrame() {
      if (!this._localPoseError) return;
      if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
      if (!this.isStreaming || this.isClientGpuHealthy()) return;

      if (!this.videoEl || this.videoEl.readyState < 2 || !this.videoEl.videoWidth) {
        this.wsFrameTimer = setTimeout(() => this._sendNextWsFrame(), 35);
        return;
      }
      if (this.isSendingWsFrame) return;
      this.isSendingWsFrame = true;

      if (!this.captureCanvas) {
        this.captureCanvas = document.createElement('canvas');
        this.captureCtx = this.captureCanvas.getContext('2d');
      }
      const scale = Math.min(1, 320 / Math.max(this.videoEl.videoWidth, this.videoEl.videoHeight));
      const tw = Math.max(2, 2 * Math.round(this.videoEl.videoWidth * scale / 2));
      const th = Math.max(2, 2 * Math.round(this.videoEl.videoHeight * scale / 2));
      if (this.captureCanvas.width !== tw || this.captureCanvas.height !== th) {
        this.captureCanvas.width = tw;
        this.captureCanvas.height = th;
      }
      this.captureCtx.drawImage(this.videoEl, 0, 0, tw, th);

      this.captureCanvas.toBlob((blob) => {
        if (!this.isStreaming || !this.ws || this.ws.readyState !== WebSocket.OPEN) {
          this.isSendingWsFrame = false;
          return;
        }
        if (blob) {
          try {
            const socket = this.ws;
            this._streamSentAt = performance.now();
            socket.send(blob);
            if (this.wsFrameTimer) clearTimeout(this.wsFrameTimer);
            this.wsFrameTimer = setTimeout(() => {
              if (this.ws !== socket || !this.isStreaming) return;
              this._streamSentAt = null;
              this.isSendingWsFrame = false;
              socket.onclose = null;
              socket.close();
              this._initWebSocket();
            }, 5000);
          } catch (e) {
            this._streamSentAt = null;
            this.isSendingWsFrame = false;
          }
        } else {
          this.isSendingWsFrame = false;
        }
      }, 'image/jpeg', 0.58);

    }

    buildSnapshot(raw, fpsVal, engineTag) {
      const targetReps = this.getTargetReps();
      const reps = Number(raw.reps_count) || 0;
      const invalidReps = Number(raw.invalid_reps_count) || 0;
      const progressPct = Math.min(100, Math.round((reps / Math.max(1, targetReps)) * 100));
      const repsRemaining = Math.max(0, targetReps - reps);
      const lastSample = engineTag === 'gpu' ? this._latencySamplesMs.at(-1) : this._streamLatencySamplesMs.at(-1);
      const latencyMs = lastSample === undefined ? null : Math.round(lastSample * 10) / 10;
      const fps = Number.isFinite(fpsVal) && fpsVal > 0 ? Math.round(fpsVal) : null;

      const snap = {
        schema_version: '2.0',
        engine: engineTag,
        fps,
        latency_ms: latencyMs,
        fps_badge: `${latencyMs === null ? '–' : `${latencyMs}ms`} | ${fps ?? '–'} FPS (${engineTag.toUpperCase()})`,
        workout_seconds: this.workoutSeconds,
        formatted_time: this.formatSeconds(this.workoutSeconds),
        is_streaming: this.isStreaming,
        is_calibrating: this.isCalibrating,
        calibration_remaining: this.calibrationRemaining,
        exercise: raw.exercise || this.currentExercise,
        exercise_meta: raw.exercise_meta || this.getActiveEvaluator().meta,
        has_person: raw.has_person !== false,
        person_visible: raw.person_visible ?? (raw.has_person !== false),
        state: raw.state || 'READY',
        reps_count: reps,
        invalid_reps_count: invalidReps,
        unassessed_reps: Number(raw.unassessed_reps) || 0,
        target_reps: targetReps,
        progress_pct: progressPct,
        reps_remaining: repsRemaining,
        form_score: Number(raw.form_score ?? 100),
        active_valid_depth_max: raw.active_valid_depth_max ?? null,
        is_form_correct: raw.is_form_correct !== false,
        is_valid_depth: Boolean(raw.is_valid_depth),
        depth_view_limited: Boolean(raw.depth_view_limited),
        form_view_limited: Boolean(raw.form_view_limited),
        detected_view: raw.detected_view || (this.getActiveEvaluator().detectedView || 'side'),
        depth_source: raw.depth_source || (this.getActiveEvaluator().depthSource || 'image_2d'),
        target_lock_status: raw.target_lock_status || this.targetLockStatus || 'locked',
        primary_angle: Number(raw.primary_angle) || 0,
        torso_angle: Number(raw.torso_angle) || 0,
        symmetry_score: Number(raw.symmetry_score ?? 100),
        calories: Number(raw.calories) || 0,
        elo_preview: this.getEloPreview(reps, invalidReps),
        feedback: raw.feedback || 'Sẵn sàng tập luyện.',
        feedback_code: raw.feedback_code || 'READY',
        live_error: raw.live_error || null,
        rep_just_completed: Boolean(raw.rep_just_completed),
        last_rep_detail: raw.last_rep_detail || null
      };
      this.lastTelemetry = snap;
      return snap;
    }
  }

  // Export SDK classes & singleton namespace cleanly on window
  global.StreakFitCore = {
    VERSION: '2.1.0',
    BIOMECHANICS_CONFIG,
    POSE_CONNECTIONS,
    ATHLETIC_JOINTS,
    OneEuroFilter1D,
    LandmarkFilterBank,
    KinematicsMath,
    SquatBiomechanicsEvaluator,
    PushupBiomechanicsEvaluator,
    SkeletonCanvasRenderer,
    StreakFitEngine
  };
  global.StreakFitEngine = StreakFitEngine;
})(window);
