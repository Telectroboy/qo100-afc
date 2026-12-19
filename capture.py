"""Extract only three narrow beacon channels for replay."""

from runtime import np


def channels(x, offset):
    sp = np.fft.fft(x)
    return (
        np.fft.ifft(
            np.array(
                [
                    np.roll(sp[k + offset + np.arange(-400, 400)], 400)
                    for k in (-20000, 5000, 30000)
                ]
            ),
            axis=1,
        ).astype("complex64")
        / 128
    )
