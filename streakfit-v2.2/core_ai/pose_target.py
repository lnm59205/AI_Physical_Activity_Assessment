"""Conservative session-local selection among pose candidates."""

from dataclasses import dataclass
from math import dist, isfinite


@dataclass(frozen=True)
class Torso:
    x: float
    y: float
    scale: float


def posed_torso(points, aspect=1.0):
    """Use a visible shoulder–hip pair to describe torso position and scale."""
    sides = []
    for shoulder, hip in ((11, 23), (12, 24)):
        first, second = points[shoulder], points[hip]
        if min(first.visibility, second.visibility) < 0.45:
            continue
        a, b = (first.x * aspect, first.y), (second.x * aspect, second.y)
        if not all(isfinite(v) for v in (*a, *b)):
            continue
        span = dist(a, b)
        if span >= 0.025:
            sides.append(Torso((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, span))
    if not sides:
        return None
    return Torso(*(sum(getattr(side, field) for side in sides) / len(sides) for field in ("x", "y", "scale")))


class PoseTargetLock:
    """Start from an explicitly selected torso and stop if its identity is uncertain."""

    def __init__(self, selection, *, lost_after=0.30):
        self.selection = selection
        self.lost_after = lost_after
        self.previous = None
        self.last_seen = None
        self.requires_selection = False

    def select(self, candidates, now):
        if self.requires_selection:
            return None, "reselect"
        if self.last_seen is not None and now - self.last_seen > self.lost_after:
            self.requires_selection = True
            return None, "reselect"
        previous = self.previous
        ranked = []
        for index, torso in enumerate(candidates):
            if torso is None:
                continue
            center = (torso.x, torso.y)
            if previous is None:
                error = dist(center, self.selection) / torso.scale
                if error <= 0.85:
                    ranked.append((error, index))
            else:
                scale_change = torso.scale / previous.scale
                displacement = dist(center, (previous.x, previous.y)) / previous.scale
                if displacement <= 0.55 and 0.65 <= scale_change <= 1.54:
                    ranked.append((displacement + 0.35 * abs(1.0 - scale_change), index))
        if not ranked:
            return None, "missing" if previous else "awaiting_target"
        ranked.sort()
        if len(ranked) > 1 and ranked[1][0] - ranked[0][0] < 0.18:
            # A handoff between similar candidates cannot be verified from geometry.
            self.requires_selection = True
            return None, "ambiguous"
        index = ranked[0][1]
        self.previous = candidates[index]
        self.last_seen = now
        return index, "locked"
