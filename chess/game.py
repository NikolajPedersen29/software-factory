"""Game loop for two players on one machine.

Players take turns typing moves like ``e2 e4``. White moves first.
Typing ``quit`` ends the game. End of input (Ctrl-D) also ends the game.
After each move the game announces check, and ends on checkmate or stalemate.
"""

from chess.board import board_to_text, starting_board
from chess.check import game_status, leaves_king_in_check
from chess.moves import is_legal_move, make_move, parse_square

WHITE = "white"
BLACK = "black"


def parse_move(text):
    """Parse input like 'e2 e4' into ('e2', 'e4'). Raises ValueError if invalid."""
    parts = text.strip().lower().split()
    if len(parts) != 2:
        raise ValueError("Please enter a move as two squares, like 'e2 e4'.")
    for part in parts:
        try:
            parse_square(part)
        except ValueError:
            raise ValueError(f"'{part}' is not a square on the board.") from None
    return parts[0], parts[1]


def check_move(board, player, from_square, to_square):
    """Return an error message if the move is not allowed, else None."""
    row, col = parse_square(from_square)
    piece = board[row][col]
    if piece is None:
        return f"There is no piece on {from_square}."
    if (player == WHITE) != piece.isupper():
        return f"The piece on {from_square} belongs to your opponent."
    if not is_legal_move(board, from_square, to_square):
        return f"Illegal move: {from_square} {to_square}."
    if leaves_king_in_check(board, from_square, to_square):
        return f"Illegal move: {from_square} {to_square} leaves your king in check."
    return None


def announce(board, player, output):
    """Announce check, checkmate or stalemate for `player` (the side to move).

    Returns True if the game is over.
    """
    status = game_status(board, player)
    if status == "checkmate":
        winner = BLACK if player == WHITE else WHITE
        output(f"Checkmate! {winner.capitalize()} wins.")
        output("Game over.")
        return True
    if status == "stalemate":
        output("Stalemate! The game is a draw.")
        output("Game over.")
        return True
    if status == "check":
        output("Check!")
    return False


def play(input_func=input, output=print, board=None, player=WHITE, render=board_to_text):
    """Run the game loop until the game is over, a player types 'quit' or input ends.

    `board` and `player` let the game start from a given position (default:
    the starting position with white to move). `render` turns a board into
    text (default: plain Unicode text).
    """
    if board is None:
        board = starting_board()
    output(render(board))
    if announce(board, player, output):
        return
    while True:
        try:
            text = input_func(f"{player.capitalize()} to move: ")
        except EOFError:
            output("")
            output("Game ended.")
            return
        if text.strip().lower() == "quit":
            output("Game ended.")
            return
        try:
            from_square, to_square = parse_move(text)
        except ValueError as error:
            output(f"Error: {error}")
            continue
        message = check_move(board, player, from_square, to_square)
        if message:
            output(f"Error: {message}")
            continue
        board = make_move(board, from_square, to_square)
        output(render(board))
        player =BLACK if player == WHITE else WHITE
        if announce(board, player, output):
            return
