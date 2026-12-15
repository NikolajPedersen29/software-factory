import pytest

from chess.board import starting_board
from chess.moves import is_legal_move, legal_moves, parse_square


def empty_board():
    return [[None] * 8 for _ in range(8)]


def place(board, square, piece):
    f, r = parse_square(square)
    board[7 - r][f] = piece
    return board


# AC1: pawn on its starting square can move one or two squares forward.
def test_white_pawn_from_start_moves_one_or_two():
    assert legal_moves(starting_board(), "e2") == {"e3", "e4"}


def test_black_pawn_from_start_moves_one_or_two():
    assert legal_moves(starting_board(), "d7") == {"d6", "d5"}


def test_pawn_not_on_start_moves_only_one():
    board = place(empty_board(), "e3", "P")
    assert legal_moves(board, "e3") == {"e4"}


def test_pawn_blocked_cannot_move_forward():
    board = place(place(empty_board(), "e2", "P"), "e3", "p")
    assert legal_moves(board, "e2") == set()
    board = place(place(empty_board(), "e2", "P"), "e4", "p")
    assert legal_moves(board, "e2") == {"e3"}


# AC2: pawn captures one square diagonally, only enemy pieces.
def test_pawn_captures_diagonally():
    board = starting_board()
    place(board, "d3", "p")
    place(board, "f3", "n")
    assert legal_moves(board, "e2") == {"e3", "e4", "d3", "f3"}


def test_pawn_does_not_capture_own_piece_or_move_diagonally_to_empty():
    board = place(empty_board(), "e2", "P")
    place(board, "d3", "N")
    assert not is_legal_move(board, "e2", "d3")
    assert not is_legal_move(board, "e2", "f3")


def test_black_pawn_captures_downwards():
    board = place(place(empty_board(), "e5", "p"), "d4", "P")
    assert legal_moves(board, "e5") == {"e4", "d4"}


# AC3: rook moves any number of squares horizontally/vertically.
def test_rook_on_open_board_moves_along_rank_and_file():
    board = place(empty_board(), "d4", "R")
    moves = legal_moves(board, "d4")
    assert {"a4", "b4", "c4", "e4", "f4", "g4", "h4"} <= moves
    assert {"d1", "d2", "d3", "d5", "d6", "d7", "d8"} <= moves
    assert len(moves) == 14


def test_rook_stops_at_own_piece_and_captures_enemy():
    board = place(empty_board(), "a1", "R")
    place(board, "d1", "N")
    place(board, "a5", "p")
    assert legal_moves(board, "a1") == {"b1", "c1", "a2", "a3", "a4", "a5"}


def test_rook_in_starting_position_cannot_move():
    assert legal_moves(starting_board(), "a1") == set()


# AC4: knight moves in an L-shape and jumps over pieces.
def test_knight_from_starting_square():
    assert legal_moves(starting_board(), "g1") == {"f3", "h3"}


def test_knight_in_centre_has_eight_moves():
    board = place(empty_board(), "d4", "N")
    assert legal_moves(board, "d4") == {"b3", "b5", "c2", "c6", "e2", "e6", "f3", "f5"}


def test_knight_captures_enemy_not_own():
    board = place(empty_board(), "d4", "N")
    place(board, "e6", "p")
    place(board, "f5", "P")
    moves = legal_moves(board, "d4")
    assert "e6" in moves and "f5" not in moves


# AC5: bishop moves any number of squares diagonally.
def test_bishop_on_open_board_moves_diagonally():
    board = place(empty_board(), "c1", "B")
    assert legal_moves(board, "c1") == {"b2", "a3", "d2", "e3", "f4", "g5", "h6"}


def test_bishop_blocked_and_capture():
    board = place(empty_board(), "d4", "B")
    place(board, "f6", "p")
    place(board, "b2", "P")
    moves = legal_moves(board, "d4")
    assert "e5" in moves and "f6" in moves and "g7" not in moves
    assert "c3" in moves and "b2" not in moves
    assert "d5" not in moves


# AC6: queen moves any number of squares in all eight directions.
def test_queen_on_open_board():
    board = place(empty_board(), "d4", "Q")
    moves = legal_moves(board, "d4")
    assert {"d8", "d1", "a4", "h4", "a1", "h8", "a7", "g1"} <= moves
    assert len(moves) == 27
    assert "e6" not in moves  # not a queen move


def test_queen_in_starting_position_cannot_move():
    assert legal_moves(starting_board(), "d1") == set()


# AC7: king moves one square in any direction.
def test_king_in_centre_moves_one_square():
    board = place(empty_board(), "e4", "K")
    assert legal_moves(board, "e4") == {"d3", "d4", "d5", "e3", "e5", "f3", "f4", "f5"}


def test_king_captures_enemy_not_own():
    board = place(empty_board(), "e4", "K")
    place(board, "e5", "p")
    place(board, "d4", "P")
    moves = legal_moves(board, "e4")
    assert "e5" in moves and "d4" not in moves and "e6" not in moves


# Edge of the board (open question 1): moves never leave the board.
def test_pieces_in_corner_stay_on_board():
    board = place(empty_board(), "a1", "K")
    assert legal_moves(board, "a1") == {"a2", "b1", "b2"}
    board = place(empty_board(), "h8", "N")
    assert legal_moves(board, "h8") == {"f7", "g6"}


def test_empty_square_has_no_moves():
    assert legal_moves(starting_board(), "e4") == set()


def test_invalid_square_raises():
    with pytest.raises(ValueError):
        legal_moves(starting_board(), "z9")
