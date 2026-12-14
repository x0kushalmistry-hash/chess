from __future__ import annotations
import dataclasses
import pygame
from config.settings import Settings
from engine.manager import INSTALL_HELP
from ui.screens.base import Screen
from ui.widgets import Button, Slider, TextInput, Toggle, confirm, info


class SettingsScreen(Screen):
    title = "Settings"

    def __init__(self, app) -> None:
        super().__init__(app)
        self.testing = False
        self.build()

    def _set(self, name: str):
        def f(v) -> None:
            setattr(self.app.settings, name, v)
            self.app.save_settings()
        return f

    def build(self) -> None:
        st = self.app.settings
        T = lambda label, n: Toggle(label, getattr(st, n), self._set(n))
        self.left = [T("Sound effects", "sound"), Slider("Volume", 0, 1, st.volume, self._set("volume")),
                     T("Reduced motion", "reduced_motion"), T("Performance mode (no particles)", "performance_mode"),
                     T("Matrix falling code", "rain"), Slider("Particles", 0, 1, st.particles, self._set("particles")),
                     T("Show legal-move dots", "show_legal"), T("Show board coordinates", "show_coords")]
        self.path = TextInput(st.stockfish_path, self.set_path, maxlen=260)
        self.b_test = Button("Test engine", self.test)
        self.b_reset = Button("Restore defaults", self.reset)
        self.widgets = self.left + [self.path, self.b_test, self.b_reset]

    def set_path(self, txt: str) -> None:
        self.app.settings.stockfish_path = txt.strip()
        self.app.save_settings()
        self.app.engine.start(txt.strip())

    def test(self) -> None:
        self.app.engine.start(self.path.text.strip())
        self.testing = True

    def reset(self) -> None:
        def do() -> None:
            keep = self.app.settings
            new = Settings(stockfish_path=keep.stockfish_path, player1=keep.player1, player2=keep.player2)
            self.app.settings = new
            self.app.save_settings()
            self.build()
        confirm(self.app, "Restore defaults?", "Reset all settings (not themes or history) to defaults?", do, "Restore")

    def layout(self, w: int, h: int) -> None:
        x, y = w // 2 - 300, 80
        for wd in self.left:
            wd.rect = pygame.Rect(x, y, 600, 30)
            y += 38
        y += 14
        self.path.rect = pygame.Rect(x, y + 24, 600, 32)
        self.b_test.rect = pygame.Rect(x, y + 66, 180, 38)
        self.b_reset.rect = pygame.Rect(x + 200, y + 66, 200, 38)

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.testing and self.app.engine.ready.is_set():
            self.testing = False
            e = self.app.engine
            info(self.app, "Engine test", e.status + ("" if e.using_stockfish else "\n\n" + (e.error or INSTALL_HELP)))

    def draw(self, s) -> None:
        super().draw(s)
        w = s.get_size()[0]
        x = w // 2 - 300
        self.app.text(s, "Stockfish executable path (blank = auto-detect, or set STOCKFISH_PATH)",
                      (x, self.path.rect.y - 22), 14)
        self.app.text(s, "Engine: " + self.app.engine.status, (x, self.b_test.rect.bottom + 12), 14, self.app.theme.accent)
