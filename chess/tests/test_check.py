from chess.board import board_to_text
from chess.check import (
    BLACK,
    WHITE,
    all_legal_moves,
    game_status,
    is_checkmate,
    is_fully_legal_move,
    is_in_check,
    is_square_attacked,
    is_stalemate,
)
from chess.game import check_move, play
from chess.moves import parse_square


def board_from(pieces):
    """Build a board from a dict like {'e1': 'K', 'a8': 'k'}."""
    board = [[None] * 8 for _ in range(8)]
    for square, piece in pieces.items():
        row, col = parse_square(square)
        board[row][col] = piece
    return board


def run_game(lines, board=None, player=WHITE):
    remaining = list(lines)
    prompts = []
    outputs = []

    def fake_input(prompt):
        prompts.append(prompt)
        if not remaining:
            raise EOFError
        return remaining.pop(0)

    play(input_func=fake_input, output=outputs.append, board=board, player=player)
    return prompts, outputs


# --- AC1: a move that leaves the own king in check is invalid -------------

def test_move_leaving_king_in_check_is_rejected_in_game():
    """AC1: the game does not allow a move that leaves the own king in check."""
    # White king e1 is in check from the rook on e8; a2-a3 does not help.
    board = board_from({"e1": "K", "a2": "P", "e8": "r", "h8": "k"})
    assert check_move(board, WHITE, "a2", "a3") is not None
    prompts, outputs = run_game(["a2 a3", "quit"], board=board)
    assert any(line.startswith("Error:") and "check" in line for line in outputs)
    # The turn did not pass to black.
    assert prompts == ["White to move: ", "White to move: "]


def test_move_that_resolves_check_is_allowed():
    """AC1: a move that gets the king out of check is allowed."""
    board = board_from({"e1": "K", "e8": "r", "h8": "k"})
    assert check_move(board, WHITE, "e1", "d1") is None
    assert not is_fully_legal_move(board, "e1", "e2")


# --- AC2: "Check!" is shown ------------------------------------------------

def test_check_is_announced():
    """AC2: after a move that gives check, the game shows 'Check!'."""
    board = board_from({"e1": "K", "a1": "R", "e8": "k", "h7": "p"})
    prompts, outputs = run_game(["a1 a8", "quit"], board=board)
    assert "Check!" in outputs
    assert prompts[-1] == "Black to move: "


def test_no_check_message_without_check():
    """AC2: 'Check!' only appears when the king is in check."""
    _, outputs = run_game(["e2 e4", "quit"])
    assert "Check!" not in outputs


def test_is_in_check():
    board = board_from({"e1": "K", "e8": "r", "a8": "k"})
    assert is_in_check(board, WHITE)
    assert not is_in_check(board, BLACK)


def test_pawn_gives_check_diagonally_only():
    board = board_from({"e1": "K", "d2": "p", "a8": "k"})
    assert is_in_check(board, WHITE)
    board = board_from({"e1": "K", "e2": "p", "a8": "k"})
    assert not is_in_check(board, WHITE)


# --- AC3: checkmate ends the game and shows the winner ---------------------

def test_checkmate_detected():
    """AC3: in check with no legal moves is checkmate."""
    # Back-rank mate: black king h8, pawns g7 h7, white rook on a8.
    board = board_from({"h8": "k", "g7": "p", "h7": "p", "a8": "R", "e1": "K"})
    assert is_checkmate(board, BLACK)
    assert game_status(board, BLACK) == "checkmate"
    assert all_legal_moves(board, BLACK) == []


def test_checkmate_ends_game_with_winner():
    """AC3: the game declares checkmate, shows the winner and ends."""
    board = board_from({"h8": "k", "g7": "p", "h7": "p", "a1": "R", "e1": "K"})
    prompts, outputs = run_game(["a1 a8", "e2 e4"], board=board)
    assert "Checkmate! White wins." in outputs
    assert outputs[-1] == "Game over."
    # No more input was asked for after the mating move.
    assert prompts == ["White to move: "]


def test_check_with_escape_is_not_checkmate():
    board = board_from({"h8": "k", "g7": "p", "a8": "R", "e1": "K"})
    assert is_in_check(board, BLACK)
    assert not is_checkmate(board, BLACK)
    assert game_status(board, BLACK) == "check"


# --- AC4: stalemate ends the game as a draw ---------------------------------

def test_stalemate_detected():
    """AC4: not in check and no legal moves is stalemate."""
    board = board_from({"e1": "K", "b6": "Q", "a8": "k"})
    assert not is_in_check(board, BLACK)
    assert is_stalemate(board, BLACK)
    assert not is_checkmate(board, BLACK)
    assert game_status(board, BLACK) == "stalemate"


def test_starting_position_is_neither_mate_nor_stalemate():
    from chess.board import starting_board

    board = starting_board()
    assert game_status(board, WHITE) is None
    assert len(all_legal_moves(board, WHITE)) == 20


# --- AC5: Fool's mate ---------------------------------------------------------

def test_fools_mate():
    """AC5: f2 f3, e7 e5, g2 g4, d8 h4 is checkmate, Black wins, game ends."""
    prompts, outputs = run_game(["f2 f3", "e7 e5", "g2 g4", "d8 h4", "a2 a3"])
    assert "Checkmate! Black wins." in outputs
    assert outputs[-1] == "Game over."
    assert len(prompts) == 4
    assert not any(line.startswith("Error:") for line in outputs)


# --- AC6: stalemate position ------------------------------------------------

def test_stalemate_position_from_spec():
    """AC6: White Ke1 Qb6, Black Ka8, Black to move -> stalemate, draw, game ends."""
    board = board_from({"e1": "K", "b6": "Q", "a8": "k"})
    prompts, outputs = run_game(["a8 a7"], board=board, player=BLACK)
    assert outputs[0] == board_to_text(board)
    assert "Stalemate! The game is a draw." in outputs
    assert outputs[-1] == "Game over."
    assert prompts == []


def test_move_into_stalemate_ends_game():
    """AC6: White plays Qb1-b6, which stalemates Black; the game ends in a draw."""
    board = board_from({"e1": "K", "b1": "Q", "a8": "k"})
    prompts, outputs = run_game(["b1 b6", "a8 a7"], board=board)
    assert "Stalemate! The game is a draw." in outputs
    assert outputs[-1] == "Game over."
    assert prompts == ["White to move: "]


# --- AC7: pinned pieces --------------------------------------------------------

def test_pinned_piece_cannot_expose_king():
    """AC7: a pinned piece cannot move off the pin line."""
    # White bishop e2 is pinned by the black rook on e8 against the king on e1.
    board = board_from({"e1": "K", "e2": "B", "e8": "r", "a8": "k"})
    assert not is_fully_legal_move(board, "e2", "d3")
    assert check_move(board, WHITE, "e2", "d3") is not None
    _, outputs = run_game(["e2 d3", "quit"], board=board)
    assert any(line.startswith("Error:") for line in outputs)


def test_pinned_piece_may_move_along_pin_line():
    """AC7: a pinned rook may still move along the pin line or capture the pinner."""
    board = board_from({"e1": "K", "e2": "R", "e8": "r", "a8": "k"})
    assert is_fully_legal_move(board, "e2", "e5")
    assert is_fully_legal_move(board, "e2", "e8")
    assert not is_fully_legal_move(board, "e2", "d2")


# --- AC8: king may not move onto an attacked square --------------------------

def test_king_cannot_move_into_attack():
    """AC8: the king cannot move to a square attacked by the opponent."""
    board = board_from({"e1": "K", "d8": "r", "a8": "k"})
    assert is_square_attacked(board, "d1", BLACK)
    assert not is_fully_legal_move(board, "e1", "d1")
    assert not is_fully_legal_move(board, "e1", "d2")
    assert is_fully_legal_move(board, "e1", "f1")
    assert check_move(board, WHITE, "e1", "d1") is not None


def test_king_cannot_move_next_to_enemy_king():
    """AC8: squares attacked by the enemy king are forbidden too."""
    board = board_from({"e1": "K", "e3": "k"})
    assert not is_fully_legal_move(board, "e1", "e2")
    assert not is_fully_legal_move(board, "e1", "d2")
    assert is_fully_legal_move(board, "e1", "d1")


def test_king_cannot_move_onto_square_attacked_by_pawn():
    """AC8: pawn attacks count, even onto empty squares."""
    board = board_from({"e1": "K", "e3": "p", "a8": "k"})
    assert not is_fully_legal_move(board, "e1", "d2")
    assert not is_fully_legal_move(board, "e1", "f2")
    assert is_fully_legal_move(board, "e1", "e2")
