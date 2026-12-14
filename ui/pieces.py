"""Original vector piece artwork with 10 selectable styles, cached per size/appearance/theme."""
from __future__ import annotations
import chess
import pygame
from config.character import PieceAppearance
from config.themes import Theme, hex_to_rgb, mix, luminance

BASE = [(20, 84), (80, 84), (80, 92), (20, 92)]
SHAPES: dict[int, tuple[list, list]] = {
    chess.PAWN: ([[(38, 50), (62, 50), (66, 70), (72, 84), (28, 84), (34, 70)]], [(50, 33, 13)]),
    chess.ROOK: ([[(26, 84), (74, 84), (70, 72), (66, 44), (74, 40), (74, 18), (63, 18), (63, 27), (56, 27),
                   (56, 18), (44, 18), (44, 27), (37, 27), (37, 18), (26, 18), (26, 40), (34, 44), (30, 72)]], []),
    chess.BISHOP: ([[(50, 20), (63, 36), (58, 48), (66, 70), (72, 84), (28, 84), (34, 70), (42, 48), (37, 36)]],
                   [(50, 14, 6)]),
    chess.KNIGHT: ([[(26, 84), (74, 84), (72, 62), (68, 42), (60, 26), (50, 16), (46, 8), (40, 18), (36, 22),
                     (18, 46), (20, 56), (32, 58), (40, 52), (46, 46), (38, 66), (30, 74)]], []),
    chess.QUEEN: ([[(26, 84), (74, 84), (70, 68), (84, 28), (66, 46), (60, 20), (50, 44), (40, 20), (34, 46),
                    (16, 28), (30, 68)]], [(16, 26, 5), (40, 18, 5), (60, 18, 5), (84, 26, 5), (50, 12, 5)]),
    chess.KING: ([[(28, 84), (72, 84), (66, 64), (78, 44), (62, 34), (38, 34), (22, 44), (34, 64)],
                  [(46, 8), (54, 8), (54, 16), (62, 16), (62, 24), (54, 24), (54, 36), (46, 36), (46, 24),
                   (38, 24), (38, 16), (46, 16)]], []),
}
for _p, _c in SHAPES.values():
    _p.append(BASE)


def _S(**k) -> dict:
    d = dict(fill=1.0, mix=1.0, ow=2.2, glow=0.25, scan=False, glyph=False, bevel=False, dots=False,
             band=False, verts=False, pixel=False, scan_col="accent")
    d.update(k)
    return d


STYLE_SPEC = {
    "Classic Minimal": _S(),
    "Neon Outline": _S(mix=0.10, ow=3.0, glow=1.0),
    "Cyber Glyph": _S(ow=2.0, glow=0.6, glyph=True),
    "Royal Ornamental": _S(ow=2.8, glow=0.3, band=True),
    "Pixel Matrix": _S(ow=1.2, glow=0.0, pixel=True),
    "Solid Monochrome": _S(ow=0.0, glow=0.1),
    "Digital Hologram": _S(fill=0.40, mix=0.9, ow=2.0, glow=0.9, scan=True, scan_col="outline"),
    "Emerald Armor": _S(ow=2.8, glow=0.4, bevel=True),
    "Minimal Wireframe": _S(fill=0.0, ow=1.5, glow=0.35, verts=True),
    "Custom User Style": _S(),
}
LINE_STYLES = {"Neon Outline", "Minimal Wireframe", "Digital Hologram"}
_cache: dict[tuple, pygame.Surface] = {}


def _spec(ap: PieceAppearance) -> dict:
    s = dict(STYLE_SPEC[ap.style])
    if ap.style == "Custom User Style":
        s.update(fill=ap.c_alpha, scan=ap.c_scan, pixel=ap.c_pixel, bevel=ap.c_bevel, dots=ap.c_dots, ow=2.4, glow=0.5)
    return s


def _layer(n: int) -> pygame.Surface:
    return pygame.Surface((n, n), pygame.SRCALPHA)


def resolve_colors(piece_color: bool, ap: PieceAppearance, theme: Theme):
    def c(v, default):
        return hex_to_rgb(v) if v else default
    body = c(ap.body, theme.white_piece if piece_color else theme.black_piece)
    if ap.style in LINE_STYLES:
        dflt = theme.white_piece if piece_color else theme.accent
    else:
        dflt = theme.accent2 if piece_color else theme.accent
    return body, c(ap.outline, dflt), c(ap.accent, theme.accent), c(ap.glow_color, theme.accent)


def piece_surface(piece: chess.Piece, size: int, theme: Theme, ap: PieceAppearance) -> pygame.Surface:
    key = (piece.piece_type, piece.color, size, ap, theme.white_piece, theme.black_piece,
           theme.accent, theme.accent2, theme.glow)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    spec = _spec(ap)
    pixel = spec["pixel"]
    L = 32 if pixel else size * 3
    k, sc = L / 100, ap.scale
    body, outline, accent, glowc = resolve_colors(piece.color, ap, theme)

    def T(x: float, y: float) -> tuple[float, float]:
        return (50 + (x - 50) * sc) * k, (92 - (92 - y) * sc) * k

    polys, circles = SHAPES[piece.piece_type]
    P = [[T(x, y) for x, y in poly] for poly in polys]
    C = [(*T(cx, cy), r * sc * k) for cx, cy, r in circles]

    def shapes(layer, color, width=0, dx=0.0, dy=0.0) -> None:
        for pts in P:
            pygame.draw.polygon(layer, color, [(x + dx, y + dy) for x, y in pts], width)
        for x, y, r in C:
            pygame.draw.circle(layer, color, (x + dx, y + dy), max(1, r), width)

    surf = _layer(L)
    if ap.shadow and not pixel:
        lay = _layer(L)
        shapes(lay, (0, 0, 0, 110), 0, 2.5 * k, 3.5 * k)
        surf.blit(lay, (0, 0))
    gs = ap.glow * theme.glow * spec["glow"]
    if gs > 0.01 and not pixel:
        for w, a in ((18, .16), (11, .26), (5, .38)):
            lay = _layer(L)
            shapes(lay, (*glowc, int(255 * min(1.0, a * gs * 1.6))), max(1, int(w * k)))
            surf.blit(lay, (0, 0))
    ow = spec["ow"] * ap.thickness
    sw = max(1, round(ow * k)) if pixel else max(1, int(ow * k * 2))
    if ow > 0 and not pixel:
        shapes(surf, outline, sw)
    fillcol = mix((0, 0, 0), body, spec["mix"])
    if spec["fill"] > 0.02:
        lay = _layer(L)
        shapes(lay, (*fillcol, int(255 * spec["fill"])))
        surf.blit(lay, (0, 0))
    if spec["scan"] or spec["glyph"] or spec["bevel"] or spec["dots"] or spec["band"]:
        mask = _layer(L)
        shapes(mask, (255, 255, 255, 255))
        det = _layer(L)
        lw = max(1, int(1.4 * k))
        if spec["scan"]:
            col = outline if spec["scan_col"] == "outline" else accent
            for y in range(0, 100, 6):
                pygame.draw.line(det, (*col, 90), (0, y * k), (L, y * k), max(1, int(1.2 * k)))
        if spec["glyph"]:
            for y in (38, 50, 62, 74):
                pygame.draw.line(det, (*accent, 170), T(28, y), T(72, y), lw)
            pygame.draw.line(det, (*accent, 120), T(50, 38), T(50, 74), lw)
        if spec["bevel"]:
            for pts in P:
                cx = sum(x for x, _ in pts) / len(pts)
                cy = sum(y for _, y in pts) / len(pts)
                pygame.draw.polygon(det, (*accent, 70), [(cx + (x - cx) * .72, cy + (y - cy) * .72) for x, y in pts])
            pygame.draw.line(det, (*accent, 150), T(10, 62), T(90, 62), max(1, int(2 * k)))
        if spec["dots"]:
            for gx in range(20, 81, 10):
                for gy in range(16, 90, 10):
                    pygame.draw.circle(det, (*accent, 130), T(gx, gy), max(1, 1.3 * k))
        if spec["band"]:
            for y in (76, 79):
                pygame.draw.line(det, (*accent, 220), T(10, y), T(90, y), lw)
        det.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        surf.blit(det, (0, 0))
    if spec["band"]:
        pygame.draw.circle(surf, accent, T(50, 62), max(1, 3.6 * sc * k))
    if spec["verts"]:
        for pts in P:
            for x, y in pts:
                pygame.draw.circle(surf, accent, (x, y), max(1, 1.8 * k))
    if pixel:
        shapes(surf, outline, sw)
    if piece.piece_type == chess.KNIGHT:
        visible_fill = spec["fill"] >= 0.8 and spec["mix"] >= 0.5
        eye = ((0, 0, 0) if luminance(body) > 0.4 else (255, 255, 255)) if visible_fill else outline
        pygame.draw.circle(surf, eye, T(38, 34), max(1, 2.6 * sc * k))
    out = pygame.transform.scale(surf, (size, size)) if pixel else pygame.transform.smoothscale(surf, (size, size))
    _cache[key] = out
    return out


def clear_cache() -> None:
    _cache.clear()
