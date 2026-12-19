import sys
import unittest

from runtime import np

from afc import RATE, Control, N, Track, fine, rotate_path


class Tests(unittest.TestCase):
    def test_ramp(self):
        x = np.ones(N, np.complex64)
        y, phase = rotate_path(x, 1400.0, np.linspace(1400.25, 1401.0, 4), 0.0)
        z, _ = rotate_path(x, 1401.0, np.linspace(1400.75, 1400.0, 4), phase)
        hz = np.angle(np.conj(y[-1]) * z[0]) * RATE / (2 * np.pi)
        self.assertAlmostEqual(float(hz), -1401.0, delta=0.05)

    def test_loss(self):
        t = Track(5)
        t.speed = 2
        for _ in range(4):
            t.step(np.zeros((5, 3, 800)))
        self.assertAlmostEqual(t.last, 5.4)
        self.assertEqual(t.speed, 0)

    def test_noise(self):
        rng = np.random.default_rng(42)
        for _ in range(10):
            data = rng.normal(size=(4, 3, 800)) + 1j * rng.normal(size=(4, 3, 800))
            self.assertIsNone(fine(data, 0))

    def test_mirrored_tones(self):
        time = np.arange(4000) / 8000
        rng = np.random.default_rng(16)
        tone = lambda hz: np.exp(2j * np.pi * time * hz)
        data = np.array([tone(462), tone(12) * rng.choice([-1, 1], 4000), tone(-438)])
        data += 0.05 * (rng.normal(size=data.shape) + 1j * rng.normal(size=data.shape))
        track = Track(10)
        values = track.step(data.reshape(3, 5, 800).transpose(1, 0, 2))
        np.testing.assert_allclose(values, 12, atol=0.25)

    def test_capture(self):
        if len(sys.argv) < 2 or sys.argv[1] != "-":
            self.skipTest("optional station recording")
        x = np.frombuffer(sys.stdin.buffer.read(), np.complex64)
        ctrl = Control()
        for _ in range(3):
            for a in x.reshape(10, -1):
                ctrl.advance(a)
        self.assertEqual(ctrl.mode, "lock")
        self.assertAlmostEqual(ctrl.offset, 369, delta=6)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
