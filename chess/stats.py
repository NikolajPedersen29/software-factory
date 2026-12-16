"""Game statistics: how many games White won, Black won, and were drawn.

The totals are stored in a small text file in one line, for example::

    White wins, 2; Black wins, 1; Draws, 3

The path of the file is always passed in, so tests can use a temporary file.
"""

from pathlib import Path

DEFAULT_STATS_PATH = "stats.txt"

WHITE_WINS = "White wins"
BLACK_WINS = "Black wins"
DRAW = "Draw"

# Result -> label used in the file.
_LABELS = {WHITE_WINS: "White wins", BLACK_WINS: "Black wins", DRAW: "Draws"}


def load_stats(path):
    """Return {'White wins': n, 'Black wins': n, 'Draws': n} from the file.

    A missing, empty or unreadable file counts as all zeros.
    """
    stats = {label: 0 for label in _LABELS.values()}
    path = Path(path)
    if not path.exists():
        return stats
    text = path.read_text(encoding="utf-8")
    for part in text.split(";"):
        label, _, count = part.partition(",")
        label = label.strip()
        if label in stats:
            try:
                stats[label] = int(count.strip())
            except ValueError:
                pass
    return stats


def save_result(result, path):
    """Add one game `result` ('White wins', 'Black wins' or 'Draw') to the file.

    The file is created if it does not exist.
    """
    if result not in _LABELS:
        raise ValueError(f"Unknown game result: {result!r}")
    stats = load_stats(path)
    stats[_LABELS[result]] += 1
    line = "; ".join(f"{label}, {count}" for label, count in stats.items())
    Path(path).write_text(line + "\n", encoding="utf-8")


def format_stats(stats):
    """Return the text shown when a new game starts."""
    return (
        f"White wins: {stats['White wins']}, "
        f"Black wins: {stats['Black wins']}, "
        f"Draws: {stats['Draws']}"
    )
