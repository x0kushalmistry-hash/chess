from __future__ import annotations
from ui.screens.base import Screen
from utils.helpers import data_dir


class AboutScreen(Screen):
    title = "About"

    def draw(self, s) -> None:
        super().draw(s)
        app, th = self.app, self.app.theme
        e = app.engine
        lines = [
            ("MATRIX CHESS", 30, th.accent),
            ("A native Python + Pygame desktop chess game.", 16, th.text),
            ("", 10, th.text),
            ("Rules: python-chess  |  AI: Stockfish (UCI) with built-in fallback", 15, th.text),
            ("Data: SQLite  |  Sounds: generated in code  |  Pieces: original vector art", 15, th.text),
            ("", 10, th.text),
            (f"Engine: {e.status}", 15, th.accent),
            (f"Data folder: {data_dir()}", 15, th.text),
            ("", 10, th.text),
            ("Honest status:", 16, th.accent),
            ("- Difficulty levels are engine settings, not calibrated Elo ratings.", 14, th.text),
            ("- Online multiplayer is NOT implemented (architecture is ready for it).", 14, th.text),
            ("- Rating system is NOT implemented; analysis needs Stockfish.", 14, th.text),
            ("- Draw offers vs AI are accepted by a simple material rule.", 14, th.text),
        ]
        y = 90
        for t, sz, c in lines:
            app.text(s, t, (60, y), sz, c, "topleft", sz > 20)
            y += sz + 10
