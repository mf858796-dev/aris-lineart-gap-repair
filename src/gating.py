"""Image- and bridge-level abstention after conservative endpoint selection."""

from math import ceil, isfinite

from repair import bridge_pixels


def maximum_score(bridges):
    return max((b["score"] for b in bridges), default=0.0)


def cutoff(scores, alpha):
    """Conservative upper quantile. A tie never triggers an edit."""
    if not 0 < alpha < 1 or not len(scores):
        raise ValueError("Need calibration scores and a level in (0,1)")
    if not all(isfinite(v) and 0 <= v <= 1 for v in scores):
        raise ValueError("Scores must be finite and in [0,1]")
    rank = ceil((len(scores) + 1) * (1 - alpha))
    # One is an absorbing cutoff since all accepted scores are bounded by one.
    return sorted(scores)[rank - 1] if rank <= len(scores) else 1.0


def filter_bridges(bridges, mode, threshold):
    if mode == "image":
        return list(bridges) if maximum_score(bridges) > threshold else []
    if mode == "pair":
        return [b for b in bridges if b["score"] > threshold]
    raise ValueError(f"Unknown gate {mode!r}")


def paint(observed, bridges, endpoints):
    out = observed.copy()
    for b in bridges:
        rr, cc = bridge_pixels(endpoints[b["i"]], endpoints[b["j"]])
        out[rr, cc] = True
    return out
