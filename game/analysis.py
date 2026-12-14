"""Move classification from REAL engine evaluations (centipawns, White's view)."""
from __future__ import annotations

THRESHOLDS = (("blunder", 300), ("mistake", 150), ("inaccuracy", 70))


def clamp_cp(cp: float) -> float:
    return max(-1000.0, min(1000.0, cp))


def classify(evals: list[float]) -> list[str | None]:
    """evals[i] = eval after i plies (evals[0] = start). Returns one tag per ply (or None)."""
    tags: list[str | None] = []
    for i in range(1, len(evals)):
        before, after = clamp_cp(evals[i - 1]), clamp_cp(evals[i])
        loss = (before - after) if i % 2 == 1 else (after - before)  # odd ply = White moved
        tag = None
        for name, t in THRESHOLDS:
            if loss >= t:
                tag = name
                break
        tags.append(tag)
    return tags


def summarize(tags: list[str | None]) -> dict[str, dict[str, int]]:
    out = {"white": {"inaccuracy": 0, "mistake": 0, "blunder": 0}, "black": {"inaccuracy": 0, "mistake": 0, "blunder": 0}}
    for i, t in enumerate(tags):
        if t:
            out["white" if i % 2 == 0 else "black"][t] += 1
    return out
