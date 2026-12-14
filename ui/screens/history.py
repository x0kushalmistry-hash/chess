from __future__ import annotations
import time
import pygame
from ui.screens.base import Screen
from ui.widgets import Button, ListBox, confirm, info
from utils.helpers import export_pgn, fmt_duration


class HistoryScreen(Screen):
    title = "Game History"

    def __init__(self, app) -> None:
        super().__init__(app)
        self.rows: list[dict] = []
        self.list = ListBox([], -1, row_h=30)
        self.b_review = Button("Review", self.review, primary=True)
        self.b_export = Button("Export PGN", self.export)
        self.b_delete = Button("Delete", self.delete)
        self.widgets = [self.list, self.b_review, self.b_export, self.b_delete]

    def on_enter(self) -> None:
        self.rows = self.app.db.list_games(500)
        items = []
        for r in self.rows:
            ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(r.get("end_ts") or r.get("start_ts") or 0))
            mode = "AI " if r["mode"] == "ai" else "1v1"
            items.append(f"{ts} {mode} {(r['white'] or '')[:16]:<16} vs {(r['black'] or '')[:16]:<16} "
                         f"{r['result']:<8} {r['move_count']:>3}mv {fmt_duration(r.get('duration') or 0)}")
        self.list.items, self.list.selected, self.list.scroll = items, -1, 0

    def selected(self) -> dict | None:
        i = self.list.selected
        return self.rows[i] if 0 <= i < len(self.rows) else None

    def layout(self, w: int, h: int) -> None:
        self.list.rect = pygame.Rect(20, 66, w - 40, h - 66 - 70)
        for i, b in enumerate((self.b_review, self.b_export, self.b_delete)):
            b.rect = pygame.Rect(20 + i * 170, h - 54, 160, 40)
            b.enabled = self.selected() is not None

    def review(self) -> None:
        r = self.selected()
        if r:
            from ui.screens.review import ReviewScreen
            self.app.push(ReviewScreen(self.app, r))

    def export(self) -> None:
        r = self.selected()
        if r:
            p = export_pgn(r["pgn"] or "", f"game_{r['id']}_{r['white']}_vs_{r['black']}")
            info(self.app, "PGN exported", f"Saved to:\n{p}")

    def delete(self) -> None:
        r = self.selected()
        if r:
            def do() -> None:
                self.app.db.delete_game(r["id"])
                self.on_enter()
            confirm(self.app, "Delete game?", "This permanently removes the game from your history.", do, "Delete")

    def draw(self, s) -> None:
        super().draw(s)
        if not self.rows:
            w, h = s.get_size()
            self.app.text(s, "No games yet.", (w // 2, h // 2), 20, self.app.theme.text, "center")
