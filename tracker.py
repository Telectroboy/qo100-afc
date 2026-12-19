"""Fine tracking of mirrored QO-100 F1A signals, with Manchester BPSK cross-check."""

from runtime import np

FREQ = np.fft.fftfreq(3200, 1 / 8000)


def fine(v, center):
    # Four neighbouring 100 ms frames. Opposite shifts cancel in the
    # complex product, leaving twice the common carrier error.
    a, b, c = v.transpose(1, 0, 2).reshape(3, -1)
    f = FREQ - center

    def band(z, mask):
        sp = np.fft.fft(z)
        power = abs(sp) ** 2
        noise = np.median(power[(abs(f) > 900) & (abs(f) < 1600)]) / 0.693
        return np.fft.ifft(sp * mask), power[mask].mean() / max(noise, 1e-20)

    lo, sl = band(a, (abs(f - 450) < 36) | (abs(f - 53) < 36))
    hi, sh = band(c, (abs(f + 450) < 36) | (abs(f + 53) < 36))
    mid, sm = band(b, abs(f) < 650)
    k = round(center * 4) + np.arange(-92, 93)

    def spectrum(z):
        p = abs(np.fft.fft(z, 16000)[k])
        return p / max(np.median(p), 1e-12)

    cw = spectrum(lo * hi)
    ps = spectrum(mid * mid)
    # A spurious peak in the squared BPSK alone cannot move the loop.
    if min(sl, sh) < 1.32:
        return None
    joint = cw + (0.55 * np.minimum(ps, 6) if sm > 1.08 else 0)
    i = int(np.argmax(joint))
    if (
        i in (0, len(k) - 1)
        or cw[i] < 2.6
        or (cw[i] < 3.65 and (ps[i] < 2.25 or sm <= 1.08))
    ):
        return None
    l, m, r = joint[i - 1 : i + 2]
    return float((k[i] + 0.5 * (l - r) / min(l + r - 2 * m, -1e-8)) / 4)
