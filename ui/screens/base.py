from __future__ import annotations
import pygame
from ui.widgets import Button


class Screen:
    has_back = True
    title = ""

    def __init__(self, app) -> None:
        self.app = app
        self.widgets: list = []
        self.back_btn = Button("< Back", app.pop)

    def on_enter(self) -> None: ...
    def on_leave(self) -> None: ...

    def on_escape(self) -> None:
        if self.has_back:
            self.app.pop()

    def layout(self, w: int, h: int) -> None: ...

    def _all(self) -> list:
        return ([self.back_btn] if self.has_back else []) + self.widgets

    def handle(self, e) -> bool:
        for wd in self._all():
            if wd.visible and wd.handle(e, self.app):
                return True
        return False

    def update(self, dt: float) -> None:
        w, h = self.app.screen.get_size()
        self.back_btn.rect = pygame.Rect(20, 16, 100, 34)
        self.layout(w, h)
        for wd in self._all():
            wd.update(dt, self.app)

    def draw(self, s) -> None:
        if self.has_back and self.title:
            self.app.text(s, self.title, (136, 33), 26, self.app.theme.accent, "midleft", True)
        for wd in self._all():
            if wd.visible:
                wd.draw(s, self.app)


def stack_rects(widgets, x: int, y: int, w: int, h: int, gap: int) -> None:
    for i, wd in enumerate(widgets):
        wd.rect = pygame.Rect(x, y + i * (h + gap), w, h)
