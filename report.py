"""Audit non-overlapping 600 ms windows and all six 100 ms alignments."""

import sys
import numpy as np
from accuracy import residual


def report(y):
    z = np.array([residual(y[i : i + 6]) for i in range(len(y) - 5)])
    for name, r in [("600 ms", z[::6]), ("sliding", z)]:
        valid = np.abs(r[np.isfinite(r)])
        print(name, len(valid), "valid /", len(r))
        if valid.size:
            print(
                "below 1 Hz",
                sum(valid < 1),
                "median/p90/max",
                np.percentile(valid, [50, 90, 100]),
            )
            print(
                "peak time", np.nanargmax(abs(r)) * (0.6 if name == "600 ms" else 0.1)
            )


if __name__ == "__main__":
    data = np.fromfile(sys.argv[1], "complex64").reshape(-1, 2, 3, 800)
    report(data[:, 1])
