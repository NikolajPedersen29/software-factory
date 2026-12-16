"""Chess clock: a total time budget per player for the whole game.

No increment and no per-move limit. A player loses only when their own
clock reaches 0. Time is measured with a `clock` callable that returns
seconds (default: ``time.monotonic``), so tests can pass a fake clock.
"""

import time

DEFAULT_TIME_LIMIT = 5 * 60  # seconds per player

WHITE = "white"
BLACK = "black"


def format_time(seconds):
    """Return seconds as 'm:ss' (never negative, partial seconds dropped)."""
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


class ChessClock:
    """Two clocks; only the clock of the player to move runs."""

    def __init__(self, time_limit=DEFAULT_TIME_LIMIT, clock=time.monotonic):
        self.remaining = {WHITE: float(time_limit), BLACK: float(time_limit)}
        self._clock = clock
        self._started_at = None

    def start(self):
        """Start (or restart) timing from now for the player to move."""
        self._started_at = self._clock()

    def stop(self, player):
        """Charge the time since `start` to `player`. Returns True if their time ran out."""
        now = self._clock()
        self.remaining[player] -= now - self._started_at
        self._started_at = now
        return self.is_out_of_time(player)

    def is_out_of_time(self, player):
        return self.remaining[player] <= 0

    def display(self):
        return (
            f"Clock - White: {format_time(self.remaining[WHITE])}"
            f" | Black: {format_time(self.remaining[BLACK])}"
        )
