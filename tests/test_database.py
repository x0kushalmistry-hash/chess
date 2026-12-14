import pytest
from database.db import Database


def rec(uid="u1", **kw):
    d = dict(uuid=uid, white="A", black="B", mode="local", ai_level=None, human_color=None, start_ts=1.0, end_ts=2.0,
             result="1-0", termination="checkmate", time_control="5 min", move_count=10, pgn="1. e4 *",
             final_fen="x", duration=60.0)
    d.update(kw)
    return d


def test_no_duplicate_games():
    db = Database(":memory:")
    a = db.save_game(rec())
    b = db.save_game(rec())
    assert a == b and len(db.list_games()) == 1


def test_persistence_and_kv(tmp_path):
    p = tmp_path / "t.db"
    db = Database(p)
    db.save_game(rec())
    db.set_kv("theme", "{}")
    db.close()
    db2 = Database(p)
    assert len(db2.list_games()) == 1 and db2.get_kv("theme") == "{}"


def test_incomplete_game_stored_with_star():
    db = Database(":memory:")
    gid = db.save_game(rec("u2", result="*", termination="abandoned"))
    assert db.get_game(gid)["result"] == "*"


def test_presets_crud():
    db = Database(":memory:")
    db.save_preset("theme", "Mine", "{}")
    with pytest.raises(ValueError):
        db.save_preset("theme", "Mine", "{}")
    db.save_preset("theme", "Mine", '{"a":1}', overwrite=True)
    db.rename_preset("theme", "Mine", "Yours")
    assert db.get_preset("theme", "Yours") and not db.get_preset("theme", "Mine")
    db.delete_preset("theme", "Yours")
    assert db.list_presets("theme") == []
