"""Procedurally generated sound effects (original, no asset files). Safe when audio is unavailable."""
from __future__ import annotations
import math
import random
from array import array
import pygame

RATE = 22050
RECIPES: dict[str, list[tuple[float, int, float, str]]] = {
    "move": [(180, 70, .5, "sine"), (120, 60, .4, "sine")],
    "capture": [(0, 45, .6, "noise"), (140, 90, .5, "sine")],
    "check": [(660, 90, .4, "sine"), (880, 150, .4, "sine")],
    "castle": [(200, 50, .5, "sine"), (0, 30, 0, "sine"), (260, 60, .5, "sine")],
    "promote": [(523, 70, .4, "sine"), (659, 70, .4, "sine"), (784, 70, .4, "sine"), (1047, 170, .4, "sine")],
    "win": [(523, 110, .4, "sine"), (659, 110, .4, "sine"), (784, 110, .4, "sine"), (1047, 320, .4, "sine")],
    "lose": [(392, 170, .4, "sine"), (330, 170, .4, "sine"), (262, 340, .4, "sine")],
    "draw": [(440, 150, .35, "sine"), (440, 220, .35, "sine")],
    "ui": [(900, 35, .25, "sine")],
    "illegal": [(110, 90, .4, "square")],
}


def _synth(recipe) -> bytes:
    buf = array("h")
    for freq, ms, vol, kind in recipe:
        n = int(RATE * ms / 1000)
        for i in range(n):
            env = (1 - i / n) ** 2
            if kind == "noise":
                v = random.uniform(-1, 1)
            elif kind == "square":
                v = 1.0 if math.sin(2 * math.pi * freq * i / RATE) >= 0 else -1.0
            else:
                v = math.sin(2 * math.pi * freq * i / RATE)
            buf.append(int(32767 * vol * env * v))
    return buf.tobytes()


class Sounds:
    def __init__(self) -> None:
        self.ok = False
        self.snd: dict[str, pygame.mixer.Sound] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 1, 512)
            self.snd = {name: pygame.mixer.Sound(buffer=_synth(r)) for name, r in RECIPES.items()}
            self.ok = True
        except Exception:  # noqa: BLE001  (no audio device etc: game works muted)
            self.ok = False

    def play(self, name: str, settings) -> None:
        if self.ok and settings.sound and name in self.snd:
            s = self.snd[name]
            s.set_volume(settings.volume)
            s.play()
