"""Chessboard representation and text display with Unicode symbols."""

FILES = "abcdefgh"

# Piece codes: uppercase = white, lowercase = black (FEN style).
UNICODE_PIECES = {
    "K": "♔", "Q": "♕", "R": "♖", "B": "♗", "N": "♘", "P": "♙",
    "k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟",
}

EMPTY_SQUARE = "·"  # middle dot


def starting_board():
    """Return the standard starting position as 8 rows, rank 8 first.

    Each row is a list of 8 piece codes (files a..h); None means an empty square.
    """
    back_rank = ["R", "N", "B", "Q", "K", "B", "N", "R"]
    return [
        [p.lower() for p in back_rank],
        ["p"] * 8,
        *([None] * 8 for _ in range(4)),
        ["P"] * 8,
        list(back_rank),
    ]


def board_to_text(board=None):
    """Return the board as text with Unicode pieces, white at the bottom."""
    if board is None:
        board = starting_board()
    header = "  " + " ".join(FILES)
    lines = [header]
    for index, row in enumerate(board):
        rank = 8 - index
        squares = " ".join(UNICODE_PIECES[p] if p else EMPTY_SQUARE for p in row)
        lines.append(f"{rank} {squares} {rank}")
    lines.append(header)
    return "\n".join(lines)


def display_board(board=None):
    """Print the board. With no arguments, prints the starting position."""
    print(board_to_text(board))


if __name__ == "__main__":
    display_board()
