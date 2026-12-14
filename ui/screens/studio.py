"""Theme Studio + Character Studio + Animation Lab + Presets. Edits a DRAFT; only Apply commits."""
from __future__ import annotations
import dataclasses
import json
import chess
import pygame
from config.character import (ANIMS, PIECE_NAMES, STYLES, CharacterConfig, factory_characters)
from config.settings import Settings
from config.themes import DEFAULT_THEME, PRESETS, Theme, fix_contrast, hex_to_rgb, mix
from ui.pieces import piece_surface, resolve_colors
from ui.preview import PreviewBoard
from ui.screens.base import Screen
from ui.widgets import Button, ColorField, ListBox, Selector, Slider, Toggle, Widget, confirm, info, prompt
from utils.helpers import exports_dir, safe_name

TABS = ["Theme", "Pieces", "Effects", "Presets"]
THEME_COLORS = [("Background", "background"), ("Panel", "panel"), ("Text", "text"), ("Accent 1", "accent"),
                ("Accent 2", "accent2"), ("Light squares", "light_square"), ("Dark squares", "dark_square"),
                ("Board border", "board_border"), ("Buttons", "button"), ("Legal moves", "legal"),
                ("Selected", "selected"), ("Last move", "last_move"), ("Check/mate", "check"),
                ("White pieces", "white_piece"), ("Black pieces", "black_piece")]
SCOPES = ["This piece", "All pieces (this side)", "All pieces (both sides)"]


class PieceTile(Widget):
    def __init__(self, studio, pt: int) -> None:
        super().__init__()
        self.studio, self.pt = studio, pt

    def handle(self, e, app) -> bool:
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            self.studio.psel_type = self.pt
            self.studio.build()
            return True
        return False

    def draw(self, s, app) -> None:
        st, th = self.studio, app.theme
        on = st.psel_type == self.pt
        pygame.draw.rect(s, mix(th.panel, th.accent2, 0.5 if on else 0.1), self.rect, border_radius=8)
        pygame.draw.rect(s, th.accent if on else th.accent2, self.rect, 2 if on else 1, border_radius=8)
        size = max(16, min(self.rect.h - 18, self.rect.w - 8))
        ap = st.dc.get(st.psel_color, self.pt)
        s.blit(piece_surface(chess.Piece(self.pt, st.psel_color), size, st.dt, ap),
               (self.rect.centerx - size // 2, self.rect.y + 2))
        app.text(s, PIECE_NAMES[self.pt], (self.rect.centerx, self.rect.bottom - 3), 12, th.text, "midbottom")


class StyleCard(Widget):
    def __init__(self, studio, name: str) -> None:
        super().__init__()
        self.studio, self.name = studio, name

    def handle(self, e, app) -> bool:
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            self.studio.set_ap(style=self.name)
            self.studio.build()
            return True
        return False

    def draw(self, s, app) -> None:
        st, th = self.studio, app.theme
        cur = st.dc.get(st.psel_color, st.psel_type)
        on = cur.style == self.name
        pygame.draw.rect(s, mix(th.panel, th.accent2, 0.5 if on else 0.1), self.rect, border_radius=8)
        pygame.draw.rect(s, th.accent if on else th.accent2, self.rect, 2 if on else 1, border_radius=8)
        size = self.rect.h - 6
        thumb = chess.Piece(st.psel_type, st.psel_color)
        s.blit(piece_surface(thumb, size, st.dt, cur.with_(style=self.name)), (self.rect.x + 3, self.rect.y + 3))
        app.text(s, self.name, (self.rect.x + size + 6, self.rect.centery), 12, th.text, "midleft")


class StudioScreen(Screen):
    title = "Theme & Character Studio"

    def __init__(self, app) -> None:
        super().__init__(app)
        self.tab = "Theme"
        self.dt: Theme = app.theme
        self.dc: CharacterConfig = app.character.copy()
        self.dcfg: Settings = dataclasses.replace(app.settings)
        self.psel_type, self.psel_color, self.scope = chess.KNIGHT, True, 0
        self.preview = PreviewBoard()
        self.msg, self.msg_t = "", 0.0
        self.pr_kind, self.pr_entries = "Theme", []
        self.pr_list = ListBox([], -1, row_h=26)
        self.im_list = ListBox([], -1, row_h=24)
        self.im_files: list = []
        self.slots: list = []
        self.build()

    def say(self, m: str) -> None:
        self.msg, self.msg_t = m, 5.0

    # ------------------------------------------------------------ building
    def add(self, wd, fx: float, y: int, fw: float = 0.5, h: int = 30) -> None:
        self.slots.append((wd, fx, y, fw, h))

    def build(self) -> None:
        self.slots = []
        T = TABS
        self.tab_btns = [Button(n, lambda n=n: self.set_tab(n), primary=(n == self.tab)) for n in T]
        self.bar = [Button("Apply", self.apply, primary=True), Button("Cancel", self.app.pop),
                    Button("Reset", self.reset), Button("Save Preset", self.save_preset),
                    Button("Load Preset", lambda: self.set_tab("Presets"))]
        getattr(self, "build_" + self.tab.lower())()
        self.widgets = self.tab_btns + self.bar + [w for w, *_ in self.slots]

    def set_tab(self, n: str) -> None:
        self.tab = n
        self.build()

    # ---- Theme tab
    def theme_color(self, field: str, hexv: str) -> None:
        self.dt = self.dt.with_(**{field: hex_to_rgb(hexv)}, name="Custom Theme")

    def build_theme(self) -> None:
        names = list(PRESETS)
        idx = names.index(self.dt.name) if self.dt.name in names else names.index("Custom Theme")
        self.add(Selector("Palette", names, idx, self.pick_palette), 0, 0, 1.0)
        from config.themes import rgb_to_hex
        for i, (label, f) in enumerate(THEME_COLORS):
            fld = ColorField(label, rgb_to_hex(getattr(self.dt, f)), lambda v, f=f: self.theme_color(f, v))
            self.add(fld, (i % 2) * 0.5, 40 + (i // 2) * 32, 0.5, 28)
        y = 40 + 8 * 32 + 6
        from config.themes import PATTERNS
        self.add(Selector("Pattern", list(PATTERNS), list(PATTERNS).index(self.dt.pattern), self.set_pattern), 0, y)
        self.add(Slider("Glow", 0, 1, self.dt.glow, lambda v: self.set_dt(glow=v)), 0.5, y)
        self.add(Slider("Particles", 0, 1, self.dt.particle_density, lambda v: self.set_dt(particle_density=v)), 0, y + 34)
        self.add(Button("Check contrast", self.check_contrast), 0.5, y + 34)
        self.preview.mode = "sample"

    def pick_palette(self, i: int) -> None:
        self.dt = PRESETS[list(PRESETS)[i]]
        self.build()

    def set_pattern(self, i: int) -> None:
        from config.themes import PATTERNS
        self.dt = self.dt.with_(pattern=PATTERNS[i], name="Custom Theme")

    def set_dt(self, **kw) -> None:
        self.dt = self.dt.with_(**kw)

    def check_contrast(self) -> None:
        fixed, notes = fix_contrast(self.dt)
        if notes:
            self.dt = fixed
            self.build()
            info(self.app, "Contrast adjusted", "\n".join(notes))
        else:
            info(self.app, "Contrast OK", "This theme already meets the contrast requirements.")

    # ---- Pieces tab
    def targets(self) -> list[tuple[bool, int]]:
        if self.scope == 0:
            return [(self.psel_color, self.psel_type)]
        if self.scope == 1:
            return [(self.psel_color, p) for p in range(1, 7)]
        return [(c, p) for c in (True, False) for p in range(1, 7)]

    def set_ap(self, **kw) -> None:
        for c, p in self.targets():
            self.dc.set(c, p, self.dc.get(c, p).with_(**kw))

    def build_pieces(self) -> None:
        ap = self.dc.get(self.psel_color, self.psel_type)
        for i, pt in enumerate((chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN, chess.KING)):
            self.add(PieceTile(self, pt), (i % 3) * (0.5 / 3), (i // 3) * 62, 0.5 / 3, 58)
        self.add(Selector("Side", ["White", "Black"], 0 if self.psel_color else 1, self.pick_side), 0, 128)
        self.add(Selector("Edit", SCOPES, self.scope, self.pick_scope), 0, 162)
        for i, st in enumerate(STYLES):
            self.add(StyleCard(self, st), (i % 2) * 0.25, 202 + (i // 2) * 46, 0.25, 42)
        col, pt = self.psel_color, self.psel_type
        defaults = resolve_colors(col, ap, self.dt)
        for i, (label, f) in enumerate((("Body", "body"), ("Outline", "outline"), ("Accent", "accent"), ("Glow color", "glow_color"))):
            fld = ColorField(label, getattr(ap, f), lambda v, f=f: self.set_ap(**{f: v}),
                             default_rgb=lambda i=i: resolve_colors(col, self.dc.get(col, pt), self.dt)[i], allow_auto=True)
            self.add(fld, 0.5, i * 32, 0.5, 28)
        self.add(Slider("Glow", 0, 1, ap.glow, lambda v: self.set_ap(glow=v)), 0.5, 134)
        self.add(Slider("Outline", 0.5, 3, ap.thickness, lambda v: self.set_ap(thickness=v)), 0.5, 166)
        self.add(Slider("Scale", 0.6, 1.2, ap.scale, lambda v: self.set_ap(scale=v)), 0.5, 198)
        self.add(Slider("Anim intensity", 0, 2, ap.anim_intensity, lambda v: self.set_ap(anim_intensity=v)), 0.5, 230)
        self.add(Selector("Animation", ANIMS, ANIMS.index(ap.anim_style), lambda i: self.set_ap(anim_style=ANIMS[i])), 0.5, 266)
        self.add(Toggle("Shadow", ap.shadow, lambda v: self.set_ap(shadow=v)), 0.5, 302, 0.25)
        self.add(Toggle("Trail", ap.trail, lambda v: self.set_ap(trail=v)), 0.75, 302, 0.25)
        y = 336
        if ap.style == "Custom User Style":
            self.add(Slider("Fill opacity", 0.1, 1, ap.c_alpha, lambda v: self.set_ap(c_alpha=v)), 0.5, y)
            self.add(Toggle("Scanlines", ap.c_scan, lambda v: self.set_ap(c_scan=v)), 0.5, y + 34, 0.25)
            self.add(Toggle("Pixel", ap.c_pixel, lambda v: self.set_ap(c_pixel=v)), 0.75, y + 34, 0.25)
            self.add(Toggle("Bevel", ap.c_bevel, lambda v: self.set_ap(c_bevel=v)), 0.5, y + 64, 0.25)
            self.add(Toggle("Dots", ap.c_dots, lambda v: self.set_ap(c_dots=v)), 0.75, y + 64, 0.25)
            y += 98
        self.add(Button("Copy White -> Black", self.copy_wb), 0.5, y + 6)
        self.preview.mode = "start"

    def pick_side(self, i: int) -> None:
        self.psel_color = i == 0
        self.build()

    def pick_scope(self, i: int) -> None:
        self.scope = i

    def copy_wb(self) -> None:
        for p in range(1, 7):
            self.dc.set(False, p, self.dc.get(True, p))
        self.build()
        self.say("Copied white appearances to black.")

    # ---- Effects tab
    def build_effects(self) -> None:
        c = self.dcfg
        def sett(n):
            return lambda v: setattr(self.dcfg, n, v)
        toggles = [("Falling code", "rain"), ("Move trails", "fx_trail"), ("Capture particles", "fx_capture"),
                   ("Selection glow", "fx_select"), ("Check effect", "fx_check"), ("Checkmate effect", "fx_mate"),
                   ("Performance mode", "performance_mode"), ("Reduced motion", "reduced_motion")]
        for i, (label, n) in enumerate(toggles):
            self.add(Toggle(label, getattr(c, n), sett(n)), (i % 2) * 0.5, (i // 2) * 30)
        self.add(Slider("Particle density", 0, 1, c.particles, sett("particles")), 0, 140, 1.0)
        self.add(Slider("Anim duration", 0.05, 0.6, c.anim_duration, sett("anim_duration"), "{:.2f}s"), 0, 174, 1.0)
        self.add(Slider("Glow strength", 0, 1, self.dt.glow, lambda v: self.set_dt(glow=v)), 0, 208, 1.0)
        for i, (label, kind) in enumerate((("Demo: trail", "trail"), ("Demo: capture", "capture"),
                                           ("Demo: check", "check"), ("Demo: checkmate", "mate"))):
            self.add(Button(label, lambda k=kind: self.preview.demo(k, self.dt, self.dc, self.dcfg)),
                     (i % 2) * 0.5, 256 + (i // 2) * 42, 0.5, 36)
        self.preview.mode = "start"

    # ---- Presets tab
    def entries(self) -> list[tuple[str, bool]]:
        fac = list(PRESETS) if self.pr_kind == "Theme" else list(factory_characters())
        user = [p["name"] for p in self.app.db.list_presets(self.pr_kind.lower())]
        return [(n, True) for n in fac] + [(n, False) for n in user]

    def refresh_lists(self) -> None:
        self.pr_entries = self.entries()
        self.pr_list.items = [("* " if f else "  ") + n for n, f in self.pr_entries]
        self.pr_list.colors = {i: mix(self.app.theme.text, self.app.theme.accent2, 0.5)
                               for i, (_, f) in enumerate(self.pr_entries) if f}
        self.im_files = sorted(exports_dir().glob("*.json"))
        self.im_list.items = [p.name for p in self.im_files]

    def build_presets(self) -> None:
        self.refresh_lists()
        self.add(Selector("Type", ["Theme", "Character"], 0 if self.pr_kind == "Theme" else 1, self.pick_kind), 0, 0)
        self.add(self.pr_list, 0, 36, 0.5, 240)
        for i, (label, fn) in enumerate((("Load", self.pr_load), ("Duplicate", self.pr_dup), ("Rename", self.pr_rename),
                                         ("Delete", self.pr_delete), ("Export JSON", self.pr_export),
                                         ("Factory defaults", self.pr_factory))):
            self.add(Button(label, fn), 0.5, 36 + i * 40, 0.5, 34)
        self.add(self.im_list, 0, 316, 0.5, 100)
        self.add(Button("Import selected", self.pr_import), 0.5, 316, 0.5, 34)
        self.add(Button("Refresh files", lambda: (self.refresh_lists(), None)[1]), 0.5, 356, 0.5, 34)
        self.preview.mode = "sample"

    def pick_kind(self, i: int) -> None:
        self.pr_kind = ["Theme", "Character"][i]
        self.pr_list.selected = -1
        self.build()

    def chosen(self) -> tuple[str, bool] | None:
        i = self.pr_list.selected
        return self.pr_entries[i] if 0 <= i < len(self.pr_entries) else None

    def unique(self, base: str) -> str:
        names = {n for n, _ in self.entries()}
        if base not in names:
            return base
        i = 2
        while f"{base} {i}" in names:
            i += 1
        return f"{base} {i}"

    def load_data(self, name: str, factory: bool):
        if self.pr_kind == "Theme":
            if factory:
                return PRESETS[name]
            return Theme.from_dict(json.loads(self.app.db.get_preset("theme", name)["data"])).with_(name=name)
        if factory:
            return factory_characters()[name]
        return CharacterConfig.from_dict(json.loads(self.app.db.get_preset("character", name)["data"]))

    def pr_load(self) -> None:
        c = self.chosen()
        if not c:
            return self.say("Select a preset first.")
        try:
            obj = self.load_data(*c)
        except Exception as ex:  # noqa: BLE001
            return info(self.app, "Could not load preset", str(ex))
        if self.pr_kind == "Theme":
            self.dt = obj
        else:
            self.dc = obj.copy()
        self.say(f"Loaded '{c[0]}' into the draft. Press Apply to use it.")

    def pr_dup(self) -> None:
        c = self.chosen()
        if not c:
            return self.say("Select a preset first.")
        try:
            obj = self.load_data(*c)
            new = self.unique(c[0] + " copy")
            data = obj.with_(name=new).to_dict() if self.pr_kind == "Theme" else obj.to_dict()
            self.app.db.save_preset(self.pr_kind.lower(), new, json.dumps(data))
        except Exception as ex:  # noqa: BLE001
            return info(self.app, "Duplicate failed", str(ex))
        self.refresh_lists()
        self.say(f"Created '{new}'.")

    def pr_rename(self) -> None:
        c = self.chosen()
        if not c:
            return self.say("Select a preset first.")
        if c[1]:
            return info(self.app, "Locked", "Factory presets cannot be renamed. Duplicate it first.")

        def ok(new: str) -> None:
            if not new or new in {n for n, _ in self.entries()}:
                return info(self.app, "Invalid name", "Choose a unique, non-empty name.")
            self.app.db.rename_preset(self.pr_kind.lower(), c[0], new)
            self.refresh_lists()
        prompt(self.app, "Rename preset", "New name:", c[0], ok)

    def pr_delete(self) -> None:
        c = self.chosen()
        if not c:
            return self.say("Select a preset first.")
        if c[1]:
            return info(self.app, "Locked", "Factory presets cannot be deleted.")

        def do() -> None:
            self.app.db.delete_preset(self.pr_kind.lower(), c[0])
            self.pr_list.selected = -1
            self.refresh_lists()
        confirm(self.app, "Delete preset?", f"Delete '{c[0]}'? This cannot be undone.", do, "Delete")

    def pr_export(self) -> None:
        c = self.chosen()
        if not c:
            return self.say("Select a preset first.")
        try:
            obj = self.load_data(*c)
            data = obj.with_(name=c[0]).to_dict() if self.pr_kind == "Theme" else obj.to_dict()
            payload = {"matrix_chess": 1, "kind": self.pr_kind.lower(), "name": c[0], "data": data}
            p = exports_dir() / f"{safe_name(c[0])}.{self.pr_kind.lower()}.json"
            p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception as ex:  # noqa: BLE001
            return info(self.app, "Export failed", str(ex))
        self.refresh_lists()
        info(self.app, "Exported", f"Saved to:\n{p}")

    def pr_import(self) -> None:
        i = self.im_list.selected
        if not (0 <= i < len(self.im_files)):
            return self.say("Select a JSON file to import.")
        try:
            p = self.im_files[i]
            if p.stat().st_size > 1_000_000:
                raise ValueError("File is too large")
            payload = json.loads(p.read_text(encoding="utf-8"))  # data only, never executed
            if not isinstance(payload, dict) or payload.get("matrix_chess") != 1:
                raise ValueError("Not a Matrix Chess preset file")
            kind, name = payload.get("kind"), payload.get("name")
            if kind not in ("theme", "character") or not isinstance(name, str) or not (0 < len(name) <= 40):
                raise ValueError("Invalid preset header")
            if kind == "theme":
                data = Theme.from_dict(payload.get("data")).to_dict()
            else:
                data = CharacterConfig.from_dict(payload.get("data")).to_dict()
            self.pr_kind = kind.title() if kind == "theme" else "Character"
            new = self.unique(name)
            if kind == "theme":
                data["name"] = new
            self.app.db.save_preset(kind, new, json.dumps(data))
        except Exception as ex:  # noqa: BLE001
            return info(self.app, "Import rejected", f"{ex}")
        self.build()
        self.say(f"Imported '{new}'.")

    def pr_factory(self) -> None:
        def do() -> None:
            a = self.app.settings
            self.dt, self.dc = DEFAULT_THEME, CharacterConfig()
            self.dcfg = Settings(stockfish_path=a.stockfish_path, player1=a.player1, player2=a.player2)
            self.build()
            self.say("Factory defaults loaded into the draft. Press Apply to use them.")
        confirm(self.app, "Factory defaults", "Load factory theme, pieces and effects into the draft?", do, "Load")

    # ------------------------------------------------------------ bottom bar
    def apply(self) -> None:
        fixed, notes = fix_contrast(self.dt)
        self.dt = fixed
        self.app.apply_appearance(fixed, self.dc, self.dcfg)
        self.build()
        self.say("Applied and saved." + (" " + "; ".join(notes) if notes else ""))

    def reset(self) -> None:
        a = self.app.settings
        self.dt, self.dc = DEFAULT_THEME, CharacterConfig()
        self.dcfg = Settings(stockfish_path=a.stockfish_path, player1=a.player1, player2=a.player2)
        self.build()
        self.say("Draft reset to factory defaults (not applied yet).")

    def save_preset(self) -> None:
        kind = "character" if self.tab == "Pieces" else "theme"
        fac = set(PRESETS) if kind == "theme" else set(factory_characters())

        def store(name: str, over: bool) -> None:
            data = self.dt.with_(name=name).to_dict() if kind == "theme" else self.dc.to_dict()
            self.app.db.save_preset(kind, name, json.dumps(data), overwrite=over)
            self.say(f"Saved {kind} preset '{name}'.")

        def ok(name: str) -> None:
            if not name or len(name) > 32:
                return info(self.app, "Invalid name", "Use 1-32 characters.")
            if name in fac:
                return info(self.app, "Locked", "That is a factory preset name; factory presets cannot be overwritten.")
            if self.app.db.get_preset(kind, name):
                return confirm(self.app, "Overwrite?", f"'{name}' exists. Overwrite it?", lambda: store(name, True), "Overwrite")
            store(name, False)
        prompt(self.app, f"Save {kind} preset", "Preset name:", "My " + kind, ok)

    # ------------------------------------------------------------ layout/update/draw
    def area(self, w: int, h: int):
        cw = int(min(680, w * 0.56))
        return 24, 100, cw

    def layout(self, w: int, h: int) -> None:
        ax, ay, cw = self.area(w, h)
        for i, b in enumerate(self.tab_btns):
            b.rect = pygame.Rect(24 + i * 130, 58, 122, 32)
        for wd, fx, y, fw, hh in self.slots:
            wd.rect = pygame.Rect(ax + int(fx * cw), ay + y, int(fw * cw) - 10, hh)
        for i, b in enumerate(self.bar):
            b.rect = pygame.Rect(24 + i * 138, h - 54, 130, 40)

    def update(self, dt: float) -> None:
        super().update(dt)
        self.msg_t = max(0.0, self.msg_t - dt)
        self.preview.update(dt, self.dt, self.dcfg)

    def draw(self, s) -> None:
        super().draw(s)
        app, th = self.app, self.app.theme
        w, h = s.get_size()
        ax, ay, cw = self.area(w, h)
        pv = pygame.Rect(ax + cw + 14, ay + 6, w - (ax + cw + 14) - 24, h - ay - 76)
        if pv.w > 80 and pv.h > 80:
            self.preview.draw(s, app, pv, self.dt, self.dc, self.dcfg)
            app.text(s, "Live preview (draft)", (pv.centerx, pv.y - 12), 13, th.text, "midbottom")
        if self.tab == "Presets":
            app.text(s, "* = factory preset (locked)", (ax, ay + 280), 13)
            app.text(s, "Import: JSON files from the exports folder", (ax, ay + 296), 13)
        if self.tab == "Pieces":
            app.text(s, "Styles: " + str(len(STYLES)), (ax, ay + 188), 13)
        if self.msg_t > 0:
            app.text(s, self.msg[:80], (24 + 5 * 138 + 10, h - 34), 14, th.accent, "midleft")
