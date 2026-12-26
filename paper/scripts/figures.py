"""Recalculate plotted values and drive the benchmark figure renderer."""

import sys

from evidence import PAPER, Evidence

sys.path.insert(0, str(PAPER.parent / "benchmarks"))
from publication_figures import draw  # noqa: E402

if __name__ == "__main__":
    draw(Evidence().build())
