"""Chess clock with increment. Time-based (driven by dt), base 0 = unlimited."""
from __future__ import annotations


class ChessClock:
    def __init__(self, base_seconds: int, increment: int = 0) -> None:
        self.unlimited = base_seconds <= 0
        self.inc = increment
        self.remaining = {True: float(base_seconds), False: float(base_seconds)}
        self.active: bool | None = True  # side whose clock runs
        self.flagged: bool | None = None

    def tick(self, dt: float) -> None:
        if self.unlimited or self.active is None or self.flagged is not None:
            return
        self.remaining[self.active] -= dt
        if self.remaining[self.active] <= 0:
            self.remaining[self.active] = 0.0
            self.flagged = self.active

    def on_move(self, mover: bool) -> None:
        """Mover finished a move: add increment and hand the clock to the opponent."""
        if not self.unlimited and self.flagged is None:
            self.remaining[mover] += self.inc
        self.active = not mover

    def stop(self) -> None:
        self.active = None

    def seconds(self, color: bool) -> float | None:
        return None if self.unlimited else self.remaining[color]
