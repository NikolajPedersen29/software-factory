from chess.board import board_to_text, display_board, starting_board

EXPECTED_START = "\n".join([
    "  a b c d e f g h",
    "8 ♜ ♞ ♝ ♛ ♚ ♝ ♞ ♜ 8",
    "7 ♟ ♟ ♟ ♟ ♟ ♟ ♟ ♟ 7",
    "6 · · · · · · · · 6",
    "5 · · · · · · · · 5",
    "4 · · · · · · · · 4",
    "3 · · · · · · · · 3",
    "2 ♙ ♙ ♙ ♙ ♙ ♙ ♙ ♙ 2",
    "1 ♖ ♘ ♗ ♕ ♔ ♗ ♘ ♖ 1",
    "  a b c d e f g h",
])


def test_display_board_no_args_prints_starting_position(capsys):
    """AC1: called with no arguments, it prints the starting position in Unicode."""
    display_board()
    out = capsys.readouterr().out
    assert out == EXPECTED_START + "\n"


def test_board_to_text_default_is_starting_position():
    assert board_to_text() == EXPECTED_START


def test_starting_board_piece_counts():
    board = starting_board()
    assert len(board) == 8 and all(len(row) == 8 for row in board)
    pieces = [p for row in board for p in row if p]
    assert len(pieces) == 32
    assert pieces.count("P") == 8 and pieces.count("p") == 8
    assert board[7][4] == "K" and board[0][4] == "k"
    assert board[7][3] == "Q" and board[0][3] == "q"


def test_starting_board_rows_are_independent():
    board = starting_board()
    board[3][0] = "Q"
    assert board[2][0] is None and board[4][0] is None
