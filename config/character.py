"""Per-piece appearance configuration (the data behind the Character Studio)."""
from __future__ import annotations
import chess
from dataclasses import dataclass, replace, asdict
from config.themes import is_hex, normalize_hex, clamp_num

STYLES = ["Classic Minimal", "Neon Outline", "Cyber Glyph", "Royal Ornamental", "Pixel Matrix",
          "Solid Monochrome", "Digital Hologram", "Emerald Armor", "Minimal Wireframe", "Custom User Style"]
ANIMS = ["Slide", "Snap", "Glide", "Bounce"]
LETTERS = "pnbrqk"
PIECE_NAMES = {chess.PAWN: "Pawn", chess.KNIGHT: "Knight", chess.BISHOP: "Bishop",
               chess.ROOK: "Rook", chess.QUEEN: "Queen", chess.KING: "King"}
COLOR_KEYS = ("body", "outline", "accent", "glow_color")
ALL_KEYS = [c + l for c in "wb" for l in LETTERS]


def piece_key(color: bool, ptype: int) -> str:
    return ("w" if color else "b") + LETTERS[ptype - 1]


@dataclass(frozen=True)
class PieceAppearance:
    style: str = "Classic Minimal"
    body: str | None = None          # None = take from theme
    outline: str | None = None
    accent: str | None = None
    glow_color: str | None = None
    glow: float = 0.6
    thickness: float = 1.0
    scale: float = 1.0
    shadow: bool = False
    trail: bool = True
    anim_style: str = "Slide"
    anim_intensity: float = 1.0
    c_alpha: float = 1.0             # custom-style options
    c_scan: bool = False
    c_pixel: bool = False
    c_bevel: bool = False
    c_dots: bool = False

    def with_(self, **kw) -> "PieceAppearance":
        return replace(self, **kw)

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d) -> "PieceAppearance":
        if not isinstance(d, dict):
            raise ValueError("Piece appearance must be an object")
        style = d.get("style", "Classic Minimal")
        if style not in STYLES:
            raise ValueError(f"Unknown piece style {style!r}")
        anim = d.get("anim_style", "Slide")
        if anim not in ANIMS:
            raise ValueError(f"Unknown animation style {anim!r}")
        cols = {}
        for k in COLOR_KEYS:
            v = d.get(k)
            if v is not None and not is_hex(v):
                raise ValueError(f"Invalid colour for {k}")
            cols[k] = normalize_hex(v) if v is not None else None

        def flag(k: str, default: bool) -> bool:
            v = d.get(k, default)
            if not isinstance(v, bool):
                raise ValueError(f"{k} must be true/false")
            return v

        return PieceAppearance(
            style=style, anim_style=anim, **cols,
            glow=clamp_num(d.get("glow", 0.6), 0, 1, "glow"),
            thickness=clamp_num(d.get("thickness", 1.0), 0.5, 3, "thickness"),
            scale=clamp_num(d.get("scale", 1.0), 0.6, 1.2, "scale"),
            shadow=flag("shadow", False), trail=flag("trail", True),
            anim_intensity=clamp_num(d.get("anim_intensity", 1.0), 0, 2, "anim_intensity"),
            c_alpha=clamp_num(d.get("c_alpha", 1.0), 0.1, 1, "c_alpha"),
            c_scan=flag("c_scan", False), c_pixel=flag("c_pixel", False),
            c_bevel=flag("c_bevel", False), c_dots=flag("c_dots", False))


class CharacterConfig:
    """Twelve independent appearances: white/black x six piece types."""

    def __init__(self, pieces: dict[str, PieceAppearance] | None = None) -> None:
        self.pieces: dict[str, PieceAppearance] = {k: PieceAppearance() for k in ALL_KEYS}
        if pieces:
            self.pieces.update(pieces)

    def get(self, color: bool, ptype: int) -> PieceAppearance:
        return self.pieces[piece_key(color, ptype)]

    def set(self, color: bool, ptype: int, ap: PieceAppearance) -> None:
        self.pieces[piece_key(color, ptype)] = ap

    def copy(self) -> "CharacterConfig":
        return CharacterConfig(dict(self.pieces))

    def to_dict(self) -> dict:
        return {"pieces": {k: v.to_dict() for k, v in self.pieces.items()}}

    @staticmethod
    def from_dict(d) -> "CharacterConfig":
        if not isinstance(d, dict) or not isinstance(d.get("pieces"), dict):
            raise ValueError("Character data must contain a 'pieces' object")
        out = {}
        for k, v in d["pieces"].items():
            if k not in ALL_KEYS:
                raise ValueError(f"Unknown piece key {k!r}")
            out[k] = PieceAppearance.from_dict(v)
        return CharacterConfig(out)

    @staticmethod
    def uniform(style: str) -> "CharacterConfig":
        return CharacterConfig({k: PieceAppearance(style=style) for k in ALL_KEYS})

    def __eq__(self, other) -> bool:
        return isinstance(other, CharacterConfig) and self.pieces == other.pieces


def factory_characters() -> dict[str, CharacterConfig]:
    out = {"Matrix Default": CharacterConfig()}
    for s in STYLES[:-1]:
        out[f"All {s}"] = CharacterConfig.uniform(s)
    return out
