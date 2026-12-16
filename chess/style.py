"""Board style: coloured board rendering for the terminal (ANSI escape codes).

The style is fixed (not customizable):

- Board: alternating light and dark squares. a1 is a dark square, h1 is light.
- White pieces are drawn in a light colour, black pieces in a dark colour.
- A piece drawn on its own (``render_piece``) gets a contrasting background:
  white pieces on a dark background, black pieces on a light background.
"""

from chess.board import FILES, UNICODE_PIECES, starting_board

RESET = "\x1b[0m"

# 256-colour ANSI palette.
LIGHT_SQUARE_BG = "\x1b[48;5;180m"  # light tan
DARK_SQUARE_BG = "\x1b[48;5;94m"    # brown
WHITE_PIECE_FG = "\x1b[1;38;5;231m"  # bold bright white
BLACK_PIECE_FG = "\x1b[1;38;5;16m"   # bold black

# Backgrounds used when a piece is drawn on its own.
WHITE_PIECE_BG = "\x1b[48;5;236m"  # dark grey
BLACK_PIECE_BG = "\x1b[48;5;255m"  # near white

# Solid filled glyphs for both sides; colour tells white and black apart.
_FILLED = {"K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞", "P": "♟"}


def is_light_square(row, col):
    """Return True if the square at (row, col) is light. Row 0 is rank 8."""
    return (row + col) % 2 == 0


def piece_foreground(piece):
    """Return the ANSI foreground code for a piece.

    The colour depends only on the player (upper case = white, lower case = black),
    never on the square the piece stands on.
    """
    return WHITE_PIECE_FG if piece.isupper() else BLACK_PIECE_FG


def piece_colours(piece):
    """Return (foreground, background) ANSI codes for a piece drawn on its own."""
    bg = WHITE_PIECE_BG if piece.isupper() else BLACK_PIECE_BG
    return piece_foreground(piece), bg


def _glyph(piece):
    return _FILLED[piece.upper()]


def render_piece(piece):
    """Return a coloured piece: white pieces light on dark, black pieces dark on light."""
    if piece not in UNICODE_PIECES:
        raise ValueError(f"Unknown piece: {piece!r}")
    fg, bg = piece_colours(piece)
    return f"{bg}{fg} {_glyph(piece)} {RESET}"


def render_square(piece, light):
    """Return one board square (3 characters wide) with the square colour as background."""
    bg = LIGHT_SQUARE_BG if light else DARK_SQUARE_BG
    if piece is None:
        return f"{bg}   {RESET}"
    return f"{bg}{piece_foreground(piece)} {_glyph(piece)} {RESET}"


def board_to_coloured_text(board=None):
    """Return the board with light and dark squares and coloured pieces, white at the bottom."""
    if board is None:
        board = starting_board()
    header = "  " + "".join(f" {f} " for f in FILES)
    lines = [header]
    for row_index, row in enumerate(board):
        rank = 8 - row_index
        squares = "".join(
            render_square(piece, is_light_square(row_index, col))
            for col, piece in enumerate(row)
        )
        lines.append(f"{rank} {squares} {rank}")
    lines.append(header)
    return "\n".join(lines)
