"""Cross-check the output with the receiver's joint 400 ms detector."""

import sys
import numpy as np
from tracker import fine


def check(x):
    values = [fine(x[i : i + 4], 0) for i in range(len(x) - 3)]
    d = np.array([v for v in values if v is not None])
    print("Joint CW/BPSK", len(d), "/", len(values))
    if d.size:
        print(
            "Below 1 Hz",
            sum(abs(d) < 1),
            "abs median/p90/max",
            np.percentile(abs(d), [50, 90, 100]),
        )
        print(
            "Outliers",
            [
                (i / 10, round(v, 3))
                for i, v in enumerate(values)
                if v is not None and abs(v) >= 1
            ][:20],
        )


if __name__ == "__main__":
    check(np.fromfile(sys.argv[1], "complex64").reshape(-1, 2, 3, 800)[:, 1])
