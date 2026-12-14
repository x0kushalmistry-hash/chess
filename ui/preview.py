"""Live preview board used by the Studio (theme, pieces, effects)."""
from __future__ import annotations
import math
import chess
import pygame
from animation.effects import MoveAnimation, ParticleSystem, anim_time, particle_count
from ui.boardview import BoardView
from ui.pieces import piece_surface

SAMPLE_FEN = "r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4"  # Scholar's mate


class PreviewBoard:
    def __init__(self) -> None:
        self.view = BoardView()
        self.sample = chess.Board(SAMPLE_FEN)
        self.start = chess.Board()
        self.mode = "sample"      # "sample" or "start"
        self.particles = ParticleSystem()
        self.anim: tuple | None = None
        self.hold = 0.0
        self.ring_t = 0.0
        self.ring_kind: str | None = None
        self.t = 0.0

    def demo(self, kind: str, theme, char, cfg) -> None:
        v = self.view
        if kind == "trail":
            self.mode = "start"
            ap = char.get(True, chess.KNIGHT)
            dur = max(anim_time(cfg, ap), 0.35) * 2.5
            self.anim = (MoveAnimation(v.center(chess.G1), v.center(chess.F3), dur, ap.anim_style, ap.anim_intensity),
                         chess.G1, chess.Piece(chess.KNIGHT, True), ap)
        elif kind == "capture" and cfg.fx("capture"):
            x, y = v.center(chess.E5)
            self.particles.burst(x, y, theme.accent, particle_count(26, cfg, theme))
        elif kind in ("check", "mate"):
            self.mode = "sample"
            self.ring_kind, self.ring_t = kind, 0.0

    def update(self, dt: float, theme, cfg) -> None:
        self.t += dt
        self.particles.update(dt)
        if self.anim:
            a, _, _, ap = self.anim
            a.update(dt)
            if ap.trail and cfg.fx("trail"):
                x, y = a.pos()
                self.particles.trail(x, y, theme.accent)
            if a.done:
                self.anim = None
        if self.ring_kind:
            prev = self.ring_t
            self.ring_t += dt
            interval = 0.45
            if int(prev / interval) != int(self.ring_t / interval) or prev == 0.0:
                if cfg.fx("check" if self.ring_kind == "check" else "mate") or cfg.fx("check"):
                    x, y = self.view.center(chess.E8)
                    self.particles.ring(x, y, theme.check, self.view.size * 0.3, self.view.size * 1.4)
            if self.ring_t > (0.5 if self.ring_kind == "check" else 2.2):
                self.ring_kind = None

    def draw(self, s, app, area: pygame.Rect, theme, char, cfg) -> None:
        size = max(16, min(area.w, area.h) // 8)
        ox, oy = area.centerx - size * 4, area.centery - size * 4
        self.view.set(ox, oy, size, False)
        board = self.sample if self.mode == "sample" else self.start
        v = self.view
        pygame.draw.rect(s, theme.panel, area.inflate(12, 12), border_radius=10)
        pygame.draw.rect(s, theme.accent2, area.inflate(12, 12), 1, border_radius=10)
        pulse = 130 + 80 * math.sin(self.t * 5) if cfg.anim_ok else 170
        if self.mode == "sample":
            sel = chess.C4
            tg = [t for t in board.attacks(sel) if board.piece_at(t) is None or board.piece_at(t).color is False]
            v.draw_squares(s, app, theme, chess.Move(chess.H5, chess.F7), sel, chess.E8, pulse, True)
        else:
            tg = []
            v.draw_squares(s, app, theme, None, None, None, 0, True)
        hide = {self.anim[1]} if self.anim else set()
        v.draw_pieces(s, board, theme, char, hide)
        if tg and cfg.show_legal:
            v.draw_targets(s, board, tg, theme, 0.85 + 0.15 * math.sin(self.t * 6) if cfg.anim_ok else 1.0)
        if self.anim:
            a, _, piece, ap = self.anim
            x, y = a.pos()
            surf = piece_surface(piece, size, theme, ap)
            s.blit(surf, (x - size / 2, y - size / 2))
        self.particles.draw(s)
