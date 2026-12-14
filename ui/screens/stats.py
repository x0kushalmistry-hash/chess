from __future__ import annotations
import time
import pygame
from config.themes import mix
from database.statistics import compute
from ui.screens.base import Screen
from utils.helpers import fmt_duration


class StatsScreen(Screen):
    title = "Statistics"

    def on_enter(self) -> None:
        self.rows = self.app.db.list_games(2000)
        self.st = compute(self.rows)

    def card(self, s, rect, title: str, lines: list[str]) -> None:
        app, th = self.app, self.app.theme
        pygame.draw.rect(s, th.panel, rect, border_radius=10)
        pygame.draw.rect(s, th.accent2, rect, 1, border_radius=10)
        app.text(s, title, (rect.x + 14, rect.y + 10), 17, th.accent, "topleft", True)
        for i, ln in enumerate(lines):
            app.text(s, ln, (rect.x + 14, rect.y + 40 + i * 22), 15)

    def draw(self, s) -> None:
        super().draw(s)
        app, th, st = self.app, self.app.theme, self.st
        w, h = s.get_size()
        if st["total"] == 0:
            app.text(s, "No games recorded yet. Play a game and come back!", (w // 2, h // 2), 20, th.text, "center")
            return
        cw, ch, x0, y0 = (w - 40 - 32) // 3, 170, 20, 70
        ai = st["ai"]
        self.card(s, pygame.Rect(x0, y0, cw, ch), "Overall (vs AI)", [
            f"Games: {ai['games']}", f"Wins {ai['wins']}  Losses {ai['losses']}  Draws {ai['draws']}",
            f"Win rate: {ai['win_pct']:.1f}%", f"Current streak: {st['current_streak']}", f"Best streak: {st['best_streak']}"])
        lo = st["local"]
        self.card(s, pygame.Rect(x0 + cw + 16, y0, cw, ch), "Local 1v1", [
            f"Games: {lo['games']}", f"White wins: {lo['white_wins']}", f"Black wins: {lo['black_wins']}",
            f"Draws: {lo['draws']}"])
        self.card(s, pygame.Rect(x0 + 2 * (cw + 16), y0, cw, ch), "Totals", [
            f"Recorded games: {st['total']}", f"Completed: {st['completed']}", f"Abandoned: {st['abandoned']}",
            f"Avg duration: {fmt_duration(st['avg_duration'])}", f"Avg moves: {st['avg_moves']:.1f}"])
        y1 = y0 + ch + 16
        lv = [f"{n:<17}{t['wins']}W {t['losses']}L {t['draws']}D ({t['win_pct']:.0f}%)" for n, t in st["by_level"].items()]
        self.card(s, pygame.Rect(x0, y1, cw + 60, 190), "By AI difficulty", lv or ["No AI games yet"])
        ac = st["as_color"]
        self.card(s, pygame.Rect(x0 + cw + 76, y1, cw - 60, 190), "As White / Black (vs AI)", [
            f"White: {ac['white']['wins']}W {ac['white']['losses']}L {ac['white']['draws']}D",
            f"Black: {ac['black']['wins']}W {ac['black']['losses']}L {ac['black']['draws']}D",
            "Rating: not implemented"])
        rec = []
        for r in st["recent"][:6]:
            ts = time.strftime("%m-%d %H:%M", time.localtime(r.get("end_ts") or r.get("start_ts") or 0))
            rec.append(f"{ts} {r['mode']:<5} {r['result']:<8} {r['move_count']}mv")
        self.card(s, pygame.Rect(x0 + 2 * (cw + 16), y1, cw, 190), "Recent games", rec)
        # win-rate bar
        if ai["games"]:
            bar = pygame.Rect(x0, y1 + 206, w - 40, 18)
            pygame.draw.rect(s, th.panel, bar, border_radius=6)
            tot = ai["games"]
            x = bar.x
            for n, col in ((ai["wins"], th.accent), (ai["draws"], th.text), (ai["losses"], th.check)):
                ww = int(bar.w * n / tot)
                pygame.draw.rect(s, col, (x, bar.y, ww, bar.h))
                x += ww
            pygame.draw.rect(s, th.accent2, bar, 1, border_radius=6)
            app.text(s, "Wins / Draws / Losses vs AI", (bar.x, bar.bottom + 6), 14)
