"""Entry point: `python -m chess` starts a two-player game."""

import os
import sys

from chess.board import board_to_text
from chess.clock import DEFAULT_TIME_LIMIT
from chess.computer_opponent import ComputerOpponent
from chess.game import play
from chess.stats import DEFAULT_STATS_PATH
from chess.style import board_to_coloured_text


def choose_renderer(stream=None, environ=None):
    """Use the coloured board in a real terminal, plain text otherwise (or if NO_COLOR is set)."""
    stream = sys.stdout if stream is None else stream
    environ = os.environ if environ is None else environ
    if "NO_COLOR" in environ:
        return board_to_text
    isatty = getattr(stream, "isatty", None)
    if isatty is not None and isatty():
        return board_to_coloured_text
    return board_to_text


def ask_play_computer(input_func=input):
    """Ask whether to play against the computer; anything but y/yes (or EOF) is no."""
    try:
        answer = input_func("Play against the computer? (y/n) ")
    except EOFError:
        return False
    return answer.strip().lower() in ("y", "yes")


def main():
    # Only ask in an interactive terminal; piped input stays a two-player game.
    asks = sys.stdin is not None and sys.stdin.isatty()
    computer = ComputerOpponent() if asks and ask_play_computer() else None
    play(
        computer=computer,
        render=choose_renderer(),
        time_limit=DEFAULT_TIME_LIMIT,
        stats_path=DEFAULT_STATS_PATH,
    )


if __name__ == "__main__":
    main()
