from __future__ import annotations
import math
import time
import uuid
import chess
import pygame
from animation.effects import MoveAnimation, ParticleSystem, anim_time, ease_out_cubic, particle_count
from config.themes import mix
from game.chess_game import ChessGame
from game.clocks import ChessClock
from ui.boardview import BoardView
from ui.pieces import piece_surface
from ui.screens.base import Screen
from ui.widgets import Button, confirm, info
from utils.helpers import export_pgn, fmt_clock

TERM_TEXT = {"checkmate": "by checkmate", "stalemate": "stalemate", "insufficient_material": "insufficient material",
             "seventyfive_moves": "75-move rule", "fivefold_repetition": "fivefold repetition",
             "fifty_moves": "50-move rule", "threefold_repetition": "threefold repetition",
             "resignation": "by resignation", "timeout": "on time", "agreement": "by agreement",
             "abandoned": "abandoned"}


class GameScreen(Screen):
    has_back = False

    def __init__(self, app, cfg: dict) -> None:
        super().__init__(app)
        self.cfg = cfg
        self.game = ChessGame()
        self.clock = ChessClock(cfg["base"], cfg["inc"])
        self.view = BoardView()
        self.fx = ParticleSystem()
        self.human = cfg["human"]
        self.flipped = self.human is False
        self.sel: int | None = None
        self.targets: list[int] = []
        self.sel_t = 0.0
        self.anim = None
        self.pending_flip = False
        self.drag_from: int | None = None
        self.drag_start = (0, 0)
        self.drag_pos = (0, 0)
        self.dragging = False
        self.promo: tuple[int, int] | None = None
        self.promo_rects: list[tuple[pygame.Rect, int]] = []
        self.result: tuple[str, str] | None = None
        self.over_t = 0.0
        self.paused = False
        self.uuid = uuid.uuid4().hex
        self.start_ts = time.time()
        self.play_time = 0.0
        self.saved_id: int | None = None
        self.ai_token: int | None = None
        self.ai_wait = 0.0
        self.msg, self.msg_t = "", 0.0
        self.mate_sq: int | None = None
        self.mate_n, self.mate_t = 0, 0.0
        self.t = 0.0
        self.panel = pygame.Rect(0, 0, 10, 10)
        self.b_resign = Button("Resign", self.do_resign)
        self.b_draw = Button("Draw", self.do_draw)
        self.b_flip = Button("Flip", self.do_flip)
        self.b_undo = Button("Undo", self.do_undo)
        self.b_pause = Button("Pause", self.do_pause)
        self.b_new = Button("New", self.do_restart)
        self.widgets = [self.b_resign, self.b_draw, self.b_flip, self.b_undo, self.b_pause, self.b_new]
        self.pause_btns = [Button("Resume", self.do_pause, primary=True), Button("Restart", self.do_restart),
                           Button("Main Menu", self.app.home)]
        self.over_btns = [Button("Rematch", self.do_rematch, primary=True), Button("Review", self.do_review),
                          Button("Export PGN", self.do_export), Button("Main Menu", self.app.home)]

    # ------------------------------------------------------------ helpers
    @property
    def ai_mode(self) -> bool:
        return self.cfg["mode"] == "ai"

    def human_turn(self) -> bool:
        return not self.ai_mode or self.game.board.turn == self.human

    def say(self, m: str) -> None:
        self.msg, self.msg_t = m, 3.0

    def on_leave(self) -> None:
        if not self.result:
            self.app.engine.cancel()
            self.save()

    def pgn_text(self) -> str:
        res, term = self.result if self.result else ("*", "abandoned")
        return self.game.to_pgn(self.cfg["white"], self.cfg["black"], res, term, time.strftime("%Y.%m.%d"))

    def save(self) -> None:
        if self.saved_id is not None or not self.game.board.move_stack:
            return
        res, term = self.result if self.result else ("*", "abandoned")
        rec = dict(uuid=self.uuid, white=self.cfg["white"], black=self.cfg["black"], mode=self.cfg["mode"],
                   ai_level=self.cfg.get("level_name"),
                   human_color=None if self.human is None else ("white" if self.human else "black"),
                   start_ts=self.start_ts, end_ts=time.time(), result=res, termination=term,
                   time_control=self.cfg["tc_name"], move_count=(len(self.game.board.move_stack) + 1) // 2,
                   pgn=self.pgn_text(), final_fen=self.game.board.fen(), duration=self.play_time)
        try:
            self.saved_id = self.app.db.save_game(rec)
        except Exception as ex:  # noqa: BLE001
            self.say(f"Could not save game: {ex}")

    # ------------------------------------------------------------ actions
    def do_flip(self) -> None:
        self.flipped = not self.flipped

    def do_pause(self) -> None:
        if not self.result:
            self.paused = not self.paused

    def do_restart(self) -> None:
        self.app.replace(GameScreen(self.app, dict(self.cfg)))

    def do_rematch(self) -> None:
        c = dict(self.cfg)
        c["white"], c["black"] = self.cfg["black"], self.cfg["white"]
        if self.ai_mode:
            c["human"] = not self.human
        self.app.replace(GameScreen(self.app, c))

    def do_review(self) -> None:
        if self.saved_id is None:
            return
        row = self.app.db.get_game(self.saved_id)
        if row:
            from ui.screens.review import ReviewScreen
            self.app.push(ReviewScreen(self.app, row))

    def do_export(self) -> None:
        p = export_pgn(self.pgn_text(), f"game_{self.saved_id or 'unsaved'}_{self.cfg['white']}_vs_{self.cfg['black']}")
        info(self.app, "PGN exported", f"Saved to:\n{p}")

    def do_resign(self) -> None:
        loser = self.human if self.ai_mode else self.game.board.turn
        name = self.cfg["white"] if loser else self.cfg["black"]
        confirm(self.app, "Resign?", f"{name} resigns the game?",
                lambda: self.finish("0-1" if loser else "1-0", "resignation"), "Resign")

    def do_draw(self) -> None:
        b = self.game.board
        if self.ai_mode:
            from engine.basic_engine import material_cp
            ai_color = not self.human
            if material_cp(b, ai_color) <= 100:
                self.finish("1/2-1/2", "agreement")
            else:
                self.say("The engine declined your draw offer.")
        else:
            offerer = self.cfg["white"] if b.turn else self.cfg["black"]
            other = self.cfg["black"] if b.turn else self.cfg["white"]
            from ui.widgets import Dialog
            self.app.popup = Dialog("Draw offer", f"{offerer} offers a draw. {other}, do you accept?",
                                    [("Accept", lambda: self.finish("1/2-1/2", "agreement")), ("Decline", None)])

    def do_undo(self) -> None:
        if self.result or not self.clock.unlimited or not self.game.board.move_stack:
            return
        self.app.engine.cancel()
        self.ai_token = None
        self.anim = None
        n = 1
        if self.ai_mode and self.game.board.turn == self.human and len(self.game.board.move_stack) >= 2:
            n = 2
        for _ in range(n):
            self.game.undo()
        self.clock.active = self.game.board.turn
        self.sel, self.targets = None, []

    # ------------------------------------------------------------ move flow
    def attempt(self, src: int, dst: int, animate: bool) -> None:
        b = self.game.board
        p = b.piece_at(src)
        if p and p.piece_type == chess.PAWN and chess.square_rank(dst) in (0, 7) \
                and chess.Move(src, dst, promotion=chess.QUEEN) in b.legal_moves:
            self.promo = (src, dst)
            return
        mv = chess.Move(src, dst)
        if mv in b.legal_moves:
            self.commit(mv, animate)
        else:
            self.app.play("illegal")
        self.sel, self.targets = None, []

    def commit(self, move: chess.Move, animate: bool) -> None:
        app, st, th = self.app, self.app.settings, self.app.theme
        b = self.game.board
        mover, piece = b.turn, b.piece_at(move.from_square)
        cap, castle = b.is_capture(move), b.is_castling(move)
        a, z = self.view.center(move.from_square), self.view.center(move.to_square)
        self.game.apply(move)
        after = self.game.board
        ap = app.character.get(piece.color, piece.piece_type)
        dur = anim_time(st, ap) if animate else 0.0
        if dur > 0:
            self.anim = (MoveAnimation(a, z, dur, ap.anim_style, ap.anim_intensity), move.to_square, piece, ap)
        self.clock.on_move(mover)
        self.sel, self.targets, self.promo = None, [], None
        if after.is_checkmate():
            snd = None
        elif after.is_check():
            snd = "check"
        elif move.promotion:
            snd = "promote"
        elif castle:
            snd = "castle"
        elif cap:
            snd = "capture"
        else:
            snd = "move"
        if snd:
            app.play(snd)
        if cap and st.fx("capture"):
            self.fx.burst(z[0], z[1], th.accent, particle_count(24, st, th))
        if after.is_check():
            k = after.king(after.turn)
            if k is not None and st.fx("check") and not after.is_checkmate():
                kx, ky = self.view.center(k)
                self.fx.ring(kx, ky, th.check, self.view.size * 0.3, self.view.size * 1.3)
            if after.is_checkmate() and st.fx("mate"):
                self.mate_sq, self.mate_n, self.mate_t = k, 0, 0.0
        if self.cfg.get("auto_flip") and not self.ai_mode:
            self.pending_flip = True
            if self.anim is None:
                self.flipped, self.pending_flip = not self.flipped, False
        out = self.game.outcome()
        if out:
            self.finish(*out)

    def finish(self, result: str, term: str) -> None:
        if self.result:
            return
        self.result = (result, term)
        self.clock.stop()
        self.app.engine.cancel()
        self.ai_token = None
        self.over_t = 0.0
        self.sel, self.targets, self.promo = None, [], None
        if result == "1/2-1/2":
            snd = "draw"
        elif self.ai_mode:
            snd = "win" if (result == "1-0") == self.human else "lose"
        else:
            snd = "win"
        self.app.play(snd)
        self.save()

    # ------------------------------------------------------------ layout / update
    def layout(self, w: int, h: int) -> None:
        sq = int(max(24, min((w - 330) // 8, (h - 48) // 8)))
        ox, oy = 24, (h - 8 * sq) // 2
        self.view.set(ox, oy, sq, self.flipped)
        px = ox + 8 * sq + 24
        self.panel = pygame.Rect(px, oy, w - px - 16, 8 * sq)
        bw, bh = (self.panel.w - 24 - 16) // 3, 34
        by = self.panel.bottom - 12 - 2 * bh - 8
        for i, b in enumerate(self.widgets):
            b.rect = pygame.Rect(self.panel.x + 12 + (i % 3) * (bw + 8), by + (i // 3) * (bh + 8), bw, bh)
        over = bool(self.result)
        self.b_resign.enabled = not over
        self.b_draw.enabled = not over and self.human_turn()
        self.b_undo.enabled = not over and self.clock.unlimited and bool(self.game.board.move_stack)
        self.b_pause.enabled = not over
        self.b_pause.label = "Resume" if self.paused else "Pause"
        self.b_new.label = "Restart"
        cx, cy = self.view.rect().center
        pw = min(8 * sq - 30, 340)
        for i, b in enumerate(self.pause_btns):
            b.rect = pygame.Rect(cx - pw // 2, cy - 50 + i * 52, pw, 42)
        r = self.over_rect()
        bw2 = (r.w - 40) // 2
        for i, b in enumerate(self.over_btns):
            b.rect = pygame.Rect(r.x + 15 + (i % 2) * (bw2 + 10), r.bottom - 100 + (i // 2) * 46, bw2, 38)
        self.over_btns[1].enabled = self.saved_id is not None

    def over_rect(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, min(8 * self.view.size - 30, 440), 250)
        r.center = self.view.rect().center
        return r

    def update(self, dt: float) -> None:
        super().update(dt)
        for b in self.pause_btns + self.over_btns:
            b.update(dt, self.app)
        st, th = self.app.settings, self.app.theme
        self.t += dt
        self.msg_t = max(0.0, self.msg_t - dt)
        self.fx.update(dt)
        self.sel_t += dt
        if self.result:
            self.over_t += dt
        if self.app.popup is not None or self.paused:
            return
        if self.anim:
            a, _, _, ap = self.anim
            a.update(dt)
            if ap.trail and st.fx("trail"):
                self.fx.trail(*a.pos(), th.accent)
            if a.done:
                self.anim = None
                if self.pending_flip:
                    self.flipped, self.pending_flip = not self.flipped, False
        if self.mate_sq is not None:
            self.mate_t += dt
            if self.mate_t >= 0.4 * self.mate_n and self.mate_n < 5:
                x, y = self.view.center(self.mate_sq)
                self.fx.ring(x, y, th.check, self.view.size * 0.3, self.view.size * (1.6 + 0.3 * self.mate_n), 0.9, 4)
                self.mate_n += 1
        if self.result:
            return
        self.play_time += dt
        self.clock.tick(dt)
        if self.clock.flagged is not None:
            loser = self.clock.flagged
            if self.game.board.has_insufficient_material(not loser):
                self.finish("1/2-1/2", "timeout")
            else:
                self.finish("0-1" if loser else "1-0", "timeout")
            return
        if self.ai_mode and self.game.board.turn != self.human and not self.anim and self.promo is None:
            if self.ai_token is None:
                self.ai_wait += dt
                if self.ai_wait > 0.3:
                    self.ai_token = self.app.engine.request_move(self.game.board, self.cfg["level"], self.cfg["think_ms"])
                    self.ai_wait = 0.0
        msg = self.app.engine.poll()
        if msg and msg[0] == "move" and msg[1] == self.ai_token:
            self.ai_token = None
            if msg[2] in self.game.board.legal_moves:
                self.commit(msg[2], True)

    # ------------------------------------------------------------ input
    def handle(self, e) -> bool:
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                if self.promo:
                    self.promo = None
                elif not self.result:
                    self.paused = not self.paused
                return True
            if e.key == pygame.K_f:
                self.do_flip()
                return True
            if e.key == pygame.K_u:
                self.do_undo()
                return True
        if self.result and self.over_t > 0.3:
            for b in self.over_btns:
                if b.handle(e, self.app):
                    return True
            return True
        if self.paused:
            for b in self.pause_btns:
                if b.handle(e, self.app):
                    return True
            return True
        if self.promo:
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for r, pt in self.promo_rects:
                    if r.collidepoint(e.pos):
                        src, dst = self.promo
                        self.promo = None
                        self.commit(chess.Move(src, dst, promotion=pt), False)
                        return True
                self.promo = None
            return True
        if super().handle(e):
            return True
        if self.anim or not self.human_turn():
            return False
        b = self.game.board
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 3:
            self.sel, self.targets = None, []
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            sq = self.view.sq_at(e.pos)
            if sq is None:
                self.sel, self.targets = None, []
            elif self.sel is not None and sq in self.targets:
                self.attempt(self.sel, sq, True)
            elif self.game.is_own_piece(sq):
                self.sel, self.targets, self.sel_t = sq, self.game.legal_targets(sq), 0.0
                self.drag_from, self.drag_start, self.drag_pos, self.dragging = sq, e.pos, e.pos, False
                self.app.play("ui")
            else:
                self.sel, self.targets = None, []
        elif e.type == pygame.MOUSEMOTION and self.drag_from is not None:
            self.drag_pos = e.pos
            if math.dist(e.pos, self.drag_start) > 6:
                self.dragging = True
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag_from is not None:
            src, was = self.drag_from, self.dragging
            self.drag_from, self.dragging = None, False
            sq = self.view.sq_at(e.pos)
            if was and sq is not None and sq != src and sq in self.targets:
                self.attempt(src, sq, False)
        return False

    # ------------------------------------------------------------ drawing
    def draw(self, s) -> None:
        app, th, st = self.app, self.app.theme, self.app.settings
        v, b = self.view, self.game.board
        check_sq = b.king(b.turn) if b.is_check() else None
        alpha = 130 + 80 * math.sin(self.t * 6) if st.fx("check") else 170
        v.draw_squares(s, app, th, self.game.last_move, self.sel, check_sq, alpha, st.show_coords)
        if self.sel is not None and st.fx("select"):
            r = pygame.Rect(*v.xy(self.sel), v.size, v.size)
            pygame.draw.rect(s, th.selected, r, 2 + int(1.5 + 1.5 * math.sin(self.t * 6)))
        hide = set()
        if self.anim:
            hide.add(self.anim[1])
        if self.dragging and self.drag_from is not None:
            hide.add(self.drag_from)
        v.draw_pieces(s, b, th, app.character, hide)
        if self.targets and st.show_legal:
            grow = ease_out_cubic(min(1.0, self.sel_t / 0.15)) if st.anim_ok else 1.0
            v.draw_targets(s, b, self.targets, th, grow * (0.9 + 0.1 * math.sin(self.t * 6)))
        if self.anim:
            a, _, piece, ap = self.anim
            x, y = a.pos()
            s.blit(piece_surface(piece, v.size, th, ap), (x - v.size / 2, y - v.size / 2))
        if self.dragging and self.drag_from is not None:
            p = b.piece_at(self.drag_from)
            if p:
                s.blit(app.piece(p, v.size), (self.drag_pos[0] - v.size // 2, self.drag_pos[1] - v.size // 2))
        self.fx.draw(s)
        if self.promo:
            self.draw_promo(s)
        self.draw_panel(s)
        for wd in self.widgets:
            wd.draw(s, app)
        if self.paused and not self.result:
            self.draw_pause(s)
        if self.result:
            self.draw_over(s)

    def draw_promo(self, s) -> None:
        th, v = self.app.theme, self.view
        color = self.game.board.turn
        r = pygame.Rect(0, 0, 4 * v.size + 24, v.size + 24)
        r.center = v.rect().center
        pygame.draw.rect(s, th.panel, r, border_radius=10)
        pygame.draw.rect(s, th.accent, r, 2, border_radius=10)
        self.promo_rects = []
        mp = pygame.mouse.get_pos()
        for i, pt in enumerate((chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT)):
            cell = pygame.Rect(r.x + 12 + i * v.size, r.y + 12, v.size, v.size)
            if cell.collidepoint(mp):
                pygame.draw.rect(s, th.selected, cell, border_radius=6)
            s.blit(self.app.piece(chess.Piece(pt, color), v.size), cell.topleft)
            self.promo_rects.append((cell, pt))
        self.app.text(s, "Promote to...", (r.centerx, r.y - 14), 16, th.accent, "center")

    def player_block(self, s, rect: pygame.Rect, color: bool) -> None:
        app, th = self.app, self.app.theme
        active = self.clock.active == color and not self.result
        pygame.draw.rect(s, mix(th.panel, th.accent2, 0.25 if active else 0.08), rect, border_radius=8)
        pygame.draw.rect(s, th.accent if active else th.accent2, rect, 2 if active else 1, border_radius=8)
        name = self.cfg["white"] if color else self.cfg["black"]
        app.text(s, ("W " if color else "B ") + name[:18], (rect.x + 10, rect.y + 8), 16, th.text, "topleft", True)
        secs = self.clock.seconds(color)
        col = th.check if (secs is not None and secs < 10) else (th.accent if active else th.text)
        app.text(s, fmt_clock(secs), (rect.right - 10, rect.y + 6), 30, col, "topright", True)
        caps = self.game.captured()[color]
        x = rect.x + 10
        for pt in caps[:14]:
            s.blit(app.piece(chess.Piece(pt, not color), 22), (x, rect.bottom - 30))
            x += 13
        diff = self.game.material_diff() * (1 if color else -1)
        if diff > 0:
            app.text(s, f"+{diff}", (rect.right - 10, rect.bottom - 8), 15, th.accent, "bottomright")

    def draw_panel(self, s) -> None:
        app, th, p = self.app, self.app.theme, self.panel
        pygame.draw.rect(s, th.panel, p, border_radius=10)
        pygame.draw.rect(s, th.accent2, p, 2, border_radius=10)
        top_color = self.flipped  # top block = side shown at top of board
        by = p.bottom - 12 - 76 - 8
        top = pygame.Rect(p.x + 10, p.y + 8, p.w - 20, 76)
        bot = pygame.Rect(p.x + 10, by - 84, p.w - 20, 76)
        self.player_block(s, top, top_color)
        self.player_block(s, bot, not top_color)
        # status + engine line
        status = self.status_text()
        app.text(s, status, (p.centerx, top.bottom + 14), 16, th.check if self.result else th.accent, "center", True)
        ey = bot.y - 20
        if self.ai_mode:
            if self.ai_token is not None:
                dots = "." * (1 + int(self.t * 3) % 3)
                a = 0.5 + 0.5 * math.sin(self.t * 6)
                pygame.draw.circle(s, mix(th.panel, th.accent, a), (p.x + 18, ey + 8), 5)
                app.text(s, "Engine thinking" + dots, (p.x + 30, ey), 14, th.accent)
            else:
                app.text(s, app.engine.status[:34], (p.x + 14, ey), 14, th.text)
        elif self.msg_t > 0:
            app.text(s, self.msg, (p.x + 14, ey), 14, th.accent)
        if self.msg_t > 0 and self.ai_mode:
            app.text(s, self.msg[:40], (p.x + 14, ey - 18), 14, th.check)
        # move list
        lh = 22
        y0, y1 = top.bottom + 34, ey - 6
        rows = max(1, (y1 - y0) // lh)
        sans = self.game.san_history
        pairs = [sans[i:i + 2] for i in range(0, len(sans), 2)]
        start = max(0, len(pairs) - rows)
        for i, pr in enumerate(pairs[start:]):
            n = start + i + 1
            line = f"{n:>3}. {pr[0]:<8}{pr[1] if len(pr) > 1 else ''}"
            col = th.accent if start + i == len(pairs) - 1 else th.text
            app.text(s, line, (p.x + 16, y0 + i * lh), 16, col)

    def status_text(self) -> str:
        if self.result:
            return self.result_title()
        b = self.game.board
        who = "White" if b.turn else "Black"
        return f"{who} in check" if b.is_check() else f"{who} to move"

    def result_title(self) -> str:
        res, term = self.result
        t = TERM_TEXT.get(term, term.replace("_", " "))
        if res == "1/2-1/2":
            return f"Draw - {t}"
        return f"{'White' if res == '1-0' else 'Black'} wins {t}"

    def draw_pause(self, s) -> None:
        th, v = self.app.theme, self.view
        ov = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 170))
        s.blit(ov, (0, 0))
        cx, cy = v.rect().center
        self.app.text(s, "PAUSED", (cx, cy - 92), 40, th.accent, "center", True)
        for b in self.pause_btns:
            b.draw(s, self.app)

    def draw_over(self, s) -> None:
        app, th = self.app, self.app.theme
        k = ease_out_cubic(min(1.0, self.over_t / 0.5))
        ov = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        ov.fill((0, 0, 0, int(165 * k)))
        s.blit(ov, (0, 0))
        r = self.over_rect().move(0, int(30 * (1 - k)))
        pygame.draw.rect(s, th.panel, r, border_radius=12)
        pygame.draw.rect(s, th.accent, r, 2, border_radius=12)
        res, _ = self.result
        if res == "1/2-1/2":
            title, col = "DRAW", th.text
        elif self.ai_mode:
            won = (res == "1-0") == self.human
            title, col = ("VICTORY", th.accent) if won else ("DEFEAT", th.check)
        else:
            title, col = ("WHITE WINS" if res == "1-0" else "BLACK WINS"), th.accent
        app.text(s, title, (r.centerx, r.y + 46), 44, col, "center", True)
        app.text(s, self.result_title(), (r.centerx, r.y + 92), 16, th.text, "center")
        app.text(s, f"{(len(self.game.board.move_stack) + 1) // 2} moves", (r.centerx, r.y + 116), 14, th.text, "center")
        if self.over_t > 0.3:
            for i, b in enumerate(self.over_btns):
                b.rect = pygame.Rect(b.rect.x, b.rect.y + int(30 * (1 - k)), b.rect.w, b.rect.h)
                b.draw(s, app)
