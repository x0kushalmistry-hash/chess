import chess
import pygame
import pytest
from config.character import STYLES, PieceAppearance
from config.themes import PRESETS
from ui.pieces import clear_cache, piece_surface


@pytest.mark.parametrize("style", STYLES)
def test_every_style_renders_every_piece(style):
    pygame.init()
    clear_cache()
    for theme in (PRESETS["Matrix Green"], PRESETS["Amber Terminal"]):
        for color in (True, False):
            for pt in range(1, 7):
                ap = PieceAppearance(style=style, shadow=True, c_scan=True, c_bevel=True, c_dots=True)
                surf = piece_surface(chess.Piece(pt, color), 64, theme, ap)
                assert surf.get_size() == (64, 64)
                assert pygame.mask.from_surface(surf).count() > 150, f"{style} {pt} looks empty"


def test_cache_invalidates_on_appearance_change():
    pygame.init()
    th = PRESETS["Matrix Green"]
    p = chess.Piece(chess.QUEEN, True)
    a = piece_surface(p, 48, th, PieceAppearance())
    b = piece_surface(p, 48, th, PieceAppearance(body="#FF0000"))
    assert a is not b and a is piece_surface(p, 48, th, PieceAppearance())
