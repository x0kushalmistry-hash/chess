import json
import pytest
from config.character import ALL_KEYS, STYLES, CharacterConfig, PieceAppearance
from config.settings import Settings
from config.themes import PRESETS, Theme, contrast, fix_contrast, hex_to_rgb, is_hex


def test_hex_validation():
    assert hex_to_rgb("#00ff41") == (0, 255, 65)
    assert is_hex("112233") and not is_hex("#12345") and not is_hex(None)
    with pytest.raises(ValueError):
        hex_to_rgb("green")


def test_presets_meet_contrast():
    for t in PRESETS.values():
        f, _ = fix_contrast(t)
        assert min(contrast(f.text, f.background), contrast(f.text, f.panel)) >= 4.5
        assert contrast(f.white_piece, f.black_piece) >= 5
        assert contrast(f.light_square, f.dark_square) >= 1.35


def test_bad_theme_gets_fixed():
    bad = PRESETS["Matrix Green"].with_(text=(10, 20, 10), white_piece=(30, 30, 30))
    f, notes = fix_contrast(bad)
    assert notes and contrast(f.text, f.background) >= 4.5


def test_theme_roundtrip_and_rejection():
    t = PRESETS["Cyan Cyber"]
    assert Theme.from_dict(json.loads(json.dumps(t.to_dict()))) == t
    d = t.to_dict()
    d["accent"] = "nope"
    with pytest.raises(ValueError):
        Theme.from_dict(d)
    d = t.to_dict()
    d["pattern"] = "__import__('os')"
    with pytest.raises(ValueError):
        Theme.from_dict(d)
    with pytest.raises(ValueError):
        Theme.from_dict("not a dict")


def test_character_roundtrip_independent_pieces():
    c = CharacterConfig()
    c.set(True, 6, PieceAppearance(style="Emerald Armor", body="#112233", scale=0.9))
    c2 = CharacterConfig.from_dict(json.loads(json.dumps(c.to_dict())))
    assert c2 == c
    assert c2.get(True, 6).style == "Emerald Armor" and c2.get(False, 6).style == "Classic Minimal"
    assert len(ALL_KEYS) == 12 and len(STYLES) == 10


def test_character_rejects_garbage():
    for bad in ({"pieces": {"zz": {}}}, {"pieces": {"wk": {"style": "Nope"}}}, {"pieces": {"wk": {"body": "red"}}},
                {"pieces": {"wk": {"shadow": "yes"}}}, {}, []):
        with pytest.raises(ValueError):
            CharacterConfig.from_dict(bad)


def test_values_are_clamped():
    ap = PieceAppearance.from_dict({"scale": 99, "glow": -5})
    assert ap.scale == 1.2 and ap.glow == 0.0


def test_settings_roundtrip_and_garbage():
    s = Settings(volume=0.3, sound=False)
    assert Settings.from_dict(s.to_dict()) == s
    assert Settings.from_dict({"volume": "loud", "sound": "no"}) == Settings()
