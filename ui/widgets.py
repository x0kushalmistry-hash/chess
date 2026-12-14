"""Reusable UI components: Button, Toggle, Slider, Selector, TextInput, ColorField, ListBox, popups."""
from __future__ import annotations
import colorsys
import pygame
from config.themes import is_hex, hex_to_rgb, rgb_to_hex, normalize_hex, mix
from utils.helpers import clamp, wrap_text


class Widget:
    def __init__(self) -> None:
        self.rect = pygame.Rect(0, 0, 100, 30)
        self.enabled = True
        self.visible = True

    def handle(self, e, app) -> bool:
        return False

    def update(self, dt: float, app) -> None:
        pass

    def draw(self, s, app) -> None:
        pass


class Button(Widget):
    def __init__(self, label: str, action, primary: bool = False, enabled: bool = True) -> None:
        super().__init__()
        self.label, self.action, self.primary, self.enabled = label, action, primary, enabled
        self.h = 0.0

    def handle(self, e, app) -> bool:
        if self.enabled and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            app.play("ui")
            self.action()
            return True
        return False

    def update(self, dt, app) -> None:
        tgt = 1.0 if (self.enabled and self.rect.collidepoint(pygame.mouse.get_pos())) else 0.0
        self.h += (tgt - self.h) * min(1.0, dt * 14)

    def draw(self, s, app) -> None:
        th = app.theme
        if self.primary:
            bg = mix(th.accent2, th.accent, 0.15 + 0.3 * self.h)
            bg = mix(th.panel, bg, 0.65)
        else:
            bg = mix(th.button, th.accent2, 0.12 + 0.4 * self.h)
        border = th.accent if self.enabled else mix(th.panel, th.text, 0.25)
        pygame.draw.rect(s, bg, self.rect, border_radius=8)
        pygame.draw.rect(s, border, self.rect, 2, border_radius=8)
        col = th.text if self.enabled else mix(th.panel, th.text, 0.45)
        fs = 18 if self.rect.h >= 34 else 15
        img = app.font(fs, True).render(self.label, True, col)
        if img.get_width() > self.rect.w - 8:
            img = app.font(max(11, fs - 4), True).render(self.label, True, col)
        s.blit(img, img.get_rect(center=self.rect.center))


class Toggle(Widget):
    def __init__(self, label: str, value: bool, on_change) -> None:
        super().__init__()
        self.label, self.value, self.on_change = label, value, on_change

    def handle(self, e, app) -> bool:
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            self.value = not self.value
            app.play("ui")
            self.on_change(self.value)
            return True
        return False

    def draw(self, s, app) -> None:
        th = app.theme
        box = pygame.Rect(self.rect.x, self.rect.centery - 10, 20, 20)
        pygame.draw.rect(s, th.panel, box, border_radius=4)
        pygame.draw.rect(s, th.accent, box, 2, border_radius=4)
        if self.value:
            pygame.draw.rect(s, th.accent, box.inflate(-8, -8), border_radius=2)
        app.text(s, self.label, (box.right + 10, self.rect.centery), 16, anchor="midleft")


class Slider(Widget):
    def __init__(self, label: str, lo: float, hi: float, value: float, on_change, fmt: str = "{:.2f}") -> None:
        super().__init__()
        self.label, self.lo, self.hi, self.value, self.on_change, self.fmt = label, lo, hi, value, on_change, fmt
        self.drag = False

    def track(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x + int(self.rect.w * 0.40), self.rect.centery - 4, int(self.rect.w * 0.42), 8)

    def _set(self, x: int) -> None:
        t = self.track()
        self.value = self.lo + clamp((x - t.x) / t.w, 0, 1) * (self.hi - self.lo)
        self.on_change(self.value)

    def handle(self, e, app) -> bool:
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.track().inflate(12, 20).collidepoint(e.pos):
            self.drag = True
            self._set(e.pos[0])
            return True
        if e.type == pygame.MOUSEMOTION and self.drag:
            self._set(e.pos[0])
            return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag:
            self.drag = False
            return True
        return False

    def draw(self, s, app) -> None:
        th, t = app.theme, self.track()
        app.text(s, self.label, (self.rect.x, self.rect.centery), 16, anchor="midleft")
        pygame.draw.rect(s, th.panel, t, border_radius=4)
        frac = (self.value - self.lo) / (self.hi - self.lo) if self.hi > self.lo else 0
        pygame.draw.rect(s, th.accent2, (t.x, t.y, int(t.w * frac), t.h), border_radius=4)
        pygame.draw.rect(s, th.accent, t, 1, border_radius=4)
        pygame.draw.circle(s, th.accent, (t.x + int(t.w * frac), t.centery), 8)
        app.text(s, self.fmt.format(self.value), (self.rect.right, self.rect.centery), 15, anchor="midright")


class Selector(Widget):
    def __init__(self, label: str, options: list[str], index: int, on_change) -> None:
        super().__init__()
        self.label, self.options, self.index, self.on_change = label, options, index % max(1, len(options)), on_change

    @property
    def value(self) -> str:
        return self.options[self.index]

    def _area(self) -> pygame.Rect:
        off = int(self.rect.w * 0.38) if self.label else 0
        return pygame.Rect(self.rect.x + off, self.rect.y, self.rect.w - off, self.rect.h)

    def handle(self, e, app) -> bool:
        if e.type == pygame.MOUSEBUTTONDOWN and e.button in (1, 3) and self.rect.collidepoint(e.pos):
            a = self._area()
            step = -1 if (e.button == 3 or e.pos[0] < a.centerx) else 1
            self.index = (self.index + step) % len(self.options)
            app.play("ui")
            self.on_change(self.index)
            return True
        return False

    def draw(self, s, app) -> None:
        th, a = app.theme, self._area()
        if self.label:
            app.text(s, self.label, (self.rect.x, self.rect.centery), 16, anchor="midleft")
        pygame.draw.rect(s, th.panel, a, border_radius=6)
        pygame.draw.rect(s, th.accent2, a, 1, border_radius=6)
        app.text(s, "<", (a.x + 10, a.centery), 18, th.accent, "midleft", True)
        app.text(s, ">", (a.right - 10, a.centery), 18, th.accent, "midright", True)
        app.text(s, self.value, a.center, 15, anchor="center")


class TextInput(Widget):
    def __init__(self, text: str = "", on_commit=None, validator=None, maxlen: int = 40) -> None:
        super().__init__()
        self.text, self.on_commit, self.validator, self.maxlen = text, on_commit, validator, maxlen
        self.commit_on_blur = True
        self._orig = text

    @property
    def valid(self) -> bool:
        return self.validator(self.text) if self.validator else True

    def handle(self, e, app) -> bool:
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            app.focus = self
            self._orig = self.text
            return True
        return False

    def key_event(self, e, app) -> bool:
        if e.type == pygame.TEXTINPUT:
            if len(self.text) < self.maxlen:
                self.text += e.text
            return True
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                app.focus = None
                self._commit()
            elif e.key == pygame.K_ESCAPE:
                self.text = self._orig
                app.focus = None
            return True
        return False

    def _commit(self) -> None:
        if self.valid:
            if self.on_commit:
                self.on_commit(self.text)
        else:
            self.text = self._orig

    def blur(self, app) -> None:
        if self.commit_on_blur:
            self._commit()
        elif not self.valid:
            self.text = self._orig

    def draw(self, s, app) -> None:
        th = app.theme
        focused = app.focus is self
        pygame.draw.rect(s, th.panel, self.rect, border_radius=6)
        border = th.check if not self.valid else (th.accent if focused else th.accent2)
        pygame.draw.rect(s, border, self.rect, 2, border_radius=6)
        img = app.font(15).render(self.text, True, th.text)
        clip = s.get_clip()
        s.set_clip(self.rect.inflate(-8, 0))
        x = self.rect.x + 8 - max(0, img.get_width() - (self.rect.w - 20))
        s.blit(img, (x, self.rect.centery - img.get_height() // 2))
        if focused and (pygame.time.get_ticks() // 500) % 2 == 0:
            pygame.draw.line(s, th.accent, (x + img.get_width() + 2, self.rect.y + 6),
                             (x + img.get_width() + 2, self.rect.bottom - 6))
        s.set_clip(clip)


class ColorField(Widget):
    """Swatch + validated HEX box + optional 'auto' reset + HSV picker popup."""

    def __init__(self, label: str, value: str | None, on_change, default_rgb=None, allow_auto: bool = False) -> None:
        super().__init__()
        self.label, self.value, self.on_change = label, value, on_change
        self.default_rgb, self.allow_auto = default_rgb, allow_auto
        self.input = TextInput(value or "auto", self._commit, is_hex, 7)
        self.swatch = pygame.Rect(0, 0, 26, 22)
        self.auto_rect = pygame.Rect(0, 0, 22, 22)

    def _layout(self) -> None:
        r = self.rect
        lw = int(r.w * 0.36)
        self.swatch.topleft = (r.x + lw, r.centery - 11)
        right = r.right - (26 if self.allow_auto else 0)
        self.input.rect = pygame.Rect(self.swatch.right + 6, r.centery - 12, max(40, right - self.swatch.right - 6), 24)
        self.auto_rect.topleft = (r.right - 22, r.centery - 11)

    def rgb(self):
        if self.value:
            return hex_to_rgb(self.value)
        return self.default_rgb() if self.default_rgb else (128, 128, 128)

    def _commit(self, txt: str) -> None:
        self.value = normalize_hex(txt)
        self.input.text = self.value
        self.on_change(self.value)

    def _pick(self, rgb) -> None:
        self.value = rgb_to_hex(rgb)
        self.input.text = self.value
        self.on_change(self.value)

    def handle(self, e, app) -> bool:
        self._layout()
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.swatch.collidepoint(e.pos):
                app.popup = ColorPickerPopup(self.swatch, self.rgb(), self._pick, app)
                return True
            if self.allow_auto and self.auto_rect.collidepoint(e.pos):
                self.value = None
                self.input.text = "auto"
                self.on_change(None)
                return True
        return self.input.handle(e, app)

    def draw(self, s, app) -> None:
        self._layout()
        th = app.theme
        app.text(s, self.label, (self.rect.x, self.rect.centery), 15, anchor="midleft")
        pygame.draw.rect(s, self.rgb(), self.swatch, border_radius=4)
        pygame.draw.rect(s, th.text, self.swatch, 1, border_radius=4)
        if app.focus is not self.input and self.value is not None:
            self.input.text = self.value
        self.input.draw(s, app)
        if self.allow_auto:
            pygame.draw.rect(s, th.panel, self.auto_rect, border_radius=4)
            pygame.draw.rect(s, th.accent2, self.auto_rect, 1, border_radius=4)
            app.text(s, "A", self.auto_rect.center, 14, anchor="center")


class ListBox(Widget):
    def __init__(self, items: list[str], selected: int = -1, on_select=None, row_h: int = 28,
                 colors: dict[int, tuple] | None = None, font_size: int = 15) -> None:
        super().__init__()
        self.items, self.selected, self.on_select, self.row_h = items, selected, on_select, row_h
        self.colors, self.font_size, self.scroll = colors or {}, font_size, 0

    def _max_scroll(self) -> int:
        return max(0, len(self.items) * self.row_h - self.rect.h)

    def scroll_to(self, i: int) -> None:
        top, bot = i * self.row_h, (i + 1) * self.row_h
        if top < self.scroll:
            self.scroll = top
        elif bot > self.scroll + self.rect.h:
            self.scroll = bot - self.rect.h
        self.scroll = int(clamp(self.scroll, 0, self._max_scroll()))

    def handle(self, e, app) -> bool:
        if e.type == pygame.MOUSEWHEEL and self.rect.collidepoint(pygame.mouse.get_pos()):
            self.scroll = int(clamp(self.scroll - e.y * self.row_h * 2, 0, self._max_scroll()))
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            i = (e.pos[1] - self.rect.y + self.scroll) // self.row_h
            if 0 <= i < len(self.items):
                self.selected = i
                app.play("ui")
                if self.on_select:
                    self.on_select(i)
            return True
        return False

    def draw(self, s, app) -> None:
        th = app.theme
        pygame.draw.rect(s, th.panel, self.rect, border_radius=6)
        clip = s.get_clip()
        s.set_clip(self.rect.inflate(-2, -2))
        for i, it in enumerate(self.items):
            y = self.rect.y + i * self.row_h - self.scroll
            if y + self.row_h < self.rect.y or y > self.rect.bottom:
                continue
            if i == self.selected:
                pygame.draw.rect(s, mix(th.panel, th.accent2, 0.6), (self.rect.x + 2, y, self.rect.w - 4, self.row_h - 2),
                                 border_radius=4)
            app.text(s, it, (self.rect.x + 8, y + self.row_h // 2), self.font_size,
                     self.colors.get(i, th.text), "midleft")
        s.set_clip(clip)
        pygame.draw.rect(s, th.accent2, self.rect, 1, border_radius=6)


# ---------------------------------------------------------------- popups (modal)
class ColorPickerPopup:
    W, H = 232, 240

    def __init__(self, anchor: pygame.Rect, rgb, on_pick, app) -> None:
        self.h, self.s, self.v = colorsys.rgb_to_hsv(*[c / 255 for c in rgb])
        sw, sh = pygame.display.get_surface().get_size()
        x = int(clamp(anchor.x, 4, sw - self.W - 4))
        y = anchor.bottom + 4
        if y + self.H > sh - 4:
            y = max(4, anchor.y - self.H - 4)
        self.rect = pygame.Rect(x, y, self.W, self.H)
        self.sv = pygame.Rect(x + 10, y + 10, 180, 180)
        self.hue = pygame.Rect(x + 200, y + 10, 22, 180)
        self.on_pick, self.drag, self.closed = on_pick, None, False
        self._sv: tuple = (None, None)
        self._hue_surf = pygame.Surface((22, 180))
        for yy in range(180):
            r, g, b = colorsys.hsv_to_rgb(yy / 180, 1, 1)
            pygame.draw.line(self._hue_surf, (int(r * 255), int(g * 255), int(b * 255)), (0, yy), (22, yy))

    def _sv_surface(self) -> pygame.Surface:
        hq = int(self.h * 360)
        if self._sv[0] != hq:
            n = 30
            surf = pygame.Surface((n, n))
            for x in range(n):
                for y in range(n):
                    r, g, b = colorsys.hsv_to_rgb(hq / 360, x / (n - 1), 1 - y / (n - 1))
                    surf.set_at((x, y), (int(r * 255), int(g * 255), int(b * 255)))
            self._sv = (hq, pygame.transform.smoothscale(surf, (180, 180)))
        return self._sv[1]

    def _rgb(self):
        r, g, b = colorsys.hsv_to_rgb(self.h, self.s, self.v)
        return int(r * 255), int(g * 255), int(b * 255)

    def _apply(self, pos) -> None:
        if self.drag == "sv":
            self.s = clamp((pos[0] - self.sv.x) / 180, 0, 1)
            self.v = 1 - clamp((pos[1] - self.sv.y) / 180, 0, 1)
        elif self.drag == "hue":
            self.h = clamp((pos[1] - self.hue.y) / 180, 0, 0.999)
        self.on_pick(self._rgb())

    def handle(self, e, app) -> bool:
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.rect.collidepoint(e.pos):
                self.closed = True
            elif self.sv.collidepoint(e.pos):
                self.drag = "sv"
                self._apply(e.pos)
            elif self.hue.collidepoint(e.pos):
                self.drag = "hue"
                self._apply(e.pos)
        elif e.type == pygame.MOUSEMOTION and self.drag:
            self._apply(e.pos)
        elif e.type == pygame.MOUSEBUTTONUP:
            self.drag = None
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.closed = True
        return True

    def update(self, dt, app) -> None:
        pass

    def draw(self, s, app) -> None:
        th = app.theme
        pygame.draw.rect(s, th.panel, self.rect, border_radius=8)
        pygame.draw.rect(s, th.accent, self.rect, 2, border_radius=8)
        s.blit(self._sv_surface(), self.sv.topleft)
        s.blit(self._hue_surf, self.hue.topleft)
        pygame.draw.circle(s, (255, 255, 255), (self.sv.x + int(self.s * 180), self.sv.y + int((1 - self.v) * 180)), 6, 2)
        pygame.draw.rect(s, (255, 255, 255), (self.hue.x - 2, self.hue.y + int(self.h * 180) - 2, 26, 4), 2)
        cur = pygame.Rect(self.rect.x + 10, self.rect.y + 198, 40, 28)
        pygame.draw.rect(s, self._rgb(), cur, border_radius=4)
        app.text(s, rgb_to_hex(self._rgb()), (cur.right + 12, cur.centery), 16, anchor="midleft")


class Dialog:
    """Modal dialog with optional text input. Buttons: [(label, callback)]; first is the default."""

    def __init__(self, title: str, message: str, buttons, text_input: TextInput | None = None) -> None:
        self.title, self.message, self.input, self.closed = title, message, text_input, False
        self.buttons = [Button(lbl, self._wrap(cb), primary=(i == 0)) for i, (lbl, cb) in enumerate(buttons)]
        self.t = 0.0

    def _wrap(self, cb):
        def f() -> None:
            if self.closed:
                return
            self.closed = True
            if cb:
                cb()
        return f

    def _layout(self, app) -> pygame.Rect:
        sw, sh = pygame.display.get_surface().get_size()
        lines = wrap_text(app.font(16), self.message, 420)
        h = 60 + len(lines) * 22 + (46 if self.input else 0) + 70
        r = pygame.Rect(0, 0, 460, h)
        r.center = (sw // 2, sh // 2)
        self._lines = lines
        y = r.bottom - 54
        n = len(self.buttons)
        bw = (r.w - 40 - (n - 1) * 10) // n
        for i, b in enumerate(self.buttons):
            b.rect = pygame.Rect(r.x + 20 + i * (bw + 10), y, bw, 38)
        if self.input:
            self.input.rect = pygame.Rect(r.x + 20, r.y + 56 + len(lines) * 22, r.w - 40, 32)
        return r

    def handle(self, e, app) -> bool:
        self._layout(app)
        if self.input and self.input.handle(e, app):
            return True
        for b in self.buttons:
            if b.handle(e, app):
                return True
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not self.input:
                self.buttons[0].action()
            elif e.key == pygame.K_ESCAPE:
                self.closed = True
        return True

    def update(self, dt, app) -> None:
        self.t += dt
        for b in self.buttons:
            b.update(dt, app)

    def draw(self, s, app) -> None:
        th = app.theme
        r = self._layout(app)
        dim = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        dim.fill((0, 0, 0, int(170 * min(1, self.t / 0.15))))
        s.blit(dim, (0, 0))
        pygame.draw.rect(s, th.panel, r, border_radius=12)
        pygame.draw.rect(s, th.accent, r, 2, border_radius=12)
        app.text(s, self.title, (r.centerx, r.y + 24), 22, th.accent, "center", True)
        for i, ln in enumerate(self._lines):
            app.text(s, ln, (r.x + 20, r.y + 52 + i * 22), 16)
        if self.input:
            self.input.draw(s, app)
        for b in self.buttons:
            b.draw(s, app)


def confirm(app, title: str, message: str, on_yes, yes: str = "Yes", no: str = "Cancel") -> None:
    app.popup = Dialog(title, message, [(yes, on_yes), (no, None)])


def info(app, title: str, message: str) -> None:
    app.popup = Dialog(title, message, [("OK", None)])


def prompt(app, title: str, message: str, initial: str, on_ok, validator=None) -> None:
    inp = TextInput(initial, None, validator, 32)
    dlg = Dialog(title, message, [("OK", lambda: on_ok(inp.text.strip())), ("Cancel", None)], inp)
    inp.commit_on_blur = False
    inp.on_commit = lambda t: dlg.buttons[0].action()
    app.popup = dlg
    app.focus = inp
