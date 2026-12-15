"""Basic move rules for chess pieces.

Covers the normal moves of pawn, knight, bishop, rook, queen and king.
Not covered (out of scope): check, checkmate, stalemate, castling,
en passant and promotion.

The board uses the layout from ``chess.board``: 8 rows with rank 8 first,
files a..h left to right, uppercase = white, lowercase = black, None = empty.
Squares are given as algebraic names like ``"e2"``.
"""

from chess.board import FILES

KNIGHT_STEPS = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
KING_STEPS = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)]
ROOK_DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]
BISHOP_DIRECTIONS = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
QUEEN_DIRECTIONS = ROOK_DIRECTIONS + BISHOP_DIRECTIONS


def parse_square(name):
    """Convert a square name like 'e2' to (row, col). Raises ValueError if invalid."""
    if (
        not isinstance(name, str)
        or len(name) != 2
        or name[0] not in FILES
        or name[1] not in "12345678"
    ):
        raise ValueError(f"invalid square: {name!r}")
    return 8 - int(name[1]), FILES.index(name[0])


def square_name(row, col):
    """Convert (row, col) to a square name like 'e2'."""
    return f"{FILES[col]}{8 - row}"


def _on_board(row, col):
    return 0 <= row < 8 and 0 <= col < 8


def _is_white(piece):
    return piece.isupper()


def _is_enemy(piece, other):
    return other is not None and _is_white(piece) != _is_white(other)


def _step_moves(board, row, col, piece, steps):
    """Single-step moves (knight, king): any on-board square not held by a friend."""
    targets = set()
    for dr, dc in steps:
        r, c = row + dr, col + dc
        if _on_board(r, c) and (board[r][c] is None or _is_enemy(piece, board[r][c])):
            targets.add((r, c))
    return targets


def _slide_moves(board, row, col, piece, directions):
    """Sliding moves (bishop, rook, queen): stop at the first piece in each direction."""
    targets = set()
    for dr, dc in directions:
        r, c = row + dr, col + dc
        while _on_board(r, c):
            other = board[r][c]
            if other is None:
                targets.add((r, c))
            else:
                if _is_enemy(piece, other):
                    targets.add((r, c))
                break
            r, c = r + dr, c + dc
    return targets


def _pawn_moves(board, row, col, piece):
    targets = set()
    direction = -1 if _is_white(piece) else 1
    start_row = 6 if _is_white(piece) else 1

    one = row + direction
    if _on_board(one, col) and board[one][col] is None:
        targets.add((one, col))
        two = row + 2 * direction
        if row == start_row and board[two][col] is None:
            targets.add((two, col))

    for dc in (-1, 1):
        r, c = one, col + dc
        if _on_board(r, c) and _is_enemy(piece, board[r][c]):
            targets.add((r, c))
    return targets


def legal_moves(board, square):
    """Return the set of square names the piece on `square` may move to.

    Returns an empty set if the square is empty.
    """
    row, col = parse_square(square)
    piece = board[row][col]
    if piece is None:
        return set()

    kind = piece.upper()
    if kind == "P":
        targets = _pawn_moves(board, row, col, piece)
    elif kind == "N":
        targets = _step_moves(board, row, col, piece, KNIGHT_STEPS)
    elif kind == "K":
        targets = _step_moves(board, row, col, piece, KING_STEPS)
    elif kind == "B":
        targets = _slide_moves(board, row, col, piece, BISHOP_DIRECTIONS)
    elif kind == "R":
        targets = _slide_moves(board, row, col, piece, ROOK_DIRECTIONS)
    elif kind == "Q":
        targets = _slide_moves(board, row, col, piece, QUEEN_DIRECTIONS)
    else:
        raise ValueError(f"unknown piece: {piece!r}")
    return {square_name(r, c) for r, c in targets}


def is_legal_move(board, from_square, to_square):
    """Return True if the piece on `from_square` may move to `to_square`.

    Squares off the board (or otherwise invalid names) are never legal.
    """
    try:
        parse_square(to_square)
        return to_square in legal_moves(board, from_square)
    except ValueError:
        return False


def make_move(board, from_square, to_square):
    """Return a new board with the move played. Raises ValueError if illegal.

    The original board is not changed.
    """
    if not is_legal_move(board, from_square, to_square):
        raise ValueError(f"illegal move: {from_square}-{to_square}")
    new_board = [list(row) for row in board]
    fr, fc = parse_square(from_square)
    tr, tc = parse_square(to_square)
    new_board[tr][tc] = new_board[fr][fc]
    new_board[fr][fc] = None
    return new_board
