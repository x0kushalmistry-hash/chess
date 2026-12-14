from __future__ import annotations
import io
import json
import math
import chess
import chess.pgn
import pygame
from config.themes import mix
from engine.manager import INSTALL_HELP
from game.analysis import classify, clamp_cp, summarize
from ui.boardview import BoardView
from ui.screens.base import Screen
from ui.widgets import Button, ListBox, info
from utils.helpers import export_pgn

TAG_MARK = {"inaccuracy": "?!", "mistake": "?", "blunder": "??"}
TAG_COLOR = {"inaccuracy": (240, 220, 80), "mistake": (255, 160, 40), "blunder": (255, 70, 70)}


class ReviewScreen(Screen):
    title = "Game Review"

    def __init__(self, app, row: dict) -> None:
        super().__init__(app)
        self.row, self.view = row, BoardView()
        self.error = None
        g = chess.pgn.read_game(io.StringIO(row.get("pgn") or ""))
        self.boards, self.moves, self.sans = [chess.Board()], [], []
        if g is None:
            self.error = "This game has no readable PGN."
        else:
            b = g.board()
            self.boards = [b.copy()]
            for mv in g.mainline_moves():
                self.sans.append(b.san(mv))
                b.push(mv)
                self.moves.append(mv)
                self.boards.append(b.copy())
        self.evals = self.bests = None
        try:
            a = json.loads(row["analysis"]) if row.get("analysis") else None
            if a and len(a["evals"]) == len(self.moves) + 1:
                self.evals, self.bests = a["evals"], a["bests"]
        except Exception:  # noqa: BLE001
            pass
        self.tags = classify(self.evals) if self.evals else []
        self.cursor = len(self.moves)
        self.atoken = None
        self.graph = pygame.Rect(0, 0, 10, 10)
        self.list = ListBox([], self.cursor - 1, lambda i: self.goto(i + 1), row_h=24)
        self.nav = [Button("|<", lambda: self.goto(0)), Button("<", lambda: self.goto(self.cursor - 1)),
                    Button(">", lambda: self.goto(self.cursor + 1)), Button(">|", lambda: self.goto(len(self.moves)))]
        self.b_an = Button("Analyse (Stockfish)", self.analyse, primary=True)
        self.b_exp = Button("Export PGN", self.export)
        self.widgets = [self.list] + self.nav + [self.b_an, self.b_exp]
        self.rebuild_list()

    def rebuild_list(self) -> None:
        items, colors = [], {}
        for i, san in enumerate(self.sans):
            tag = self.tags[i] if i < len(self.tags) else None
            items.append(f"{i // 2 + 1}{'.' if i % 2 == 0 else '...'} {san}{TAG_MARK.get(tag, '')}")
            if tag:
                colors[i] = TAG_COLOR[tag]
        self.list.items, self.list.colors = items, colors

    def goto(self, i: int) -> None:
        self.cursor = max(0, min(len(self.moves), i))
        self.list.selected = self.cursor - 1
        if self.cursor > 0:
            self.list.scroll_to(self.cursor - 1)

    def analyse(self) -> None:
        if not self.app.engine.using_stockfish:
            info(self.app, "Analysis needs Stockfish", INSTALL_HELP)
            return
        self.atoken = self.app.engine.request_analysis([m.uci() for m in self.moves])

    def export(self) -> None:
        r = self.row
        p = export_pgn(r.get("pgn") or "", f"game_{r['id']}_{r['white']}_vs_{r['black']}")
        info(self.app, "PGN exported", f"Saved to:\n{p}")

    def layout(self, w: int, h: int) -> None:
        sq = int(max(24, min((w - 400) // 8, (h - 70) // 8)))
        ox, oy = 50, 66 + max(0, (h - 66 - 8 * sq) // 2 - 10)
        self.view.set(ox, oy, sq, False)
        px = ox + 8 * sq + 24
        pw = w - px - 20
        self.graph = pygame.Rect(px, oy + 52, pw, 100)
        ny = self.graph.bottom + 58
        for i, b in enumerate(self.nav):
            b.rect = pygame.Rect(px + i * (pw // 4), ny, pw // 4 - 6, 34)
        by = oy + 8 * sq - 40
        self.b_an.rect = pygame.Rect(px, by, pw // 2 + 20, 38)
        self.b_exp.rect = pygame.Rect(px + pw // 2 + 28, by, pw - pw // 2 - 28, 38)
        self.list.rect = pygame.Rect(px, ny + 44, pw, max(40, by - 8 - (ny + 44)))

    def update(self, dt: float) -> None:
        super().update(dt)
        msg = self.app.engine.poll()
        if msg and msg[1] == self.atoken and self.atoken is not None:
            if msg[0] == "analysis":
                self.evals, self.bests = msg[2], msg[3]
                self.tags = classify(self.evals)
                self.rebuild_list()
                self.app.db.set_analysis(self.row["id"], json.dumps({"evals": self.evals, "bests": self.bests}))
                self.atoken = None
            elif msg[0] == "analysis_error":
                self.atoken = None
                info(self.app, "Analysis failed", msg[2])

    def handle(self, e) -> bool:
        if e.type == pygame.KEYDOWN:
            k = {pygame.K_LEFT: self.cursor - 1, pygame.K_RIGHT: self.cursor + 1, pygame.K_HOME: 0,
                 pygame.K_END: len(self.moves)}.get(e.key)
            if k is not None:
                self.goto(k)
                return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.evals and self.graph.collidepoint(e.pos):
            n = len(self.moves)
            self.goto(round((e.pos[0] - self.graph.x) / max(1, self.graph.w) * n))
            return True
        return super().handle(e)

    def draw(self, s) -> None:
        super().draw(s)
        app, th, v = self.app, self.app.theme, self.view
        r = self.row
        board = self.boards[self.cursor]
        last = self.moves[self.cursor - 1] if self.cursor > 0 else None
        v.draw_squares(s, app, th, last, None, board.king(board.turn) if board.is_check() else None, 170, True)
        v.draw_pieces(s, board, th, app.character)
        if self.bests and self.bests[self.cursor]:
            try:
                mv = chess.Move.from_uci(self.bests[self.cursor])
                if mv in board.legal_moves:
                    v.draw_arrow(s, mv.from_square, mv.to_square, th.accent)
            except ValueError:
                pass
        x, y, sq = v.ox, v.oy, v.size
        if self.evals:  # evaluation bar
            share = 1 / (1 + math.exp(-self.evals[self.cursor] / 400))
            bar = pygame.Rect(x - 22, y, 14, 8 * sq)
            pygame.draw.rect(s, th.black_piece, bar)
            pygame.draw.rect(s, th.white_piece, (bar.x, bar.bottom - int(bar.h * share), bar.w, int(bar.h * share)))
            pygame.draw.rect(s, th.accent2, bar, 1)
        px = self.graph.x
        app.text(s, f"{r['white']} vs {r['black']}", (px, y), 18, th.accent, "topleft", True)
        app.text(s, f"Result {r['result']} ({(r.get('termination') or '').replace('_', ' ')})", (px, y + 24), 14)
        g = self.graph
        pygame.draw.rect(s, th.panel, g, border_radius=6)
        pygame.draw.rect(s, th.accent2, g, 1, border_radius=6)
        if self.evals:
            n = len(self.moves)
            pts = [(g.x + g.w * i / max(1, n), g.centery - clamp_cp(e) / 1000 * (g.h / 2 - 4) ) for i, e in enumerate(self.evals)]
            pygame.draw.line(s, th.accent2, (g.x, g.centery), (g.right, g.centery))
            if len(pts) > 1:
                pygame.draw.lines(s, th.accent, False, pts, 2)
            cx = g.x + g.w * self.cursor / max(1, n)
            pygame.draw.line(s, th.text, (cx, g.y), (cx, g.bottom))
            cur = self.evals[self.cursor] / 100
            sg = summarize(self.tags)
            best = ""
            if self.bests and self.bests[self.cursor]:
                try:
                    best = " | best: " + board.san(chess.Move.from_uci(self.bests[self.cursor]))
                except Exception:  # noqa: BLE001
                    pass
            app.text(s, f"Eval {cur:+.2f}{best}", (g.x, g.bottom + 6), 14)
            for i, c in enumerate(("white", "black")):
                d = sg[c]
                app.text(s, f"{c.title()}: {d['inaccuracy']} inacc, {d['mistake']} mistakes, {d['blunder']} blunders",
                         (g.x, g.bottom + 22 + i * 16), 13)
        else:
            app.text(s, "No engine analysis yet. Click 'Analyse' (needs Stockfish).", (g.x + 8, g.centery), 13,
                     th.text, "midleft")
        if self.atoken is not None:
            i, n = app.engine.progress
            pr = pygame.Rect(g.x, g.bottom + 40, g.w, 8)
            pygame.draw.rect(s, th.panel, pr)
            pygame.draw.rect(s, th.accent, (pr.x, pr.y, int(pr.w * i / max(1, n)), pr.h))
            app.text(s, f"Analysing {i}/{n}", (pr.x, pr.y - 16), 13)
        if self.error:
            app.text(s, self.error, (v.ox, v.oy - 22), 16, th.check)
