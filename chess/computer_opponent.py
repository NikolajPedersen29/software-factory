"""Easy computer opponent: plays a random fully legal move."""

import random

from chess.check import all_legal_moves

BLACK = "black"


class ComputerOpponent:
    """Picks a random legal move. Pass `seed` for repeatable games."""

    def __init__(self, color=BLACK, seed=None):
        self.color = color
        self.rng = random.Random(seed)

    def choose_move(self, board):
        """Return a (from_square, to_square) move, or None if there is none."""
        moves = all_legal_moves(board, self.color)
        if not moves:
            return None
        return self.rng.choice(moves)
