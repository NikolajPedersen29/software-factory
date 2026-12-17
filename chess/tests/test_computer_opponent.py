from chess.__main__ import ask_play_computer
from chess.board import starting_board
from chess.check import all_legal_moves, leaves_king_in_check
from chess.computer_opponent import ComputerOpponent
from chess.game import play
from chess.moves import make_move


def empty_board():
    return [[None] * 8 for _ in range(8)]


def test_ac1_computer_move_is_legal_and_safe():
    board = make_move(starting_board(), "e2", "e4")
    move = ComputerOpponent(seed=1).choose_move(board)
    assert move in all_legal_moves(board, "black")
    assert not leaves_king_in_check(board, *move)


def test_ac2_100_random_moves_are_legal():
    board = starting_board()
    sides = [ComputerOpponent("white", seed=7), ComputerOpponent("black", seed=42)]
    count = 0
    for i in range(100):
        side = sides[i % 2]
        move = side.choose_move(board)
        if move is None:
            break
        assert move in all_legal_moves(board, side.color)
        board = make_move(board, *move)
        count += 1
    assert count >= 4


def test_seed_is_repeatable():
    b = starting_board()
    assert ComputerOpponent(seed=3).choose_move(b) == ComputerOpponent(seed=3).choose_move(b)


def test_ac3_checkmate_of_computer_ends_game():
    board = empty_board()
    board[0][7] = "k"  # h8
    board[1][6] = "Q"  # g7
    board[2][6] = "K"  # g6
    out = []
    result = play(input_func=lambda p: "quit", output=out.append, board=board,
                  player="black", computer=ComputerOpponent(seed=0))
    assert result == "White wins"
    assert any("Checkmate" in line for line in out)


def test_ac3_stalemate_of_computer_ends_game():
    board = empty_board()
    board[0][7] = "k"  # h8
    board[1][5] = "Q"  # f7
    board[2][5] = "K"  # f6
    out = []
    result = play(input_func=lambda p: "quit", output=out.append, board=board,
                  player="black", computer=ComputerOpponent(seed=0))
    assert result == "Draw"


def test_ac4_move_is_announced_as_black_plays():
    lines = iter(["e2 e4", "quit"])
    out = []
    play(input_func=lambda p: next(lines), output=out.append,
         computer=ComputerOpponent(seed=5))
    plays = [line for line in out if line.startswith("Black plays ")]
    assert len(plays) == 1
    parts = plays[0].split()
    assert len(parts) == 4 and all(len(p) == 2 for p in parts[2:])


def test_choice_prompt():
    assert ask_play_computer(lambda p: "y") is True
    assert ask_play_computer(lambda p: "n") is False

    def eof(p):
        raise EOFError

    assert ask_play_computer(eof) is False
