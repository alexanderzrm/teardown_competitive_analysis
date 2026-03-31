"""Simple assertion checks for TCI metric invariants."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.metrics.complexity import run_tci_invariant_checks


if __name__ == "__main__":
    run_tci_invariant_checks()
    print("TCI invariant checks passed")
