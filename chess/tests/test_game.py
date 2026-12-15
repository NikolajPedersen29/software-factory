import os
import subprocess
import sys
from pathlib import Path

from chess.board import board_to_text, starting_board
from chess.game import play
from chess.moves import make_move

REPO_ROOT = Path(__file__).resolve().parents[2]


def run_game(lines):
    """Play a game with scripted input; return (prompts, outputs)."""
    remaining = list(lines)
    prompts = []
    outputs = []

    def fake_input(prompt):
        prompts.append(prompt)
        if not remaining:
            raise EOFError
        return remaining.pop(0)

    play(input_func=fake_input, output=outputs.append)
    return prompts, outputs


def errors(outputs):
    return [line for line in outputs if line.startswith("Error:")]


def test_white_moves_first():
    """AC5: when the game starts, the starting board is shown and white moves first."""
    prompts, outputs = run_game(["quit"])
    assert outputs[0] == board_to_text(starting_board())
    assert prompts[0] == "White to move: "


def test_valid_move_updates_board_and_switches_turn():
    """AC1: a valid move updates the board and it becomes the next player's turn."""
    prompts, outputs = run_game(["e2 e4", "quit"])
    expected = make_move(starting_board(), "e2", "e4")
    assert board_to_text(expected) in outputs
    assert prompts == ["White to move: ", "Black to move: "]
    assert errors(outputs) == []


def test_turns_alternate_over_several_moves():
    """AC1: turns keep alternating white, black, white."""
    prompts, outputs = run_game(["e2 e4", "e7 e5", "g1 f3", "quit"])
    board = starting_board()
    for move in [("e2", "e4"), ("e7", "e5"), ("g1", "f3")]:
        board = make_move(board, *move)
    assert outputs[-2] == board_to_text(board)
    assert prompts == [
        "White to move: ", "Black to move: ", "White to move: ", "Black to move: "
    ]


def test_illegal_move_shows_error_and_repeats_turn():
    """AC2: an illegal move shows an error and the same player moves again."""
    prompts, outputs = run_game(["e2 e5", "quit"])
    assert len(errors(outputs)) == 1
    assert prompts == ["White to move: ", "White to move: "]
    # The board was not printed again after the illegal move.
    assert outputs.count(board_to_text(starting_board())) == 1


def test_garbage_input_shows_error_and_repeats_turn():
    """AC2: input that is not a move shows an error and the same player moves again."""
    prompts, outputs = run_game(["hello", "z9 e4", "e2", "", "quit"])
    assert len(errors(outputs)) == 4
    assert prompts == ["White to move: "] * 5


def test_moving_opponent_piece_shows_error_and_repeats_turn():
    """AC4: moving an opponent's piece shows an error and the turn repeats."""
    prompts, outputs = run_game(["e7 e5", "quit"])
    assert errors(outputs) == ["Error: The piece on e7 belongs to your opponent."]
    assert prompts == ["White to move: ", "White to move: "]


def test_black_moving_white_piece_is_rejected():
    """AC4: black may not move a white piece either."""
    prompts, outputs = run_game(["e2 e4", "d2 d4", "quit"])
    assert errors(outputs) == ["Error: The piece on d2 belongs to your opponent."]
    assert prompts == ["White to move: ", "Black to move: ", "Black to move: "]


def test_moving_from_empty_square_shows_error_and_repeats_turn():
    """AC4: moving from an empty square shows an error and the turn repeats."""
    prompts, outputs = run_game(["e4 e5", "quit"])
    assert errors(outputs) == ["Error: There is no piece on e4."]
    assert prompts == ["White to move: ", "White to move: "]


def test_quit_ends_game():
    """AC3: typing 'quit' ends the game without asking for more input."""
    prompts, outputs = run_game(["quit", "e2 e4"])
    assert prompts == ["White to move: "]
    assert outputs[-1] == "Game ended."


def test_quit_program_exits():
    """AC3: `python -m chess` exits with code 0 after 'quit'."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        [sys.executable, "-m", "chess"],
        cwd=REPO_ROOT,
        env=env,
        input=b"e2 e4\nquit\ne7 e5\n",
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    out = result.stdout.decode("utf-8").replace("\r\n", "\n")
    assert "White to move: " in out
    assert "Black to move: " in out
    assert "Game ended." in out
    assert "Error" not in out


def test_end_of_input_ends_game():
    """End of input (Ctrl-D) ends the game cleanly."""
    prompts, outputs = run_game([])
    assert outputs[-1] == "Game ended."
