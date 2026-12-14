from __future__ import annotations
import random
import pygame
from engine.levels import LEVELS
from ui.screens.base import Screen
from ui.widgets import Button, Selector, Slider, TextInput, Toggle

TIME_CONTROLS = [("Unlimited", 0, 0), ("1 min", 60, 0), ("3 min", 180, 0), ("3 | 2", 180, 2), ("5 min", 300, 0),
                 ("10 min", 600, 0), ("15 | 10", 900, 10), ("30 min", 1800, 0)]


class SetupScreen(Screen):
    def __init__(self, app, mode: str) -> None:
        super().__init__(app)
        self.mode = mode
        st = app.settings
        self.title = "Play vs AI" if mode == "ai" else "Local 1v1"
        self.p1 = TextInput(st.player1, validator=lambda t: 0 < len(t.strip()) <= 20, maxlen=20)
        self.p2 = TextInput(st.player2, validator=lambda t: 0 < len(t.strip()) <= 20, maxlen=20)
        self.side = Selector("Your side" if mode == "ai" else "Player 1 side", ["White", "Black", "Random"], 0, lambda i: None)
        self.level = Selector("Difficulty", [l["name"] for l in LEVELS], 2, lambda i: None)
        self.think = Slider("AI think time", 200, 5000, st.ai_think_ms, lambda v: None, "{:.0f} ms")
        self.tc = Selector("Time control", [t[0] for t in TIME_CONTROLS], 0, lambda i: None)
        self.flip = Toggle("Flip board after every move", False, lambda v: None)
        self.start = Button("Start Game", self.begin, primary=True)
        self.widgets = [self.p1, self.side, self.tc, self.start]
        if mode == "ai":
            self.widgets[2:2] = [self.level, self.think]
        else:
            self.widgets[1:1] = [self.p2]
            self.widgets.insert(-1, self.flip)

    def layout(self, w: int, h: int) -> None:
        x, pw = w // 2 - 260, 520
        y = 130
        for wd in self.widgets:
            hh = 46 if wd is self.start else 32
            wd.rect = pygame.Rect(x + (110 if isinstance(wd, TextInput) else 0), y, pw - (110 if isinstance(wd, TextInput) else 0), hh)
            y += hh + 14

    def draw(self, s) -> None:
        super().draw(s)
        th, w = self.app.theme, s.get_size()[0]
        x = w // 2 - 260
        self.app.text(s, "Your name" if self.mode == "ai" else "Player 1", (x, self.p1.rect.centery), 16, anchor="midleft")
        if self.mode == "local":
            self.app.text(s, "Player 2", (x, self.p2.rect.centery), 16, anchor="midleft")
        note = ("Difficulty uses engine settings (skill level / depth / time), not calibrated Elo ratings."
                if self.mode == "ai" else "Both players share this computer.")
        self.app.text(s, note, (w // 2, s.get_size()[1] - 36), 14, th.text, "center")
        eng = "Engine: " + self.app.engine.status
        if self.mode == "ai":
            self.app.text(s, eng, (w // 2, s.get_size()[1] - 58), 14, th.accent, "center")

    def begin(self) -> None:
        app, st = self.app, self.app.settings
        name1 = self.p1.text.strip() or "Player 1"
        side = self.side.value
        if side == "Random":
            side = random.choice(["White", "Black"])
        tc_name, base, inc = TIME_CONTROLS[self.tc.index]
        cfg = {"mode": self.mode, "base": base, "inc": inc, "tc_name": tc_name, "auto_flip": False,
               "level": 0, "level_name": None, "think_ms": int(self.think.value)}
        if self.mode == "ai":
            lvl = self.level.index
            eng = app.engine.engine_name
            ai_name = f"{eng} - {LEVELS[lvl]['name']}"
            human = side == "White"
            cfg.update(human=human, level=lvl, level_name=LEVELS[lvl]["name"],
                       white=name1 if human else ai_name, black=ai_name if human else name1)
            st.ai_think_ms = int(self.think.value)
        else:
            name2 = self.p2.text.strip() or "Player 2"
            w, b = (name1, name2) if side == "White" else (name2, name1)
            cfg.update(human=None, white=w, black=b, auto_flip=self.flip.value)
            st.player2 = name2
        st.player1 = name1
        app.save_settings()
        from ui.screens.game import GameScreen
        app.push(GameScreen(app, cfg))
