"""View-specific geometry for full-clip form scoring, independent of rep counting."""
import numpy as np


FEATURE_NAMES = {
    "pushup": (
        "elbow_bottom_deg", "elbow_extension_deg", "elbow_range_deg",
        "hip_below_line", "hip_above_line", "body_bend_deg",
        "knee_flexion_deg", "hip_shoulder_excursion_difference",
    ),
    "squat": (
        "knee_bottom_deg", "knee_extension_deg", "knee_range_deg",
        "hip_below_knee", "torso_tilt_deg", "shin_tilt_deg", "torso_tilt_change_deg",
    ),
}
SIDES = ((11, 13, 15, 23, 25, 27), (12, 14, 16, 24, 26, 28))


def angle(a, b, c):
    v, w = a - b, c - b
    denom = np.linalg.norm(v, axis=1) * np.linalg.norm(w, axis=1)
    cosine = np.divide((v * w).sum(axis=1), denom, out=np.full(denom.shape, np.nan), where=denom > 1e-8)
    return np.degrees(np.arccos(np.clip(cosine, -1, 1)))


def tilt_from_vertical(u, v):
    delta = np.abs(u - v)
    return np.degrees(np.arctan2(delta[:, 0], delta[:, 1]))


def summarize_form(exercise, landmarks, shapes, times, *, min_frames=8, min_duration=0.8):
    """Return an ordered feature vector, or None if the clip cannot be assessed."""
    if exercise not in FEATURE_NAMES:
        raise ValueError(f"Unsupported exercise {exercise}")
    if len(landmarks) < min_frames:
        return None
    # Work in pixel geometry, normalized by segment lengths in the distance features.
    indices = (0, 1, 2, 3, 4, 5) if exercise == "pushup" else (0, 3, 4, 5)
    both = landmarks[:, np.take(np.asarray(SIDES), indices, axis=1), :3]
    visible = np.where(np.isfinite(both).all(axis=(2, 3)), both[:, :, :, 2].min(axis=2), -1.0)
    side = visible.argmax(axis=1)
    best = both[np.arange(len(both)), side, :, :2]
    with np.errstate(invalid="ignore"):
        points = best * np.asarray(shapes)[:, None, ::-1]
    reliable = visible[np.arange(len(visible)), side] >= 0.45
    if exercise == "pushup":
        sh, el, wrist, hip, knee, ankle = points.transpose(1, 0, 2)
        reliable &= tilt_from_vertical(sh, hip) >= 40.0
        primary = angle(sh, el, wrist)
    else:
        sh, hip, knee, ankle = points.transpose(1, 0, 2)
        primary = angle(hip, knee, ankle)
    reliable &= np.isfinite(primary)
    if reliable.sum() < max(min_frames, 0.35 * len(landmarks)):
        return None
    if np.ptp(np.asarray(times)[reliable]) < min_duration:
        return None
    deep, tall = np.quantile(primary[reliable], [0.15, 0.85])
    if tall - deep < 8.0:
        return None
    low_phase = reliable & (primary <= (deep + tall) / 2)
    if low_phase.sum() < 4:
        return None
    if exercise == "pushup":
        sh, hip, knee, ankle = sh[reliable], hip[reliable], knee[reliable], ankle[reliable]
        axis, displacement = ankle - sh, hip - sh
        axis_square = (axis * axis).sum(axis=1)
        if np.any(axis_square < 1e-8):
            return None
        cross = axis[:, 0] * displacement[:, 1] - axis[:, 1] * displacement[:, 0]
        signed_hip = cross * np.sign(axis[:, 0]) / axis_square
        sag_lower, sag_upper = np.quantile(signed_hip, [0.10, 0.90])
        knee_flexion = 180 - np.quantile(angle(hip, knee, ankle), 0.15)
        body_bend = 180 - np.quantile(angle(sh, hip, ankle), 0.15)
        shoulder_excursion = np.ptp(np.quantile(sh[:, 1] - ankle[:, 1], [0.15, 0.85]))
        hip_excursion = np.ptp(np.quantile(hip[:, 1] - ankle[:, 1], [0.15, 0.85]))
        excursion_difference = abs(shoulder_excursion - hip_excursion) / np.median(np.sqrt(axis_square))
        values = (deep, tall, tall - deep, sag_upper, -sag_lower, body_bend, knee_flexion, excursion_difference)
    else:
        thigh = np.linalg.norm(hip[low_phase] - knee[low_phase], axis=1)
        if np.any(thigh < 1e-8):
            return None
        hip_depth = (hip[low_phase, 1] - knee[low_phase, 1]) / thigh
        trunk = tilt_from_vertical(sh, hip)
        shin = tilt_from_vertical(knee, ankle)
        values = (
            deep, tall, tall - deep, np.quantile(hip_depth, 0.75),
            np.quantile(trunk[low_phase], 0.85), np.quantile(shin[low_phase], 0.85),
            np.quantile(trunk[low_phase], 0.75) - np.quantile(trunk[reliable], 0.25),
        )
    values = np.asarray(values, dtype=float)
    return values if np.isfinite(values).all() else None


def form_score(values, model):
    """Return a logistic score for the source label 'good', or None."""
    if values is None:
        return None
    standardized = (values - np.asarray(model["feature_mean"])) / np.asarray(model["feature_scale"])
    logits = np.dot(standardized, model["weights"]) + model["bias"]
    return float(np.exp(-np.logaddexp(0.0, -logits)))


def form_verdict(score, margin=0.0):
    if score is None or abs(score - 0.5) < margin:
        return None
    return score >= 0.5


def stable_form_verdict(values, models):
    if values is None:
        return None, None, None
    scores = [form_score(values, model) for model in models]
    low, high = min(scores), max(scores)
    decision = True if low >= 0.5 else False if high < 0.5 else None
    return decision, low, high
