import pytest

from chess.board import starting_board
from chess.moves import is_legal_move, legal_moves, make_move, parse_square


def empty_board():
    return [[None] * 8 for _ in range(8)]


def place(board, square, piece):
    row, col = parse_square(square)
    board[row][col] = piece
    return board


def piece_at(board, square):
    row, col = parse_square(square)
    return board[row][col]


# --- Pawns ---------------------------------------------------------------

def test_pawn_moves_one_forward_from_second_rank():
    """AC1: a pawn on the 2nd rank moving one forward lands on the 3rd rank."""
    board = make_move(starting_board(), "e2", "e3")
    assert piece_at(board, "e3") == "P"
    assert piece_at(board, "e2") is None


def test_pawn_moves_two_forward_from_starting_position():
    """AC2: a pawn on the 2nd rank may move two squares to the 4th rank."""
    board = make_move(starting_board(), "d2", "d4")
    assert piece_at(board, "d4") == "P"
    assert piece_at(board, "d2") is None


def test_black_pawn_moves_forward_downwards():
    board = starting_board()
    assert legal_moves(board, "e7") == {"e6", "e5"}


def test_pawn_cannot_move_two_squares_after_leaving_start():
    board = place(empty_board(), "e3", "P")
    assert legal_moves(board, "e3") == {"e4"}


def test_pawn_blocked_cannot_move_forward_or_jump():
    board = place(place(empty_board(), "e2", "P"), "e3", "p")
    assert legal_moves(board, "e2") == set()
    board = place(place(empty_board(), "e2", "P"), "e4", "p")
    assert legal_moves(board, "e2") == {"e3"}


def test_pawn_captures_diagonally_from_fifth_rank():
    """AC3: a pawn on the 5th rank captures diagonally onto the enemy's square."""
    board = empty_board()
    place(board, "e5", "P")
    place(board, "d6", "p")
    place(board, "f6", "n")
    assert legal_moves(board, "e5") == {"e6", "d6", "f6"}
    board = make_move(board, "e5", "d6")
    assert piece_at(board, "d6") == "P"
    assert piece_at(board, "e5") is None


def test_pawn_cannot_capture_forward_or_diagonal_to_empty():
    board = place(place(empty_board(), "e5", "P"), "e6", "p")
    assert legal_moves(board, "e5") == set()
    assert not is_legal_move(board, "e5", "d6")


# --- Knights -------------------------------------------------------------

def test_knight_moves_in_l_shape_from_centre():
    """AC4: a knight makes the 8 L-shaped moves from a central square."""
    board = place(empty_board(), "d4", "N")
    assert legal_moves(board, "d4") == {"b3", "b5", "c2", "c6", "e2", "e6", "f3", "f5"}
    board = make_move(board, "d4", "f5")
    assert piece_at(board, "f5") == "N"


def test_knight_in_corner_stays_on_board():
    """AC4 / edges: from a corner only the on-board L-moves are allowed."""
    board = place(empty_board(), "a1", "N")
    assert legal_moves(board, "a1") == {"b3", "c2"}


def test_knight_jumps_over_pieces():
    board = starting_board()
    assert legal_moves(board, "g1") == {"f3", "h3"}


# --- Sliding pieces (cannot jump) ---------------------------------------

def test_rook_stops_at_first_piece():
    """AC5: a rook cannot move over a piece; it stops at (and may capture) the first."""
    board = empty_board()
    place(board, "a1", "R")
    place(board, "a4", "p")
    place(board, "d1", "P")
    moves = legal_moves(board, "a1")
    assert moves == {"a2", "a3", "a4", "b1", "c1"}
    assert not is_legal_move(board, "a1", "a5")
    assert not is_legal_move(board, "a1", "e1")


def test_bishop_stops_at_first_piece():
    """AC5: a bishop cannot move over a piece."""
    board = empty_board()
    place(board, "c1", "B")
    place(board, "e3", "p")
    moves = legal_moves(board, "c1")
    assert "d2" in moves and "e3" in moves
    assert "f4" not in moves


def test_queen_stops_at_first_piece():
    """AC5: a queen cannot move over a piece in any direction."""
    board = empty_board()
    place(board, "d4", "Q")
    place(board, "d6", "p")
    place(board, "f6", "P")
    moves = legal_moves(board, "d4")
    assert "d5" in moves and "d6" in moves and "d7" not in moves
    assert "e5" in moves and "f6" not in moves and "g7" not in moves
    assert len(legal_moves(place(empty_board(), "d4", "Q"), "d4")) == 27


def test_sliding_pieces_blocked_in_starting_position():
    board = starting_board()
    for square in ("a1", "c1", "d1", "f1", "h1"):
        assert legal_moves(board, square) == set()


# --- King ----------------------------------------------------------------

def test_king_moves_one_square_any_direction():
    board = place(empty_board(), "e4", "K")
    assert legal_moves(board, "e4") == {"d3", "d4", "d5", "e3", "e5", "f3", "f4", "f5"}
    board = place(empty_board(), "h8", "k")
    assert legal_moves(board, "h8") == {"g8", "g7", "h7"}


# --- Own pieces and board edges -----------------------------------------

@pytest.mark.parametrize("piece, start, target", [
    ("R", "a1", "a2"),
    ("B", "c1", "d2"),
    ("Q", "d1", "e2"),
    ("N", "b1", "d2"),
    ("K", "e1", "e2"),
    ("P", "e4", "e5"),
])
def test_cannot_move_onto_own_piece(piece, start, target):
    """AC6: no piece may move to a square held by a friendly piece."""
    board = place(place(empty_board(), start, piece), target, "P")
    assert not is_legal_move(board, start, target)
    with pytest.raises(ValueError):
        make_move(board, start, target)


def test_pawn_cannot_capture_own_piece_diagonally():
    """AC6: a pawn cannot capture a friendly piece."""
    board = place(place(empty_board(), "e4", "P"), "d5", "N")
    assert not is_legal_move(board, "e4", "d5")


def test_black_cannot_capture_black():
    """AC6 for black pieces."""
    board = starting_board()
    assert not is_legal_move(board, "a8", "a7")
    assert not is_legal_move(board, "b8", "d7")


@pytest.mark.parametrize("target", ["i1", "a0", "a9", "z5", "", "e22"])
def test_moves_off_the_board_are_illegal(target):
    board = place(empty_board(), "a1", "R")
    assert not is_legal_move(board, "a1", target)


def test_no_move_from_empty_square():
    assert legal_moves(empty_board(), "e4") == set()
    assert not is_legal_move(empty_board(), "e4", "e5")


def test_make_move_does_not_change_original_board():
    board = starting_board()
    make_move(board, "e2", "e4")
    assert piece_at(board, "e2") == "P"
    assert piece_at(board, "e4") is None
