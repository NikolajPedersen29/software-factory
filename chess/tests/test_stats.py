"""Tests for issue #17: save game results and show statistics.

Every test uses a temporary stats file (pytest tmp_path); the real stats.txt
is never touched.
"""

import pytest

from chess.game import play
from chess.stats import format_stats, load_stats, save_result
from chess.tests.test_check import board_from
from chess.tests.test_clock import FakeClock


def run_game(lines, stats_path, board=None, player="white", time_limit=None, clock=None):
    """Play scripted input. Each line is text, or (seconds thinking, text) for timed games."""
    remaining = list(lines)
    outputs = []
    fake = clock or FakeClock()

    def fake_input(prompt):
        if not remaining:
            raise EOFError
        line = remaining.pop(0)
        if isinstance(line, tuple):
            seconds, line = line
            fake.now += seconds
        return line

    result = play(
        input_func=fake_input,
        output=outputs.append,
        board=board,
        player=player,
        time_limit=time_limit,
        clock=fake,
        stats_path=stats_path,
    )
    return result, outputs


FOOLS_MATE = ["f2 f3", "e7 e5", "g2 g4", "d8 h4"]


def back_rank_board():
    """White to move plays a1 a8 mate."""
    return board_from({"g1": "K", "a1": "R", "g8": "k", "f7": "p", "g7": "p", "h7": "p"})


def stalemate_board():
    """White to move plays c1 c7 and black (king a8) is stalemated."""
    return board_from({"b6": "K", "c1": "Q", "a8": "k"})


# --- AC1-AC3: the result is saved to the file -------------------------------

def test_white_wins_is_saved(tmp_path):
    """AC1: result 'White wins' -> the stats file contains 'White wins'."""
    path = tmp_path / "stats.txt"
    save_result("White wins", path)
    text = path.read_text(encoding="utf-8")
    assert "White wins" in text
    assert load_stats(path) == {"White wins": 1, "Black wins": 0, "Draws": 0}


def test_draw_is_saved(tmp_path):
    """AC2: result 'Draw' -> the stats file contains 'Draw'."""
    path = tmp_path / "stats.txt"
    save_result("Draw", path)
    assert "Draw" in path.read_text(encoding="utf-8")
    assert load_stats(path) == {"White wins": 0, "Black wins": 0, "Draws": 1}


def test_black_wins_is_saved(tmp_path):
    """AC3: result 'Black wins' -> the stats file contains 'Black wins'."""
    path = tmp_path / "stats.txt"
    save_result("Black wins", path)
    assert "Black wins" in path.read_text(encoding="utf-8")
    assert load_stats(path) == {"White wins": 0, "Black wins": 1, "Draws": 0}


def test_results_add_up(tmp_path):
    path = tmp_path / "stats.txt"
    path.write_text("White wins, 2; Black wins, 1; Draws, 3", encoding="utf-8")
    save_result("White wins", path)
    save_result("Draw", path)
    assert path.read_text(encoding="utf-8").strip() == "White wins, 3; Black wins, 1; Draws, 4"


def test_file_is_created_if_missing(tmp_path):
    path = tmp_path / "stats.txt"
    assert not path.exists()
    assert load_stats(path) == {"White wins": 0, "Black wins": 0, "Draws": 0}
    assert not path.exists()  # reading does not create the file
    save_result("Draw", path)
    assert path.exists()


def test_unknown_result_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        save_result("Somebody wins", tmp_path / "stats.txt")


# --- AC4: the totals are shown when a new game starts ----------------------

def test_format_stats():
    """AC4 (human correction): 'White wins: 2, Black wins: 1, Draws: 3'."""
    stats = {"White wins": 2, "Black wins": 1, "Draws": 3}
    assert format_stats(stats) == "White wins: 2, Black wins: 1, Draws: 3"


def test_stats_shown_when_new_game_starts(tmp_path):
    """AC4: the file's totals are printed when a new game starts, before the board."""
    path = tmp_path / "stats.txt"
    path.write_text("White wins, 2; Black wins, 1; Draws, 3", encoding="utf-8")
    _, outputs = run_game(["quit"], path)
    assert outputs[0] == "White wins: 2, Black wins: 1, Draws: 3"


def test_stats_shown_as_zero_without_file(tmp_path):
    _, outputs = run_game(["quit"], tmp_path / "stats.txt")
    assert outputs[0] == "White wins: 0, Black wins: 0, Draws: 0"


# --- How games end (human corrections) -------------------------------------

def test_checkmate_by_black_is_saved(tmp_path):
    path = tmp_path / "stats.txt"
    result, outputs = run_game(FOOLS_MATE, path)
    assert result == "Black wins"
    assert "Checkmate! Black wins." in outputs
    assert load_stats(path) == {"White wins": 0, "Black wins": 1, "Draws": 0}


def test_checkmate_by_white_is_saved(tmp_path):
    path = tmp_path / "stats.txt"
    result, _ = run_game(["a1 a8"], path, board=back_rank_board())
    assert result == "White wins"
    assert load_stats(path) == {"White wins": 1, "Black wins": 0, "Draws": 0}


def test_stalemate_is_saved_as_draw(tmp_path):
    path = tmp_path / "stats.txt"
    result, outputs = run_game(["c1 c7"], path, board=stalemate_board())
    assert result == "Draw"
    assert "Stalemate! The game is a draw." in outputs
    assert load_stats(path) == {"White wins": 0, "Black wins": 0, "Draws": 1}


def test_running_out_of_time_counts_as_win(tmp_path):
    path = tmp_path / "stats.txt"
    result, outputs = run_game([(61, "e2 e4")], path, time_limit=60)
    assert result == "Black wins"
    assert any("time is up" in line for line in outputs)
    assert load_stats(path) == {"White wins": 0, "Black wins": 1, "Draws": 0}


def test_quit_is_not_saved(tmp_path):
    path = tmp_path / "stats.txt"
    path.write_text("White wins, 2; Black wins, 1; Draws, 3", encoding="utf-8")
    result, _ = run_game(["e2 e4", "quit"], path)
    assert result is None
    assert path.read_text(encoding="utf-8") == "White wins, 2; Black wins, 1; Draws, 3"


def test_quit_does_not_create_file(tmp_path):
    path = tmp_path / "stats.txt"
    run_game(["quit"], path)
    run_game([], path)  # end of input (Ctrl-D) also counts as quitting
    assert not path.exists()


def test_no_stats_without_stats_path(tmp_path, monkeypatch):
    """Without stats_path nothing is shown or saved (existing callers unchanged)."""
    monkeypatch.chdir(tmp_path)
    result, outputs = run_game(FOOLS_MATE, None)
    assert result == "Black wins"
    assert not any(line.startswith("White wins:") for line in outputs)
    assert list(tmp_path.iterdir()) == []
