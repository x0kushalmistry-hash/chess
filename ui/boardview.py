"""Board geometry and drawing shared by game, review and preview."""
from __future__ import annotations
import chess
import pygame
from ui.pieces import piece_surface


class BoardView:
    def __init__(self) -> None:
        self.ox = self.oy = 0
        self.size = 48
        self.flipped = False
        self._tints: dict[tuple, pygame.Surface] = {}

    def set(self, ox: int, oy: int, size: int, flipped: bool = False) -> None:
        self.ox, self.oy, self.size, self.flipped = ox, oy, max(8, size), flipped

    def xy(self, sq: int) -> tuple[int, int]:
        f, r = chess.square_file(sq), chess.square_rank(sq)
        col = 7 - f if self.flipped else f
        row = r if self.flipped else 7 - r
        return self.ox + col * self.size, self.oy + row * self.size

    def center(self, sq: int) -> tuple[float, float]:
        x, y = self.xy(sq)
        return x + self.size / 2, y + self.size / 2

    def rect(self) -> pygame.Rect:
        return pygame.Rect(self.ox, self.oy, self.size * 8, self.size * 8)

    def sq_at(self, pos) -> int | None:
        if not self.rect().collidepoint(pos):
            return None
        col, row = (pos[0] - self.ox) // self.size, (pos[1] - self.oy) // self.size
        f = 7 - col if self.flipped else col
        r = row if self.flipped else 7 - row
        return chess.square(int(f), int(r))

    def tint(self, s: pygame.Surface, sq: int, color, alpha: int) -> None:
        key = (self.size, color, alpha)
        t = self._tints.get(key)
        if t is None:
            t = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            t.fill((*color, alpha))
            if len(self._tints) > 64:
                self._tints.clear()
            self._tints[key] = t
        s.blit(t, self.xy(sq))

    def draw_squares(self, s, app, theme, last_move=None, sel=None, check_sq=None, check_alpha=170,
                     coords=True) -> None:
        sz = self.size
        for sq in chess.SQUARES:
            x, y = self.xy(sq)
            light = (chess.square_file(sq) + chess.square_rank(sq)) % 2 == 1
            pygame.draw.rect(s, theme.light_square if light else theme.dark_square, (x, y, sz, sz))
        if last_move:
            for sq in (last_move.from_square, last_move.to_square):
                self.tint(s, sq, theme.last_move, 120)
        if sel is not None:
            self.tint(s, sel, theme.selected, 150)
        if check_sq is not None:
            self.tint(s, check_sq, theme.check, int(check_alpha))
        pygame.draw.rect(s, theme.board_border, (self.ox - 3, self.oy - 3, sz * 8 + 6, sz * 8 + 6), 3)
        if coords and sz >= 30:
            fs = max(10, sz // 5)
            for i in range(8):
                f = 7 - i if self.flipped else i
                r = i if self.flipped else 7 - i
                fl = app.font(fs).render("abcdefgh"[f], True, theme.text)
                rl = app.font(fs).render(str(r + 1), True, theme.text)
                s.blit(fl, (self.ox + i * sz + sz - fl.get_width() - 3, self.oy + 8 * sz - fl.get_height() - 1))
                s.blit(rl, (self.ox + 3, self.oy + i * sz + 2))

    def draw_pieces(self, s, board: chess.Board, theme, char, hide=()) -> None:
        for sq, p in board.piece_map().items():
            if sq in hide:
                continue
            s.blit(piece_surface(p, self.size, theme, char.get(p.color, p.piece_type)), self.xy(sq))

    def draw_targets(self, s, board, targets, theme, grow: float = 1.0) -> None:
        for t in targets:
            cx, cy = self.center(t)
            cap = board.piece_at(t) is not None or t == board.ep_square
            r = int(self.size * (0.40 if cap else 0.14) * grow)
            if r > 0:
                pygame.draw.circle(s, theme.legal, (int(cx), int(cy)), r, 3 if cap else 0)

    def draw_arrow(self, s, frm: int, to: int, color) -> None:
        a, b = pygame.math.Vector2(self.center(frm)), pygame.math.Vector2(self.center(to))
        d = b - a
        if d.length() < 1:
            return
        u = d.normalize()
        end = b - u * self.size * 0.25
        ov = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        pygame.draw.line(ov, (*color, 190), a, end, max(4, self.size // 8))
        n = pygame.math.Vector2(-u.y, u.x)
        hs = self.size * 0.28
        pygame.draw.polygon(ov, (*color, 210), [b - u * self.size * 0.1, end - n * hs, end + n * hs])
        s.blit(ov, (0, 0))
