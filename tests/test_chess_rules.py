import chess
from game.chess_game import ChessGame

S = chess.parse_square


def test_legal_and_illegal():
    g = ChessGame()
    assert g.try_move(S("e2"), S("e4"))
    assert g.try_move(S("e4"), S("e5")) is None
    assert g.board.turn == chess.BLACK and g.san_history == ["e4"]


def test_illegal_move_leaves_state_unchanged():
    g = ChessGame()
    fen = g.board.fen()
    assert g.try_move(S("e2"), S("e5")) is None
    assert g.board.fen() == fen


def test_castling_and_en_passant():
    g = ChessGame("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    assert g.try_move(S("e1"), S("g1"))
    assert g.board.piece_at(S("f1")).piece_type == chess.ROOK
    g = ChessGame("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
    assert g.try_move(S("e5"), S("d6"))
    assert g.board.piece_at(S("d5")) is None


def test_promotion_choices():
    g = ChessGame("8/P7/8/8/8/8/8/k6K w - - 0 1")
    assert g.try_move(S("a7"), S("a8"), chess.KNIGHT).promotion == chess.KNIGHT
    assert ChessGame("8/P7/8/8/8/8/8/k6K w - - 0 1").try_move(S("a7"), S("a8")).promotion == chess.QUEEN


def test_mate_stalemate_draws():
    g = ChessGame()
    for a, b in [("f2", "f3"), ("e7", "e5"), ("g2", "g4"), ("d8", "h4")]:
        assert g.try_move(S(a), S(b))
    assert g.outcome() == ("0-1", "checkmate")
    assert ChessGame("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1").outcome() == ("1/2-1/2", "stalemate")
    assert ChessGame("8/8/8/8/8/8/k7/2B1K3 w - - 0 1").outcome()[0] == "1/2-1/2"  # insufficient material


def test_threefold_is_claimed():
    g = ChessGame()
    for _ in range(2):
        for a, b in [("g1", "f3"), ("g8", "f6"), ("f3", "g1"), ("f6", "g8")]:
            g.try_move(S(a), S(b))
    assert g.outcome() == ("1/2-1/2", "threefold_repetition")


def test_undo_restores_state():
    g = ChessGame()
    g.try_move(S("e2"), S("e4"))
    g.undo()
    assert g.board.fen() == chess.STARTING_FEN and not g.san_history
