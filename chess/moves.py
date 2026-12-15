"""Basic move rules for each chess piece.

Squares are written in algebraic notation ("e2"). The board is the 8x8 list
from ``chess.board`` (rank 8 first, uppercase = white, lowercase = black).

Only basic moves and captures are covered. Castling, en passant, promotion
and check/checkmate are not handled: a move that leaves the own king in
check is still returned here.
"""

from chess.board import FILES

ROOK_DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
BISHOP_DIRECTIONS = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
QUEEN_DIRECTIONS = ROOK_DIRECTIONS + BISHOP_DIRECTIONS
KING_STEPS = QUEEN_DIRECTIONS
KNIGHT_STEPS = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]


def parse_square(square):
    """Convert "e2" to (file_index, rank_index), both 0..7 (a=0, rank 1=0)."""
    if len(square) != 2 or square[0] not in FILES or square[1] not in "12345678":
        raise ValueError(f"Invalid square: {square!r}")
    return FILES.index(square[0]), int(square[1]) - 1


def square_name(file_index, rank_index):
    """Convert (file_index, rank_index) back to "e2"."""
    return f"{FILES[file_index]}{rank_index + 1}"


def _on_board(file_index, rank_index):
    return 0 <= file_index < 8 and 0 <= rank_index < 8


def _get(board, file_index, rank_index):
    return board[7 - rank_index][file_index]


def _is_white(piece):
    return piece.isupper()


def _is_opponent(piece, other):
    return other is not None and _is_white(piece) != _is_white(other)


def _slide(board, piece, f, r, directions):
    moves = set()
    for df, dr in directions:
        nf, nr = f + df, r + dr
        while _on_board(nf, nr):
            target = _get(board, nf, nr)
            if target is None:
                moves.add(square_name(nf, nr))
            else:
                if _is_opponent(piece, target):
                    moves.add(square_name(nf, nr))
                break
            nf, nr = nf + df, nr + dr
    return moves


def _step(board, piece, f, r, steps):
    moves = set()
    for df, dr in steps:
        nf, nr = f + df, r + dr
        if not _on_board(nf, nr):
            continue
        target = _get(board, nf, nr)
        if target is None or _is_opponent(piece, target):
            moves.add(square_name(nf, nr))
    return moves


def _pawn_moves(board, piece, f, r):
    moves = set()
    direction = 1 if _is_white(piece) else -1
    start_rank = 1 if _is_white(piece) else 6

    one = r + direction
    if _on_board(f, one) and _get(board, f, one) is None:
        moves.add(square_name(f, one))
        two = r + 2 * direction
        if r == start_rank and _get(board, f, two) is None:
            moves.add(square_name(f, two))

    for df in (-1, 1):
        nf = f + df
        if _on_board(nf, one) and _is_opponent(piece, _get(board, nf, one)):
            moves.add(square_name(nf, one))
    return moves


def legal_moves(board, square):
    """Return the set of squares the piece on ``square`` can move to.

    Returns an empty set if the square is empty.
    """
    f, r = parse_square(square)
    piece = _get(board, f, r)
    if piece is None:
        return set()
    kind = piece.upper()
    if kind == "P":
        return _pawn_moves(board, piece, f, r)
    if kind == "R":
        return _slide(board, piece, f, r, ROOK_DIRECTIONS)
    if kind == "B":
        return _slide(board, piece, f, r, BISHOP_DIRECTIONS)
    if kind == "Q":
        return _slide(board, piece, f, r, QUEEN_DIRECTIONS)
    if kind == "N":
        return _step(board, piece, f, r, KNIGHT_STEPS)
    if kind == "K":
        return _step(board, piece, f, r, KING_STEPS)
    raise ValueError(f"Unknown piece: {piece!r}")


def is_legal_move(board, from_square, to_square):
    """True if the piece on ``from_square`` may move to ``to_square``."""
    return to_square in legal_moves(board, from_square)
