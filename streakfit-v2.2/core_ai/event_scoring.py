"""Temporal matching and detection metrics for repetition benchmarks."""
from functools import lru_cache


TOLERANCE_SEC = 0.5


def match_events(expected, predicted, tolerance=TOLERANCE_SEC):
    """Maximize one-to-one chronological matches, then minimize timing error."""
    @lru_cache(None)
    def align(i, j):
        if i == len(expected) or j == len(predicted):
            return 0, 0.0, ()
        options = [align(i + 1, j), align(i, j + 1)]
        delta = abs(expected[i]["time_sec"] - predicted[j]["time_sec"])
        if delta <= tolerance:
            count, cost, pairs = align(i + 1, j + 1)
            options.append((count + 1, cost + delta, ((i, j),) + pairs))
        return max(options, key=lambda result: (result[0], -result[1]))

    return align(0, 0)[2]


def event_scores(totals):
    tp, fp, fn = (totals.get(key, 0) for key in ("tp", "fp", "fn"))
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "recall": round(tp / (tp + fn), 4) if tp + fn else None,
        "f1": round(2 * tp / (2 * tp + fp + fn), 4) if tp + fp + fn else None,
    }
