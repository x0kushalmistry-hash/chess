"""Thin wrapper over python-chess. python-chess is the only source of chess rules."""
from __future__ import annotations
import chess
import chess.pgn

PIECE_VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
START_COUNT = {chess.PAWN: 8, chess.KNIGHT: 2, chess.BISHOP: 2, chess.ROOK: 2, chess.QUEEN: 1}


class ChessGame:
    def __init__(self, fen: str | None = None) -> None:
        self.board = chess.Board(fen) if fen else chess.Board()
        self.san_history: list[str] = []
        self.last_move: chess.Move | None = None

    def legal_targets(self, sq: chess.Square) -> list[chess.Square]:
        return sorted({m.to_square for m in self.board.legal_moves if m.from_square == sq})

    def is_own_piece(self, sq: chess.Square) -> bool:
        p = self.board.piece_at(sq)
        return p is not None and p.color == self.board.turn

    def apply(self, move: chess.Move) -> str:
        """Push a move that must be legal; returns SAN."""
        if move not in self.board.legal_moves:
            raise ValueError(f"Illegal move {move}")
        san = self.board.san(move)
        self.board.push(move)
        self.san_history.append(san)
        self.last_move = move
        return san

    def try_move(self, src: chess.Square, dst: chess.Square, promo: int = chess.QUEEN) -> chess.Move | None:
        move = chess.Move(src, dst)
        piece = self.board.piece_at(src)
        if piece and piece.piece_type == chess.PAWN and chess.square_rank(dst) in (0, 7):
            move = chess.Move(src, dst, promotion=promo)
        if move not in self.board.legal_moves:
            return None
        self.apply(move)
        return move

    def undo(self) -> None:
        if self.board.move_stack:
            self.board.pop()
            self.san_history.pop()
            self.last_move = self.board.move_stack[-1] if self.board.move_stack else None

    def outcome(self) -> tuple[str, str] | None:
        """(result, termination) if the game is over (threefold / 50-move are auto-claimed)."""
        o = self.board.outcome(claim_draw=True)
        if o is None:
            return None
        return o.result(), o.termination.name.lower()

    def captured(self) -> dict[bool, list[int]]:
        """Pieces captured BY each colour (key True = captured by White), sorted by value."""
        out: dict[bool, list[int]] = {True: [], False: []}
        for color in (True, False):
            for pt, n in START_COUNT.items():
                have = len(self.board.pieces(pt, color))
                out[not color].extend([pt] * max(0, n - have))
        for k in out:
            out[k].sort(key=lambda p: -PIECE_VALUE[p])
        return out

    def material_diff(self) -> int:
        """White material minus Black material in pawns."""
        t = 0
        for pt, v in PIECE_VALUE.items():
            t += v * (len(self.board.pieces(pt, True)) - len(self.board.pieces(pt, False)))
        return t

    def to_pgn(self, white: str, black: str, result: str, termination: str, date: str = "????.??.??") -> str:
        g = chess.pgn.Game.from_board(self.board)
        g.headers["Event"] = "Matrix Chess"
        g.headers["Site"] = "Local"
        g.headers["Date"] = date
        g.headers["White"] = white
        g.headers["Black"] = black
        g.headers["Result"] = result
        g.headers["Termination"] = termination
        return str(g)
