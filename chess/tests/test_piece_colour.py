"""Issue #15: piece colour follows the player, not the square."""

import re

import pytest

from chess.style import (
    BLACK_PIECE_FG,
    DARK_SQUARE_BG,
    LIGHT_SQUARE_BG,
    WHITE_PIECE_FG,
    board_to_coloured_text,
    is_light_square,
    piece_foreground,
    render_square,
)

FG = re.compile(r"\x1b\[[0-9;]*38;5;\d+m")


def _foregrounds(text):
    return FG.findall(text)


@pytest.mark.parametrize("piece", "KQRBNP")
def test_white_piece_on_light_square_is_bright_white(piece):
    """AC1"""
    out = render_square(piece, light=True)
    assert LIGHT_SQUARE_BG in out
    assert _foregrounds(out) == [WHITE_PIECE_FG]
    assert WHITE_PIECE_FG == "\x1b[1;38;5;231m"  # bold bright white


@pytest.mark.parametrize("piece", "KQRBNP")
def test_white_piece_on_dark_square_is_bright_white(piece):
    """AC2"""
    out = render_square(piece, light=False)
    assert DARK_SQUARE_BG in out
    assert _foregrounds(out) == [WHITE_PIECE_FG]


@pytest.mark.parametrize("piece", "kqrbnp")
def test_black_piece_on_light_square_is_black(piece):
    """AC3"""
    out = render_square(piece, light=True)
    assert LIGHT_SQUARE_BG in out
    assert _foregrounds(out) == [BLACK_PIECE_FG]
    assert BLACK_PIECE_FG == "\x1b[1;38;5;16m"  # bold black


@pytest.mark.parametrize("piece", "kqrbnp")
def test_black_piece_on_dark_square_is_black(piece):
    """AC4"""
    out = render_square(piece, light=False)
    assert DARK_SQUARE_BG in out
    assert _foregrounds(out) == [BLACK_PIECE_FG]


def test_piece_foreground_depends_only_on_player():
    for piece in "KQRBNP":
        assert piece_foreground(piece) == WHITE_PIECE_FG
    for piece in "kqrbnp":
        assert piece_foreground(piece) == BLACK_PIECE_FG


@pytest.mark.parametrize("piece, expected", [("Q", WHITE_PIECE_FG), ("q", BLACK_PIECE_FG)])
def test_piece_keeps_its_colour_on_every_square_of_the_board(piece, expected):
    """AC1-AC4 on the full board: the same piece on all 64 squares, light and dark."""
    seen_light = seen_dark = False
    for row in range(8):
        for col in range(8):
            board = [[None] * 8 for _ in range(8)]
            board[row][col] = piece
            line = board_to_coloured_text(board).split("\n")[1 + row]
            assert _foregrounds(line) == [expected]
            if is_light_square(row, col):
                seen_light = True
            else:
                seen_dark = True
    assert seen_light and seen_dark
