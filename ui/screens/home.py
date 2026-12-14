from __future__ import annotations
import math
import chess
import pygame
from ui.screens.base import Screen, stack_rects
from ui.widgets import Button


class HomeScreen(Screen):
    has_back = False

    def __init__(self, app) -> None:
        super().__init__(app)
        from ui.screens.setup import SetupScreen
        from ui.screens.studio import StudioScreen
        from ui.screens.stats import StatsScreen
        from ui.screens.history import HistoryScreen
        from ui.screens.settings import SettingsScreen
        from ui.screens.about import AboutScreen
        P = app.push
        self.buttons = [
            Button("Play vs AI", lambda: P(SetupScreen(app, "ai")), primary=True),
            Button("Local 1v1", lambda: P(SetupScreen(app, "local")), primary=True),
            Button("Theme & Character Studio", lambda: P(StudioScreen(app))),
            Button("Statistics", lambda: P(StatsScreen(app))),
            Button("Game History", lambda: P(HistoryScreen(app))),
            Button("Settings", lambda: P(SettingsScreen(app))),
            Button("About", lambda: P(AboutScreen(app))),
            Button("Exit", app.quit),
        ]
        self.widgets = self.buttons
        self.t = 0.0

    def layout(self, w: int, h: int) -> None:
        bw = min(360, max(260, w // 3))
        stack_rects(self.buttons, max(40, int(w * 0.07)), 168, bw, 42, 8)

    def update(self, dt: float) -> None:
        self.t += dt
        super().update(dt)

    def draw(self, s) -> None:
        app, th = self.app, self.app.theme
        w, h = s.get_size()
        x0 = max(40, int(w * 0.07))
        for dx, col in ((3, th.accent2), (0, th.accent)):
            app.text(s, "MATRIX", (x0 + dx, 40 + dx), 64, col, "topleft", True)
        app.text(s, "C H E S S", (x0 + 4, 108), 30, th.text, "topleft", True)
        super().draw(s)
        app.text(s, "Engine: " + app.engine.status, (x0, h - 26), 14, th.text, "topleft")
        # hero artwork
        bw = min(360, max(260, w // 3))
        ax, aw = x0 + bw + 50, w - (x0 + bw + 50) - 40
        if aw < 200:
            return
        big = int(min(aw, h * 0.55))
        bob = lambda ph: (math.sin(self.t * 2 + ph) * 7) if app.settings.anim_ok else 0
        knight = app.piece(chess.Piece(chess.KNIGHT, True), big)
        s.blit(knight, (ax + (aw - big) // 2, int(h * 0.08 + bob(0))))
        small = int(min(aw / 6, 92))
        total = small * 6
        for i, pt in enumerate((chess.ROOK, chess.BISHOP, chess.QUEEN, chess.KING, chess.BISHOP, chess.PAWN)):
            img = app.piece(chess.Piece(pt, i % 2 == 0), small)
            s.blit(img, (ax + (aw - total) // 2 + i * small, int(h * 0.08) + big + 16 + int(bob(i * 0.9))))
