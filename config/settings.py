"""Application settings (persisted as JSON in SQLite)."""
from __future__ import annotations
from dataclasses import dataclass, asdict, fields


@dataclass
class Settings:
    sound: bool = True
    volume: float = 0.6
    reduced_motion: bool = False
    performance_mode: bool = False
    particles: float = 0.6
    rain: bool = True
    fx_trail: bool = True
    fx_capture: bool = True
    fx_select: bool = True
    fx_check: bool = True
    fx_mate: bool = True
    anim_duration: float = 0.22
    show_legal: bool = True
    show_coords: bool = True
    stockfish_path: str = ""
    ai_think_ms: int = 800
    player1: str = "Player 1"
    player2: str = "Player 2"

    @property
    def anim_ok(self) -> bool:
        return not self.reduced_motion

    @property
    def particles_ok(self) -> bool:
        return not self.reduced_motion and not self.performance_mode

    def fx(self, name: str) -> bool:
        """Is the named effect (trail, capture, select, check, mate) active?"""
        flag = getattr(self, "fx_" + name)
        if name in ("trail", "capture", "mate"):
            return flag and self.particles_ok
        return flag and self.anim_ok

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d) -> "Settings":
        s = Settings()
        if not isinstance(d, dict):
            return s
        for f in fields(Settings):
            if f.name not in d:
                continue
            v, cur = d[f.name], getattr(s, f.name)
            if isinstance(cur, bool) and isinstance(v, bool):
                setattr(s, f.name, v)
            elif isinstance(cur, float) and isinstance(v, (int, float)) and not isinstance(v, bool):
                setattr(s, f.name, float(min(5.0, max(0.0, v))))
            elif isinstance(cur, int) and not isinstance(cur, bool) and isinstance(v, int) and not isinstance(v, bool):
                setattr(s, f.name, max(50, min(60000, v)))
            elif isinstance(cur, str) and isinstance(v, str):
                setattr(s, f.name, v[:260])
        s.volume = min(1.0, s.volume)
        s.particles = min(1.0, s.particles)
        return s
