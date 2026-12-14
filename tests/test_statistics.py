from database.statistics import compute


def g(**kw):
    d = dict(mode="ai", ai_level="Easy", human_color="white", result="1-0", duration=60, move_count=20, end_ts=1)
    d.update(kw)
    return d


def test_ai_tally_and_colors():
    rows = [g(end_ts=1), g(result="0-1", end_ts=2), g(human_color="black", result="0-1", end_ts=3),
            g(result="1/2-1/2", end_ts=4)]
    s = compute(rows)
    assert s["ai"]["wins"] == 2 and s["ai"]["losses"] == 1 and s["ai"]["draws"] == 1
    assert s["ai"]["win_pct"] == 50.0
    assert s["as_color"]["black"]["wins"] == 1
    assert s["by_level"]["Easy"]["games"] == 4


def test_streaks_and_averages():
    rows = [g(end_ts=i) for i in (1, 2, 3)] + [g(result="0-1", end_ts=4), g(end_ts=5)]
    s = compute(rows)
    assert s["best_streak"] == 3 and s["current_streak"] == 1
    assert s["avg_moves"] == 20 and s["avg_duration"] == 60


def test_incomplete_excluded_local_counted():
    rows = [g(result="*"), g(mode="local", human_color=None, result="0-1", ai_level=None)]
    s = compute(rows)
    assert s["abandoned"] == 1 and s["ai"]["games"] == 0
    assert s["local"]["black_wins"] == 1


def test_empty():
    assert compute([])["total"] == 0
