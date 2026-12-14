"""Theme configuration, colour maths, validation and JSON (de)serialisation."""
from __future__ import annotations
import re
from dataclasses import dataclass, replace

Color = tuple[int, int, int]
_HEX = re.compile(r"^#?([0-9a-fA-F]{6})$")
PATTERNS = ("rain", "grid", "dots", "none")
COLOR_FIELDS = ("background", "panel", "text", "accent", "accent2", "light_square", "dark_square",
                "board_border", "white_piece", "black_piece", "legal", "selected", "last_move",
                "check", "button")


def is_hex(v) -> bool:
    return isinstance(v, str) and bool(_HEX.match(v.strip()))


def hex_to_rgb(v: str) -> Color:
    m = _HEX.match(v.strip()) if isinstance(v, str) else None
    if not m:
        raise ValueError(f"Invalid HEX colour: {v!r}")
    h = m.group(1)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(c: Color) -> str:
    return "#%02X%02X%02X" % tuple(c)


def normalize_hex(v: str) -> str:
    return rgb_to_hex(hex_to_rgb(v))


def luminance(c: Color) -> float:
    def ch(v: int) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a: Color, b: Color) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a: Color, b: Color, t: float) -> Color:
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))


def clamp_num(v, lo: float, hi: float, label: str = "value") -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(f"{label} must be a number")
    return float(min(hi, max(lo, v)))


@dataclass(frozen=True)
class Theme:
    name: str
    background: Color
    panel: Color
    text: Color
    accent: Color
    accent2: Color
    light_square: Color
    dark_square: Color
    board_border: Color
    white_piece: Color
    black_piece: Color
    legal: Color
    selected: Color
    last_move: Color
    check: Color
    button: Color
    glow: float = 0.6
    pattern: str = "rain"
    particle_density: float = 0.6

    def with_(self, **kw) -> "Theme":
        return replace(self, **kw)

    def to_dict(self) -> dict:
        d: dict = {"name": self.name, "glow": self.glow, "pattern": self.pattern,
                   "particle_density": self.particle_density}
        for f in COLOR_FIELDS:
            d[f] = rgb_to_hex(getattr(self, f))
        return d

    @staticmethod
    def from_dict(d) -> "Theme":
        """Validate untrusted data. Raises ValueError on anything malformed."""
        if not isinstance(d, dict):
            raise ValueError("Theme data must be a JSON object")
        name = d.get("name")
        if not isinstance(name, str) or not name.strip() or len(name) > 40:
            raise ValueError("Theme needs a name (1-40 characters)")
        vals = {}
        for f in COLOR_FIELDS:
            if f not in d or not is_hex(d[f]):
                raise ValueError(f"Invalid or missing colour '{f}'")
            vals[f] = hex_to_rgb(d[f])
        pattern = d.get("pattern", "rain")
        if pattern not in PATTERNS:
            raise ValueError(f"Unknown pattern {pattern!r}")
        return Theme(name=name.strip(), glow=clamp_num(d.get("glow", 0.6), 0, 1, "glow"), pattern=pattern,
                     particle_density=clamp_num(d.get("particle_density", 0.6), 0, 1, "particle_density"), **vals)


def fix_contrast(t: Theme) -> tuple[Theme, list[str]]:
    """Return a theme meeting minimum contrast rules plus notes on what was adjusted."""
    notes: list[str] = []

    def tc(c: Color) -> float:
        return min(contrast(c, t.background), contrast(c, t.panel))

    text = t.text
    if tc(text) < 4.5:
        text = max([text, (255, 255, 255), (0, 0, 0)], key=tc)
        notes.append("Text colour adjusted for readability")
    accent = t.accent
    target = (255, 255, 255) if luminance(t.background) < 0.5 else (0, 0, 0)
    for _ in range(12):
        if contrast(accent, t.background) >= 3:
            break
        accent = mix(accent, target, 0.2)
    if accent != t.accent:
        notes.append("Accent colour adjusted for contrast")
    light, dark = t.light_square, t.dark_square
    for _ in range(12):
        if contrast(light, dark) >= 1.35:
            break
        light, dark = mix(light, (255, 255, 255), 0.15), mix(dark, (0, 0, 0), 0.15)
    if (light, dark) != (t.light_square, t.dark_square):
        notes.append("Board squares adjusted so they are distinguishable")
    wp, bp = t.white_piece, t.black_piece
    for _ in range(12):
        if contrast(wp, bp) >= 5:
            break
        wp, bp = mix(wp, (255, 255, 255), 0.2), mix(bp, (0, 0, 0), 0.2)
    if (wp, bp) != (t.white_piece, t.black_piece):
        notes.append("Piece colours adjusted so both sides are distinct")
    return t.with_(text=text, accent=accent, light_square=light, dark_square=dark,
                   white_piece=wp, black_piece=bp), notes


_ORDER = ("background", "panel", "text", "accent", "accent2", "light_square", "dark_square",
          "white_piece", "black_piece", "legal", "selected", "last_move", "check")


def _mk(name: str, *hexes: str) -> Theme:
    vals = dict(zip(_ORDER, (hex_to_rgb(h) for h in hexes)))
    vals["board_border"] = vals["accent2"]
    vals["button"] = vals["panel"]
    return Theme(name=name, **vals)


_MATRIX = ("#020503", "#07110A", "#B8FFC8", "#00FF41", "#008F11", "#0F5A26", "#04200E",
           "#E8FFEE", "#0A0F0B", "#00FF41", "#7CFF9B", "#1E8F3A", "#FF3355")
PRESETS: dict[str, Theme] = {t.name: t for t in [
    _mk("Matrix Green", *_MATRIX),
    _mk("Monochrome Noir", "#0A0A0A", "#141414", "#EDEDED", "#FFFFFF", "#8A8A8A", "#7A7A7A", "#2A2A2A",
        "#FFFFFF", "#111111", "#FFFFFF", "#CCCCCC", "#555555", "#FF4444"),
    _mk("Emerald Terminal", "#03100C", "#08201A", "#C9FFE9", "#2EE6A6", "#12805C", "#17795B", "#073B2B",
        "#EFFFF8", "#04140E", "#2EE6A6", "#8CFFD6", "#1F9C75", "#FF4D6D"),
    _mk("Cyan Cyber", "#030B12", "#08172A", "#D2F6FF", "#00E5FF", "#007C99", "#1B6F8F", "#0A2A44",
        "#F0FCFF", "#06121D", "#00E5FF", "#8AF3FF", "#1F8FB5", "#FF4D6D"),
    _mk("Amber Terminal", "#100A02", "#201505", "#FFE7B8", "#FFB000", "#995F00", "#8A5A12", "#2E1C05",
        "#FFF4DC", "#150D03", "#FFB000", "#FFD479", "#B37A1B", "#FF4D4D"),
    _mk("Violet Neon", "#0A0412", "#160A26", "#EBD9FF", "#B44CFF", "#6A1FB0", "#5B2C8F", "#1F0F36",
        "#F7EEFF", "#0D0617", "#B44CFF", "#D8A3FF", "#7B3BC2", "#FF4D88"),
    _mk("Custom Theme", *_MATRIX),
]}
DEFAULT_THEME = PRESETS["Matrix Green"]
