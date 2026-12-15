import os
import subprocess
import sys
from pathlib import Path

from chess.tests.test_board import EXPECTED_START

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_python_m_chess_prints_starting_board():
    """`python -m chess` runs and prints the starting board with Unicode pieces."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        [sys.executable, "-m", "chess"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    out = result.stdout.decode("utf-8").replace("\r\n", "\n")
    assert EXPECTED_START in out
    assert "♔" in out and "♚" in out
