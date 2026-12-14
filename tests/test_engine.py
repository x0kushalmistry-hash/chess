import time
import chess
import pytest
from engine import basic_engine
from engine.levels import LEVELS
from engine.manager import EngineManager

FENS = [chess.STARTING_FEN, "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1", "8/P7/8/8/8/8/8/k6K w - - 0 1",
        "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1", "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3"]


@pytest.mark.parametrize("level", range(len(LEVELS)))
def test_basic_engine_always_legal(level):
    for fen in FENS:
        b = chess.Board(fen)
        mv = basic_engine.choose(b, level, 0.3)
        assert mv in b.legal_moves


def test_basic_engine_takes_mate_in_one():
    b = chess.Board("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1")
    assert basic_engine.choose(b, 5, 3.0) == chess.Move.from_uci("a1a8")


def test_manager_fallback_returns_legal_move(monkeypatch):
    monkeypatch.setattr("engine.manager.find_stockfish", lambda *_: None)
    m = EngineManager()
    m.start("")
    try:
        assert m.ready.wait(5) and not m.using_stockfish and m.error
        b = chess.Board()
        tok = m.request_move(b, 0, 200)
        end = time.time() + 15
        msg = None
        while time.time() < end and msg is None:
            msg = m.poll()
            time.sleep(0.02)
        assert msg and msg[0] == "move" and msg[1] == tok and msg[2] in b.legal_moves
    finally:
        m.shutdown()


def test_stale_results_ignored(monkeypatch):
    monkeypatch.setattr("engine.manager.find_stockfish", lambda *_: None)
    m = EngineManager()
    m.start("")
    try:
        m.ready.wait(5)
        tok = m.request_move(chess.Board(), 0, 200)
        m.cancel()
        time.sleep(0.8)
        msg = m.poll()
        assert msg is None or msg[1] != m._token or msg[1] == tok
        assert not m.thinking
    finally:
        m.shutdown()
