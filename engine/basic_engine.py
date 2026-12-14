"""Built-in fallback engine (alpha-beta). Used only when Stockfish is unavailable. Always legal."""
from __future__ import annotations
import random
import time
import chess

VAL = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330, chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}
MAX_DEPTH = [1, 2, 2, 3, 3, 4]
NOISE = [220, 100, 45, 15, 0, 0]


class _Timeout(Exception):
    pass


def material_cp(board: chess.Board, color: bool) -> int:
    return sum(VAL[p.piece_type] * (1 if p.color == color else -1) for p in board.piece_map().values())


def evaluate(board: chess.Board) -> int:
    """Static score from the side-to-move's point of view."""
    if board.is_insufficient_material():
        return 0
    s = 0
    for sq, p in board.piece_map().items():
        f, r = chess.square_file(sq), chess.square_rank(sq)
        v = VAL[p.piece_type] + int((7 - abs(2 * f - 7) / 1 + 7 - abs(2 * r - 7)) / 2 * (5 if p.piece_type in (1, 2, 3) else 1))
        if p.piece_type == chess.PAWN:
            v += (r if p.color else 7 - r) * 4
        s += v if p.color == board.turn else -v
    return s


def _order(board: chess.Board) -> list[chess.Move]:
    def key(m: chess.Move) -> int:
        t = board.piece_at(m.to_square)
        return -(10 * VAL[t.piece_type] - VAL[board.piece_at(m.from_square).piece_type]) if t else 0
    return sorted(board.legal_moves, key=key)


def _search(board: chess.Board, depth: int, alpha: int, beta: int, deadline: float) -> int:
    if time.monotonic() > deadline:
        raise _Timeout
    moves = _order(board)
    if not moves:
        return (-100000 - depth) if board.is_check() else 0
    if depth == 0:
        return evaluate(board)
    best = -10 ** 9
    for m in moves:
        board.push(m)
        v = -_search(board, depth - 1, -beta, -alpha, deadline)
        board.pop()
        if v > best:
            best = v
        alpha = max(alpha, v)
        if alpha >= beta:
            break
    return best


def choose(board: chess.Board, level: int, think_s: float) -> chess.Move | None:
    moves = list(board.legal_moves)
    if not moves:
        return None
    if len(moves) == 1:
        return moves[0]
    deadline = time.monotonic() + max(0.25, think_s)
    exact = NOISE[level] > 0
    scores = {m: 0 for m in moves}
    for depth in range(1, MAX_DEPTH[level] + 1):
        work = board.copy(stack=False)
        cur: dict[chess.Move, int] = {}
        alpha = -10 ** 9
        try:
            for m in _order(work):
                work.push(m)
                v = -_search(work, depth - 1, -10 ** 9, 10 ** 9 if exact else -alpha, deadline)
                work.pop()
                cur[m] = v
                if not exact and v > alpha:
                    alpha = v
        except _Timeout:
            break
        scores = cur
    return max(moves, key=lambda m: scores.get(m, -10 ** 8) + random.uniform(0, NOISE[level]))
