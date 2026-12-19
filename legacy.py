"""Correcteur de réception QO-100, flux complexe float32, 1 024 000 éch/s."""

from pathlib import Path

from runtime import np

RATE = 1024000
STATUS = Path("/usr/lib/python3/dist-packages/htdocs/plugins/receiver/qo100/state.json")
# Écarts observés autour du milieu des quatre raies F1A, en Hz.
TONES = (-249950, -249550, 249550, 249950)


def measure(x, center=10489700000):
    # Dix spectres de 100 ms. La recherche est commune aux deux balises.
    spec = np.fft.fft(x.reshape(10, -1), axis=1)
    p = np.mean(abs(spec) ** 2, axis=0)
    origin = 10489750000 - center
    grid = np.arange(-12000, 12001)
    bases = np.rint((np.array(TONES) + origin) / 10).astype(int)
    scores = []
    for base in bases:
        a = p[base + grid]
        scores.append((a + np.roll(a, 1) + np.roll(a, -1)) / (3 * np.median(a) + 1e-20))
    # Trois raies au minimum, dont une sur chaque balise.
    values = np.sort(scores, axis=0)
    score = np.minimum(values, 6).sum(axis=0)
    k = int(score.argmax())
    if values[1, k] < 2.0 or score[k] < 11:
        return None
    peaks = []
    for base, tone, s in zip(bases, TONES, scores):
        if s[k] < 2:
            continue
        bins = base + grid[k] + np.arange(-2, 3)
        floor = np.median(p[base + grid[k] + np.arange(-150, 151)])
        weights = np.maximum(0, p[bins] - floor)
        if weights.sum() > 4 * floor:
            peaks.append(float(np.average(bins * 10, weights=weights) - origin - tone))
    if len(peaks) < 3 or max(peaks) - min(peaks) > 24:
        return None
    return float(np.mean(peaks))
