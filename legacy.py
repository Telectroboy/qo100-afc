"""Wide acquisition of the two QO-100 F1A pairs."""

from pathlib import Path
from runtime import np

RATE = 1024000
STATUS = Path("/usr/lib/python3/dist-packages/htdocs/plugins/receiver/qo100/state.json")
TONES = (-249950, -249550, 249550, 249950)
# Each extracted 8 kHz channel must fit in the sampled band.
LOW, HIGH = -308000, 208000


def spectrum(x):
    return abs(np.fft.fftshift(np.fft.fft(x))) ** 2


def locate(rows, hint=None, center=10489700000):
    """Match the four lines across the full usable band, without FFT wraparound."""
    p = np.mean(rows, axis=0)
    origin = 10489750000 - center
    low, high = LOW + 50000 - origin, HIGH + 50000 - origin
    grid = np.arange(low // 10, high // 10 + 1)
    bases = len(p) // 2 + np.rint((np.array(TONES) + origin) / 10).astype(int)
    # Estimate the floor locally to avoid treating a band edge as a beacon.
    floors = np.median(p.reshape(-1, 512), axis=1)
    power = p / (np.repeat(floors, 512) + 1e-20)
    smoothed = (power[:-2] + power[1:-1] + power[2:]) / 3
    scores = smoothed[bases[:, None] + grid - 1]
    values = np.sort(scores, axis=0)
    score = np.minimum(values, 6).sum(axis=0)
    ok = (values[1] >= 2.0) & (score >= 11)
    # Break saturation ties using the three weakest lines, ignoring a lone spur.
    score += np.log1p(values[:3]).sum(axis=0)
    if not ok.any():
        return None
    if hint is not None:
        score = score + np.where(abs(grid * 10 - hint) < 1500, 1.0, 0.0)
    k = int(np.where(ok, score, 0).argmax())
    peaks = []
    for base, tone, s in zip(bases, TONES, scores):
        if s[k] < 2:
            continue
        bins = base + grid[k] + np.arange(-2, 3)
        floor = floors[(base + grid[k]) // 512]
        weights = np.maximum(0, p[bins] - floor)
        if weights.sum() > 4 * floor:
            peaks.append(
                float(
                    np.average((bins - len(p) // 2) * 10, weights=weights)
                    - origin
                    - tone
                )
            )
    if len(peaks) < 3 or max(peaks) - min(peaks) > 24:
        return None
    d = float(np.mean(peaks))
    return float(np.clip(d, low, high)) if low - 5 <= d <= high + 5 else None


def measure(x, center=10489700000):
    return locate([spectrum(a) for a in x.reshape(10, -1)], center=center)
