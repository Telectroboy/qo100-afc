"""Measure corrected F1A peak positions independently of the tracking loop."""

import sys

import numpy as np

from precise import Path


def residual(x):
    a, b, c = x.transpose(1, 0, 2).reshape(3, -1)

    def peak(z, sign):
        p = abs(np.fft.fft(z, 16000)) ** 2
        k = np.arange(-280, 281) + 900 * sign
        j = np.arange(-280, 281) + 106 * sign
        bins = np.r_[k, j]
        m = bins[p[bins].argmax()]
        if p[m] < 14 * np.median(p[bins]):
            return None
        l, r = p[m - 1], p[m + 1]
        return 0.5 * (m + 0.5 * (l - r) / (l + r - 2 * p[m]))

    lo = peak(a, 1)
    hi = peak(c, -1)
    if lo is None or hi is None or min(abs(lo - hi - 900), abs(lo - hi - 106)) > 9:
        return np.nan
    return (lo + hi) / 2


def assess(y):
    z = np.array([residual(y[i : i + 6]) for i in range(0, len(y) - 5, 6)])
    print(
        "600 ms",
        len(z),
        "valid",
        int(np.isfinite(z).sum()),
        "abs med/90/max",
        np.round(np.nanpercentile(abs(z), [50, 90, 100]), 3),
    )
    for j in range(0, len(z) - 20, 21):
        a = z[j : j + 21]
        print(
            "12.6s",
            j // 21 + 1,
            np.isfinite(a).sum(),
            "median,max,span",
            np.round(
                [np.nanmedian(abs(a)), np.nanmax(abs(a)), np.nanmax(a) - np.nanmin(a)],
                2,
            ),
        )


def replay(x, start):
    tr = Path(start)
    out = []
    phase = 0
    u = np.arange(200) / 200
    for i in range(5, len(x) + 1):
        a = tr.last
        pieces = []
        for b in tr.step(x[i - 5 : i]):
            pieces.append(
                np.exp(2j * np.pi * (phase - 0.025 * u * (a + 0.5 * (b - a) * u)))
            )
            phase = (phase - 0.0125 * (a + b)) % 1
            a = b
        out.append(x[i - 3] * np.concatenate(pieces))
    return np.array(out)


if __name__ == "__main__":
    data = np.fromfile(sys.argv[1], "complex64").reshape(-1, 2, 3, 800)
    assess(data[:, 1])
    if len(sys.argv) > 2:
        assess(replay(data[:, 0], float(sys.argv[2])))
