"""Time-based animation: easing, move animation, particles, falling code."""
from __future__ import annotations
import math
import random
import pygame
from config.themes import mix


def ease_out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * t)


def ease_out_back(t: float, amp: float = 1.0) -> float:
    c1 = 1.70158 * amp
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease(style: str, t: float, intensity: float) -> float:
    t = max(0.0, min(1.0, t))
    if style == "Glide":
        return ease_in_out(t)
    if style == "Bounce":
        return ease_out_back(t, 0.5 + intensity)
    if style == "Snap":
        return 1.0
    return ease_out_cubic(t)


def anim_time(settings, ap) -> float:
    """Duration for a piece move given settings + appearance. 0 = no animation."""
    if not settings.anim_ok:
        return 0.0
    base = settings.anim_duration * (0.6 + 0.4 * ap.anim_intensity)
    return {"Snap": 0.01, "Glide": base * 1.6, "Bounce": base * 1.25}.get(ap.anim_style, base)


class MoveAnimation:
    def __init__(self, src, dst, duration: float, style: str = "Slide", intensity: float = 1.0) -> None:
        self.src, self.dst = src, dst
        self.duration, self.t = max(duration, 1e-3), 0.0
        self.style, self.intensity = style, intensity

    def update(self, dt: float) -> None:
        self.t = min(self.duration, self.t + dt)

    @property
    def done(self) -> bool:
        return self.t >= self.duration

    def pos(self) -> tuple[float, float]:
        e = ease(self.style, self.t / self.duration, self.intensity)
        return (self.src[0] + (self.dst[0] - self.src[0]) * e, self.src[1] + (self.dst[1] - self.src[1]) * e)


class ParticleSystem:
    MAX = 500

    def __init__(self) -> None:
        self.p: list[list] = []      # x, y, vx, vy, age, life, color, size
        self.rings: list[list] = []  # x, y, r0, r1, age, life, color, width
        self._ov: pygame.Surface | None = None

    def burst(self, x, y, color, n=18, speed=170, life=0.6, size=3) -> None:
        for _ in range(min(n, self.MAX - len(self.p))):
            a, v = random.uniform(0, 2 * math.pi), random.uniform(0.3, 1) * speed
            self.p.append([x, y, math.cos(a) * v, math.sin(a) * v, 0.0, life * random.uniform(0.7, 1.2), color, size])

    def trail(self, x, y, color) -> None:
        if len(self.p) < self.MAX:
            self.p.append([x + random.uniform(-4, 4), y + random.uniform(-4, 4), 0, 0, 0.0, 0.4, color, 3])

    def ring(self, x, y, color, r0, r1, life=0.7, width=3) -> None:
        self.rings.append([x, y, r0, r1, 0.0, life, color, width])

    def update(self, dt: float) -> None:
        for q in self.p:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[2] *= 0.96
            q[3] *= 0.96
            q[4] += dt
        self.p = [q for q in self.p if q[4] < q[5]]
        for r in self.rings:
            r[4] += dt
        self.rings = [r for r in self.rings if r[4] < r[5]]

    def draw(self, s: pygame.Surface) -> None:
        if not self.p and not self.rings:
            return
        if self._ov is None or self._ov.get_size() != s.get_size():
            self._ov = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        self._ov.fill((0, 0, 0, 0))
        for x, y, _, _, age, life, col, size in self.p:
            a = int(255 * (1 - age / life))
            pygame.draw.circle(self._ov, (*col, a), (int(x), int(y)), max(1, int(size * (1 - age / life) + 1)))
        for x, y, r0, r1, age, life, col, w in self.rings:
            k = age / life
            pygame.draw.circle(self._ov, (*col, int(255 * (1 - k))), (int(x), int(y)), int(r0 + (r1 - r0) * k), w)
        s.blit(self._ov, (0, 0))


def particle_count(base: int, settings, theme) -> int:
    return int(base * settings.particles * theme.particle_density * 2.8)


class MatrixRain:
    GLYPHS = "01<>+=*#$%&|:"

    def __init__(self, font: pygame.font.Font, color) -> None:
        self.font, self.color = font, color
        self.cell = max(8, font.get_height())
        self.cols: list[list[float]] = []
        self._n = 0
        self._cache: dict[str, pygame.Surface] = {}

    def _glyph(self, ch: str) -> pygame.Surface:
        if ch not in self._cache:
            self._cache[ch] = self.font.render(ch, True, self.color)
        return self._cache[ch]

    def resize(self, w: int) -> None:
        n = max(1, w // self.cell)
        if n != self._n:
            self._n = n
            self.cols = [[random.uniform(-40, 0), random.uniform(6, 16)] for _ in range(n)]

    def update(self, dt: float, h: int) -> None:
        rows = h / self.cell
        for c in self.cols:
            c[0] += c[1] * dt
            if c[0] > rows + 12:
                c[0], c[1] = random.uniform(-20, 0), random.uniform(6, 16)

    def draw(self, s: pygame.Surface, alpha: int = 55) -> None:
        for i, (y, _) in enumerate(self.cols):
            for j in range(10):
                row = int(y) - j
                if row < 0:
                    continue
                g = self._glyph(self.GLYPHS[(i * 7 + row * 3) % len(self.GLYPHS)])
                g.set_alpha(max(0, int(alpha * (1 - j / 10))))
                s.blit(g, (i * self.cell, row * self.cell))


def make_pattern(size, theme, kind: str) -> pygame.Surface:
    """Static background pattern surface (grid / dots)."""
    surf = pygame.Surface(size)
    surf.fill(theme.background)
    col = mix(theme.background, theme.accent2, 0.22)
    w, h = size
    if kind == "grid":
        for x in range(0, w, 44):
            pygame.draw.line(surf, col, (x, 0), (x, h))
        for y in range(0, h, 44):
            pygame.draw.line(surf, col, (0, y), (w, y))
    elif kind == "dots":
        for x in range(0, w, 30):
            for y in range(0, h, 30):
                surf.set_at((x, y), col)
                surf.set_at((x + 1, y), col)
    return surf
