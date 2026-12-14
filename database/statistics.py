"""Statistics computed purely from stored game rows (no invented numbers)."""
from __future__ import annotations
from engine.levels import LEVEL_NAMES

RESULTS = ("1-0", "0-1", "1/2-1/2")


def outcome_for_human(row: dict) -> str | None:
    """'win' / 'loss' / 'draw' from the human's view in a vs-AI game, else None."""
    if row.get("mode") != "ai" or row.get("result") not in RESULTS:
        return None
    if row["result"] == "1/2-1/2":
        return "draw"
    white_won = row["result"] == "1-0"
    return "win" if white_won == (row.get("human_color") == "white") else "loss"


def _tally(outcomes: list[str]) -> dict:
    w, l, d = outcomes.count("win"), outcomes.count("loss"), outcomes.count("draw")
    n = w + l + d
    return {"games": n, "wins": w, "losses": l, "draws": d, "win_pct": (100.0 * w / n) if n else 0.0}


def compute(rows: list[dict]) -> dict:
    done = [r for r in rows if r.get("result") in RESULTS]
    ai = [r for r in done if r.get("mode") == "ai"]
    local = [r for r in done if r.get("mode") == "local"]
    out: dict = {"total": len(rows), "completed": len(done), "abandoned": len(rows) - len(done)}
    out["ai"] = _tally([outcome_for_human(r) for r in ai])
    out["by_mode"] = {"ai": len(ai), "local": len(local)}
    out["local"] = {"games": len(local),
                    "white_wins": sum(1 for r in local if r["result"] == "1-0"),
                    "black_wins": sum(1 for r in local if r["result"] == "0-1"),
                    "draws": sum(1 for r in local if r["result"] == "1/2-1/2")}
    out["by_level"] = {}
    for name in LEVEL_NAMES:
        rs = [outcome_for_human(r) for r in ai if r.get("ai_level") == name]
        if rs:
            out["by_level"][name] = _tally(rs)
    out["as_color"] = {c: _tally([outcome_for_human(r) for r in ai if r.get("human_color") == c])
                       for c in ("white", "black")}
    out["avg_duration"] = sum(r.get("duration") or 0 for r in done) / len(done) if done else 0.0
    out["avg_moves"] = sum(r.get("move_count") or 0 for r in done) / len(done) if done else 0.0
    cur = best = 0
    for r in sorted(ai, key=lambda r: r.get("end_ts") or 0):
        if outcome_for_human(r) == "win":
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    out["current_streak"], out["best_streak"] = cur, best
    out["recent"] = sorted(rows, key=lambda r: r.get("end_ts") or r.get("start_ts") or 0, reverse=True)[:8]
    return out
