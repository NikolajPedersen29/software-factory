"""Check, checkmate and stalemate.

Builds on the basic move rules in ``chess.moves``. A move is only fully legal
if it does not leave the mover's own king in check. Colours are given as
``"white"`` or ``"black"``.

Not covered (out of scope): castling, en passant, promotion, draw by
repetition and the 50-move rule.
"""

from chess.moves import legal_moves, make_move, parse_square, square_name

WHITE = "white"
BLACK = "black"


def _belongs_to(piece, color):
    return piece is not None and piece.isupper() == (color == WHITE)


def opponent(color):
    return BLACK if color == WHITE else WHITE


def find_king(board, color):
    """Return the square name of `color`'s king, or None if there is none."""
    king = "K" if color == WHITE else "k"
    for r, row in enumerate(board):
        for c, piece in enumerate(row):
            if piece == king:
                return square_name(r, c)
    return None


def is_square_attacked(board, square, by_color):
    """Return True if any piece of `by_color` attacks `square`."""
    row, col = parse_square(square)
    for r, board_row in enumerate(board):
        for c, piece in enumerate(board_row):
            if not _belongs_to(piece, by_color):
                continue
            if piece.upper() == "P":
                # Pawns attack diagonally forward, even onto empty squares.
                direction = -1 if by_color == WHITE else 1
                if row == r + direction and abs(col - c) == 1:
                    return True
            elif square in legal_moves(board, square_name(r, c)):
                return True
    return False


def is_in_check(board, color):
    """Return True if `color`'s king is attacked."""
    king = find_king(board, color)
    return king is not None and is_square_attacked(board, king, opponent(color))


def leaves_king_in_check(board, from_square, to_square):
    """Return True if playing the move would leave the mover's king in check."""
    row, col = parse_square(from_square)
    piece = board[row][col]
    color = WHITE if piece.isupper() else BLACK
    return is_in_check(make_move(board, from_square, to_square), color)


def is_fully_legal_move(board, from_square, to_square):
    """Basic move rules plus: the mover's own king may not be left in check."""
    try:
        if to_square not in legal_moves(board, from_square):
            return False
    except ValueError:
        return False
    return not leaves_king_in_check(board, from_square, to_square)


def all_legal_moves(board, color):
    """Return a list of (from, to) moves `color` may play."""
    moves = []
    for r, row in enumerate(board):
        for c, piece in enumerate(row):
            if not _belongs_to(piece, color):
                continue
            from_square = square_name(r, c)
            for to_square in sorted(legal_moves(board, from_square)):
                if not leaves_king_in_check(board, from_square, to_square):
                    moves.append((from_square, to_square))
    return moves


def has_legal_moves(board, color):
    return bool(all_legal_moves(board, color))


def is_checkmate(board, color):
    """`color` is to move, in check and has no legal moves."""
    return is_in_check(board, color) and not has_legal_moves(board, color)


def is_stalemate(board, color):
    """`color` is to move, not in check and has no legal moves."""
    return not is_in_check(board, color) and not has_legal_moves(board, color)


def game_status(board, color):
    """Return 'checkmate', 'stalemate', 'check' or None for the player to move."""
    in_check = is_in_check(board, color)
    if not has_legal_moves(board, color):
        return "checkmate" if in_check else "stalemate"
    return "check" if in_check else None
