"""Secondary validation using only the squared central beacon, 1 second."""

import sys

import numpy as np


def check(x):
    center = x[:, 1, 1].reshape(-1, 8000)
    spec = np.fft.fft(center)
    spec[:, 650:-650] = 0.0
    p = abs(np.fft.fft(np.fft.ifft(spec) ** 2, 32000)) ** 2
    bins = np.arange(-800, 801)
    k = bins[np.argmax(p[:, bins], axis=1)]
    ok = p[np.arange(len(k)), k] > 20 * np.median(p[:, bins], axis=1)
    d = k[ok] / 8
    if not len(d):
        print("No reliable BPSK measurement")
        return
    print(
        len(d),
        "/",
        len(k),
        "abs med/90/max",
        np.percentile(abs(d), [50, 90, 100]),
        "within 1 Hz",
        sum(abs(d) <= 1),
    )
    print(
        "outliers",
        [(int(i), float(k[i] / 8)) for i in np.where(ok & (abs(k) > 8))[0]][:20],
    )


if __name__ == "__main__":
    check(np.fromfile(sys.argv[1], "complex64").reshape(-1, 2, 3, 800))
