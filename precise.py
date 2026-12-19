from runtime import np


def estimate(frames, center):
    # estimates at t=-275,-250,-225,-200ms
    x = frames.transpose(1, 0, 2).reshape(3, -1)
    f = np.fft.fftfreq(x.shape[1], 1 / 8000) - center
    spec = np.fft.fft(x)
    mask = np.array(
        [
            (abs(f - 450) < 55) | (abs(f - 53) < 55),
            abs(f) < 630,
            (abs(f + 450) < 55) | (abs(f + 53) < 55),
        ]
    )
    p = abs(spec) ** 2
    sn = (
        (p * mask).sum(axis=1)
        / mask.sum(axis=1)
        / (np.median(p[:, (abs(f) > 900) & (abs(f) < 1600)], axis=1) / 0.693 + 1e-20)
    )
    if min(sn[0], sn[2]) < 1.23:
        return None
    a, b, c = np.fft.ifft(spec * mask)
    base = round(center * 2)
    phase = np.exp(-2j * np.pi * base * np.arange(len(a)) / 8000)
    # Low-pass by integration. Products rotate at twice the error.
    z = (np.array([a * c, b * b]) * phase).reshape(2, -1, 20).mean(axis=-1)
    idx = np.arange(len(z[0])) + 0.5
    dt = idx[None, :] - (len(idx) - np.arange(110, 79, -10))[:, None]
    window = np.exp(-0.5 * (dt / 24) ** 2)
    bins = np.arange(-160, 161)
    amp = abs(np.fft.fft(z[:, None, :] * window, 800, axis=-1)[:, :, bins])
    s = amp / (np.median(amp, axis=-1, keepdims=True) + 1e-20)
    score = s[0] + (0.55 * np.minimum(s[1], 6) if sn[1] > 1.05 else 0)
    i = score.argmax(axis=1)
    res = []
    for j, k in enumerate(i):
        if k == 0 or k == len(bins) - 1 or s[0, j, k] < 2.65 or score[j, k] < 4.1:
            res.append(np.nan)
            continue
        l, m, r = score[j, k - 1 : k + 2]
        res.append(
            (base + 0.5 * (bins[k] + 0.5 * (l - r) / min(l + r - 2 * m, -1e-9))) / 2
        )
    res = np.array(res)
    if not np.isfinite(res).any():
        return None
    # Dechirp the candidate track, estimate remaining phase slope.
    good = np.isfinite(res)
    knots = len(idx) - np.arange(110, 79, -10)
    path = np.interp(idx, knots[good], res[good])
    derot = np.exp(-2j * np.pi * np.cumsum(2 * path - base) / 400)

    def smooth(off):
        w = np.exp(-0.5 * ((dt - off) / 8) ** 2)
        return (z * derot) @ w.T

    l, r = smooth(-9), smooth(9)
    delta = np.angle(r * l.conj()) * 400 / (4 * np.pi * 18)
    power = abs(l * r) / (np.mean(abs(z) ** 2, axis=1)[:, None] + 1e-20)
    weights = power * np.array([[1], [1.2]])
    adj = np.sum(weights * delta, axis=0) / (np.sum(weights, axis=0) + 15)
    return res + adj


class Path:
    """Four frequency knots for the buffered block. Predict briefly on fades."""

    def __init__(self, initial):
        self.last = initial
        self.speed = 0.0
        self.age = 0
        self.pending = None

    def step(self, frames, warming=False):
        # Remove the estimated linear sweep during warm-up before the fine FFT.
        # The previous correction is at t=-300 ms relative to this buffer's end.
        slope = self.speed if warming and abs(self.speed) > 8 else 0
        if slope:
            t = np.arange(4000).reshape(5, 1, 800) / 8000 - 0.2
            frames = frames * np.exp(-1j * np.pi * slope * t * t)
        observed = estimate(frames, self.last)
        if observed is not None and slope:
            observed += slope * np.arange(1, 5) * 0.025
        limit = 120 if warming else 25
        result = []
        for i in range(4):
            value = observed[i] if observed is not None else np.nan
            if np.isfinite(value) and abs(value - self.last) > 4:
                # A large step requires confirmation by an adjacent knot.
                confirmed = (i < 3 and abs(observed[i + 1] - value) < 4) or (
                    self.pending is not None and abs(self.pending - value) < 4
                )
                self.pending = value
                if not confirmed:
                    value = np.nan
            else:
                self.pending = None
            if np.isfinite(value):
                self.age = 0
                self.speed = 0.7 * self.speed + 0.3 * np.clip(
                    (value - self.last) * 40, -limit, limit
                )
                self.last = value
            else:
                self.age += 1
                if self.age <= 8:
                    self.last += self.speed * 0.025
                else:
                    self.speed = 0.0
            result.append(self.last)
        return np.array(result)
