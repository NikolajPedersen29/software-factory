import io
import re

from chess.__main__ import choose_renderer
from chess.board import board_to_text, starting_board
from chess.game import play
from chess.style import (
    BLACK_PIECE_BG,
    BLACK_PIECE_FG,
    DARK_SQUARE_BG,
    LIGHT_SQUARE_BG,
    RESET,
    WHITE_PIECE_BG,
    WHITE_PIECE_FG,
    board_to_coloured_text,
    is_light_square,
    render_piece,
)

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def square_backgrounds(text):
    """Return an 8x8 grid of the square background code used on each board row."""
    grid = []
    for line in text.split("\n")[1:9]:
        grid.append(re.findall(r"\x1b\[48;5;\d+m", line))
    return grid


def test_board_has_alternating_light_and_dark_squares():
    """AC1: the board rendering shows alternating light and dark squares."""
    grid = square_backgrounds(board_to_coloured_text())
    assert len(grid) == 8 and all(len(row) == 8 for row in grid)
    for r in range(8):
        for c in range(8):
            expected = LIGHT_SQUARE_BG if (r + c) % 2 == 0 else DARK_SQUARE_BG
            assert grid[r][c] == expected
            if c > 0:
                assert grid[r][c] != grid[r][c - 1]
            if r > 0:
                assert grid[r][c] != grid[r - 1][c]


def test_board_corner_squares_follow_chess_convention():
    """AC1: a1 is dark and h1 is light (light square on each player's right)."""
    assert not is_light_square(7, 0)  # a1
    assert is_light_square(7, 7)      # h1
    assert is_light_square(0, 0)      # a8
    assert not is_light_square(0, 7)  # h8


def test_coloured_board_keeps_layout_and_pieces():
    plain = ANSI.sub("", board_to_coloured_text())
    lines = plain.split("\n")
    assert len(lines) == 10
    assert lines[0].split() == list("abcdefgh")
    assert lines[1].startswith("8 ") and lines[8].startswith("1 ")
    assert plain.count("♚") == 2 and plain.count("♟") == 16


def test_coloured_board_piece_colours_on_board():
    text = board_to_coloured_text()
    lines = text.split("\n")
    assert BLACK_PIECE_FG in lines[1] and WHITE_PIECE_FG not in lines[1]
    assert WHITE_PIECE_FG in lines[8] and BLACK_PIECE_FG not in lines[8]
    assert WHITE_PIECE_FG not in lines[4] and BLACK_PIECE_FG not in lines[4]


def test_white_piece_light_details_on_dark_background():
    """AC2: a white piece is drawn light on a dark background."""
    for piece in "KQRBNP":
        out = render_piece(piece)
        assert WHITE_PIECE_FG in out and WHITE_PIECE_BG in out
        assert out.endswith(RESET)
    assert _brightness(WHITE_PIECE_FG) > _brightness(WHITE_PIECE_BG)


def test_black_piece_dark_details_on_light_background():
    """AC3: a black piece is drawn dark on a light background."""
    for piece in "kqrbnp":
        out = render_piece(piece)
        assert BLACK_PIECE_FG in out and BLACK_PIECE_BG in out
        assert out.endswith(RESET)
    assert _brightness(BLACK_PIECE_FG) < _brightness(BLACK_PIECE_BG)


def test_render_piece_rejects_unknown_piece():
    import pytest

    with pytest.raises(ValueError):
        render_piece("X")


def test_play_uses_given_renderer():
    outputs = []
    play(input_func=lambda _: "quit", output=outputs.append, render=board_to_coloured_text)
    assert outputs[0] == board_to_coloured_text(starting_board())


def test_choose_renderer():
    class Tty(io.StringIO):
        def isatty(self):
            return True

    assert choose_renderer(Tty(), {}) is board_to_coloured_text
    assert choose_renderer(io.StringIO(), {}) is board_to_text
    assert choose_renderer(Tty(), {"NO_COLOR": "1"}) is board_to_text


def _brightness(code):
    """Approximate brightness of a 256-colour code (greyscale/cube colours used here)."""
    n = int(re.search(r"5;(\d+)m", code).group(1))
    if n == 16:
        return 0
    if n == 231:
        return 255
    if 232 <= n <= 255:
        return 8 + (n - 232) * 10
    raise AssertionError(f"unexpected colour {n}")
