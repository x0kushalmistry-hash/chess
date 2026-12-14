"""Application shell: window, main loop, navigation, shared services."""
from __future__ import annotations
import dataclasses
import json
import pygame
from animation.effects import MatrixRain, make_pattern
from audio.sound import Sounds
from config.character import CharacterConfig
from config.settings import Settings
from config.themes import DEFAULT_THEME, Theme
from database.db import Database
from engine.manager import EngineManager
from ui import pieces
from ui.screens.home import HomeScreen
from utils.helpers import data_dir

MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"


class App:
    MIN_W, MIN_H = 960, 640

    def __init__(self) -> None:
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        try:
            pygame.key.start_text_input()
        except Exception:  # noqa: BLE001
            pass
        pygame.display.set_caption("Matrix Chess")
        self.screen = pygame.display.set_mode((1180, 760), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.running = True
        self.t = 0.0
        self.db = Database(data_dir() / "matrix_chess.db")
        self._load_state()
        self.sounds = Sounds()
        self.engine = EngineManager()
        self.engine.start(self.settings.stockfish_path)
        self._fonts: dict[tuple, pygame.font.Font] = {}
        self.popup = None
        self.focus = None
        self.fade = 1.0
        self.rain: MatrixRain | None = None
        self._pattern: tuple | None = None
        self.stack = [HomeScreen(self)]

    # ---- persistence ----
    def _load_state(self) -> None:
        def load(key: str):
            raw = self.db.get_kv(key)
            return json.loads(raw) if raw else None
        try:
            self.settings = Settings.from_dict(load("settings") or {})
        except Exception:  # noqa: BLE001
            self.settings = Settings()
        try:
            d = load("theme")
            self.theme = Theme.from_dict(d) if d else DEFAULT_THEME
        except Exception:  # noqa: BLE001
            self.theme = DEFAULT_THEME
        try:
            d = load("character")
            self.character = CharacterConfig.from_dict(d) if d else CharacterConfig()
        except Exception:  # noqa: BLE001
            self.character = CharacterConfig()

    def save_settings(self) -> None:
        self.db.set_kv("settings", json.dumps(self.settings.to_dict()))

    def apply_appearance(self, theme: Theme, char: CharacterConfig, cfg: Settings) -> None:
        self.theme, self.character = theme, char.copy()
        self.settings = dataclasses.replace(cfg)
        pieces.clear_cache()
        self.rain = None
        self._pattern = None
        self.db.set_kv("theme", json.dumps(theme.to_dict()))
        self.db.set_kv("character", json.dumps(char.to_dict()))
        self.save_settings()

    # ---- helpers ----
    @property
    def current(self):
        return self.stack[-1]

    def font(self, size: int, bold: bool = False) -> pygame.font.Font:
        k = (size, bold)
        if k not in self._fonts:
            try:
                self._fonts[k] = pygame.font.SysFont(MONO, size, bold=bold)
            except Exception:  # noqa: BLE001  (system font lookup can fail on some Python/pygame combos)
                self._fonts[k] = pygame.font.Font(None, int(size * 1.25))
        return self._fonts[k]

    def text(self, s, txt, pos, size: int = 18, color=None, anchor: str = "topleft", bold: bool = False):
        img = self.font(size, bold).render(str(txt), True, color or self.theme.text)
        r = img.get_rect(**{anchor: pos})
        s.blit(img, r)
        return r

    def piece(self, piece, size: int):
        return pieces.piece_surface(piece, size, self.theme, self.character.get(piece.color, piece.piece_type))

    def play(self, name: str) -> None:
        self.sounds.play(name, self.settings)

    # ---- navigation ----
    def _enter(self) -> None:
        self.fade = 0.0 if self.settings.anim_ok else 1.0
        self.popup = None
        self.focus = None
        self.current.on_enter()

    def push(self, screen) -> None:
        self.stack.append(screen)
        self._enter()

    def pop(self) -> None:
        if len(self.stack) > 1:
            self.stack.pop().on_leave()
            self._enter()

    def replace(self, screen) -> None:
        self.stack.pop().on_leave()
        self.stack.append(screen)
        self._enter()

    def home(self) -> None:
        while len(self.stack) > 1:
            self.stack.pop().on_leave()
        self._enter()

    def quit(self) -> None:
        self.running = False

    # ---- loop ----
    def run(self) -> None:
        try:
            self._enter()
            while self.running:
                dt = min(self.clock.tick(60) / 1000.0, 0.05)
                self._events()
                self._update(dt)
                self._draw()
        finally:
            self.shutdown()

    def _events(self) -> None:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
                continue
            if e.type == pygame.VIDEORESIZE:
                if e.w < self.MIN_W or e.h < self.MIN_H:
                    pygame.display.set_mode((max(e.w, self.MIN_W), max(e.h, self.MIN_H)), pygame.RESIZABLE)
                continue
            if e.type == pygame.MOUSEBUTTONDOWN and self.focus is not None and not self.focus.rect.collidepoint(e.pos):
                f, self.focus = self.focus, None
                f.blur(self)
            if self.focus is not None and e.type in (pygame.KEYDOWN, pygame.TEXTINPUT):
                if self.focus.key_event(e, self):
                    continue
            if self.popup is not None:
                p = self.popup
                p.handle(e, self)
                if p.closed and self.popup is p:
                    self.popup = None
                continue
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                self.current.on_escape()
                continue
            self.current.handle(e)

    def _update(self, dt: float) -> None:
        self.t += dt
        self.screen = pygame.display.get_surface()
        self.fade = min(1.0, self.fade + dt / 0.25)
        w, h = self.screen.get_size()
        th = self.theme
        if th.pattern == "rain" and self.settings.rain and self.settings.anim_ok:
            if self.rain is None or self.rain.color != th.accent2:
                self.rain = MatrixRain(self.font(16), th.accent2)
            self.rain.resize(w)
            self.rain.update(dt, h)
        self.current.update(dt)
        if self.popup is not None:
            self.popup.update(dt, self)
            if self.popup.closed:
                self.popup = None

    def _draw(self) -> None:
        s, th = self.screen, self.theme
        s.fill(th.background)
        if th.pattern == "rain":
            if self.rain is not None and self.settings.rain and self.settings.anim_ok:
                self.rain.draw(s, int(25 + 70 * th.particle_density))
        elif th.pattern in ("grid", "dots"):
            key = (s.get_size(), th.background, th.accent2, th.pattern)
            if self._pattern is None or self._pattern[0] != key:
                self._pattern = (key, make_pattern(s.get_size(), th, th.pattern))
            s.blit(self._pattern[1], (0, 0))
        self.current.draw(s)
        if self.popup is not None:
            self.popup.draw(s, self)
        if self.fade < 1.0:
            ov = pygame.Surface(s.get_size())
            ov.set_alpha(int(255 * (1 - self.fade)))
            s.blit(ov, (0, 0))
        pygame.display.flip()

    def shutdown(self) -> None:
        for scr in reversed(self.stack):
            try:
                scr.on_leave()
            except Exception:  # noqa: BLE001
                pass
        self.engine.shutdown()
        self.save_settings()
        self.db.close()
        pygame.quit()
