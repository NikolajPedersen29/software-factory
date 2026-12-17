"""Game loop for two players on one machine.

Players take turns typing moves like ``e2 e4``. White moves first.
Typing ``quit`` ends the game. End of input (Ctrl-D) also ends the game.
After each move the game announces check, and ends on checkmate or stalemate.

With a ``time_limit`` each player has a total clock for the whole game (no
increment). Both clocks are shown before each move; a player whose own clock
reaches 0 loses.

With a ``stats_path`` the totals are shown when the game starts and the result
(win or draw) is added to that file when the game ends. A quit is not saved.
"""

import time

from chess.board import board_to_text, starting_board
from chess.check import game_status, leaves_king_in_check
from chess.clock import ChessClock
from chess.moves import is_legal_move, make_move, parse_square
from chess.stats import BLACK_WINS, DRAW, WHITE_WINS, format_stats, load_stats, save_result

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

    Returns the result ('White wins', 'Black wins' or 'Draw') if the game is
    over, else None.
    """
    status = game_status(board, player)
    if status == "checkmate":
        winner = BLACK if player == WHITE else WHITE
        output(f"Checkmate! {winner.capitalize()} wins.")
        output("Game over.")
        return win_result(winner)
    if status == "stalemate":
        output("Stalemate! The game is a draw.")
        output("Game over.")
        return DRAW
    if status == "check":
        output("Check!")
    return None


def win_result(winner):
    """Return the statistics result for a win by `winner` ('white' or 'black')."""
    return WHITE_WINS if winner == WHITE else BLACK_WINS


def play(
    input_func=input,
    output=print,
    board=None,
    player=WHITE,
    render=board_to_text,
    time_limit=None,
    clock=time.monotonic,
    stats_path=None,
    computer=None,
):
    """Run the game loop until the game is over, a player types 'quit' or input ends.

    Returns the result ('White wins', 'Black wins' or 'Draw'), or None if the
    game was quit. With `stats_path` the totals in that file are shown first
    and a finished game's result is added to it (None: no statistics).

    `board` and `player` let the game start from a given position (default:
    the starting position with white to move). `render` turns a board into
    text (default: plain Unicode text). `time_limit` is the starting time in
    seconds on each player's clock (None: untimed game). `clock` returns the
    current time in seconds; tests can pass a fake clock. `computer` is an
    optional ComputerOpponent that plays its colour; its moves are announced
    like "Black plays e7 e5".
    """
    if stats_path is not None:
        output(format_stats(load_stats(stats_path)))
    result = _run_game(
        input_func, output, board, player, render, time_limit, clock, computer
    )
    if result is not None and stats_path is not None:
        save_result(result, stats_path)
    return result


def _run_game(
    input_func, output, board, player, render, time_limit, clock, computer=None
):
    """The game loop itself; returns the result, or None if the game was quit."""
    if board is None:
        board = starting_board()
    chess_clock = None if time_limit is None else ChessClock(time_limit, clock)
    output(render(board))
    result = announce(board, player, output)
    if result:
        return result
    while True:
        if computer is not None and player == computer.color:
            from_square, to_square = computer.choose_move(board)
            output(f"{player.capitalize()} plays {from_square} {to_square}")
            board = make_move(board, from_square, to_square)
            output(render(board))
            player = BLACK if player == WHITE else WHITE
            result = announce(board, player, output)
            if result:
                return result
            continue
        if chess_clock:
            output(chess_clock.display())
            chess_clock.start()
        try:
            text = input_func(f"{player.capitalize()} to move: ")
        except EOFError:
            output("")
            output("Game ended.")
            return None
        if chess_clock and chess_clock.stop(player):
            winner = BLACK if player == WHITE else WHITE
            output(chess_clock.display())
            output(f"{player.capitalize()}'s time is up! {winner.capitalize()} wins.")
            output("Game over.")
            return win_result(winner)
        if text.strip().lower() == "quit":
            output("Game ended.")
            return None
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
        result = announce(board, player, output)
        if result:
            return result
