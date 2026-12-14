import chess
import chess.pgn
import io
from game.chess_game import ChessGame
from game.clocks import ChessClock
from game.analysis import classify, summarize

S = chess.parse_square


def test_clock_ticks_increments_and_flags():
    c = ChessClock(60, 2)
    c.tick(10)
    assert abs(c.seconds(True) - 50) < 1e-6
    c.on_move(True)
    assert abs(c.seconds(True) - 52) < 1e-6 and c.active is False
    c.tick(100)
    assert c.flagged is False and c.seconds(False) == 0


def test_unlimited_clock_never_flags():
    c = ChessClock(0)
    c.tick(10 ** 6)
    assert c.flagged is None and c.seconds(True) is None


def test_captured_and_material():
    g = ChessGame("4k3/8/8/8/8/8/4P3/4K2R w - - 0 1")
    assert g.material_diff() == 6
    g2 = ChessGame()
    for a, b in [("e2", "e4"), ("d7", "d5"), ("e4", "d5")]:
        g2.try_move(S(a), S(b))
    assert g2.captured()[True] == [chess.PAWN]


def test_pgn_roundtrip():
    g = ChessGame()
    g.try_move(S("e2"), S("e4"))
    g.try_move(S("e7"), S("e5"))
    pgn = g.to_pgn("A", "B", "1/2-1/2", "agreement", "2026.01.01")
    game = chess.pgn.read_game(io.StringIO(pgn))
    assert game.headers["White"] == "A" and len(list(game.mainline_moves())) == 2


def test_classification_uses_eval_swings():
    # white blunders (eval collapses), black then plays fine
    tags = classify([0, -400, -400])
    assert tags == ["blunder", None]
    assert summarize(tags)["white"]["blunder"] == 1
    assert classify([0, 0, 0]) == [None, None]
    assert classify([0, 100, 100]) == [None, None]            # white improves
    assert classify([0, 0, 200]) == [None, "mistake"]          # black allows +200
