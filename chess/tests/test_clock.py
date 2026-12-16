"""Tests for issue #13: a total clock per player (5 minutes, no increment)."""

from chess.clock import DEFAULT_TIME_LIMIT, ChessClock, format_time
from chess.game import play


class FakeClock:
    """A clock that only moves when the test says so."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def run_timed_game(moves, time_limit=60, board=None, player="white"):
    """Play scripted moves. Each entry is (seconds the player thinks, input text)."""
    fake = FakeClock()
    remaining = list(moves)
    prompts, outputs = [], []

    def fake_input(prompt):
        prompts.append(prompt)
        if not remaining:
            raise EOFError
        seconds, text = remaining.pop(0)
        fake.now += seconds
        return text

    play(
        input_func=fake_input,
        output=outputs.append,
        board=board,
        player=player,
        time_limit=time_limit,
        clock=fake,
    )
    return prompts, outputs


def clock_lines(outputs):
    return [line for line in outputs if line.startswith("Clock - ")]


def test_default_time_limit_is_five_minutes():
    assert DEFAULT_TIME_LIMIT == 300


def test_format_time():
    assert format_time(300) == "5:00"
    assert format_time(59.9) == "0:59"
    assert format_time(-3) == "0:00"


def test_both_clocks_shown_before_first_move():
    prompts, outputs = run_timed_game([(0, "quit")], time_limit=300)
    assert clock_lines(outputs) == ["Clock - White: 5:00 | Black: 5:00"]
    assert outputs.index(clock_lines(outputs)[0]) == 1  # right after the board


def test_move_within_limit_updates_remaining_time():
    """AC1: a move within the time limit reduces that player's remaining time."""
    prompts, outputs = run_timed_game([(10, "e2 e4"), (25, "e7 e5"), (0, "quit")])
    assert clock_lines(outputs) == [
        "Clock - White: 1:00 | Black: 1:00",
        "Clock - White: 0:50 | Black: 1:00",
        "Clock - White: 0:50 | Black: 0:35",
    ]
    assert prompts == ["White to move: ", "Black to move: ", "White to move: "]


def test_time_spent_on_illegal_moves_counts():
    """The clock keeps running while a player enters invalid moves."""
    prompts, outputs = run_timed_game([(5, "e2 e5"), (5, "e2 e4"), (0, "quit")])
    assert clock_lines(outputs)[-1] == "Clock - White: 0:50 | Black: 1:00"


def test_player_loses_when_own_clock_reaches_zero():
    """AC2 (as corrected by the human): you lose only when your own clock reaches 0."""
    prompts, outputs = run_timed_game([(10, "e2 e4"), (60, "e7 e5"), (0, "g1 f3")])
    assert outputs[-2] == "Black's time is up! White wins."
    assert outputs[-1] == "Game over."
    assert prompts == ["White to move: ", "Black to move: "]


def test_move_made_after_time_ran_out_is_not_played():
    prompts, outputs = run_timed_game([(61, "e2 e4")])
    assert outputs[-2] == "White's time is up! Black wins."
    assert outputs.count(outputs[0]) == 1  # starting board never re-rendered


def test_less_time_does_not_lose_on_quit():
    """'quit' ends the game with no winner, even if one player has less time."""
    prompts, outputs = run_timed_game([(50, "e2 e4"), (0, "quit")])
    assert outputs[-1] == "Game ended."
    assert not any("wins" in line for line in outputs)


def test_checkmate_decides_game_regardless_of_time():
    """Checkmate wins even if the winner has less time left than the loser."""
    # Fool's mate: black mates white while black has used much more time.
    prompts, outputs = run_timed_game(
        [(1, "f2 f3"), (40, "e7 e5"), (1, "g2 g4"), (15, "d8 h4")]
    )
    assert "Checkmate! Black wins." in outputs
    assert outputs[-1] == "Game over."
    assert clock_lines(outputs)[-1] == "Clock - White: 0:58 | Black: 0:20"


def test_stalemate_is_still_a_draw():
    board = [[None] * 8 for _ in range(8)]
    board[0][7] = "k"  # h8
    board[2][6] = "K"  # g6
    board[3][5] = "Q"  # f5
    prompts, outputs = run_timed_game([(30, "f5 f7")], board=board)
    assert "Stalemate! The game is a draw." in outputs


def test_untimed_game_shows_no_clock():
    outputs = []
    inputs = iter(["quit"])
    play(input_func=lambda prompt: next(inputs), output=outputs.append)
    assert clock_lines(outputs) == []


def test_chess_clock_only_charges_player_to_move():
    fake = FakeClock()
    clock = ChessClock(300, fake)
    clock.start()
    fake.now += 42
    assert clock.stop("black") is False
    assert clock.remaining == {"white": 300, "black": 258}
    fake.now += 258
    assert clock.stop("black") is True


def test_python_m_chess_shows_five_minute_clocks():
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        [sys.executable, "-m", "chess"],
        cwd=root, env=env, input=b"quit\n", capture_output=True, timeout=30,
    )
    assert result.returncode == 0
    assert "Clock - White: 5:00 | Black: 5:00" in result.stdout.decode("utf-8")
