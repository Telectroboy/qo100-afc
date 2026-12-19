"""Cold starts with synthetic beacons and optional shifted station capture."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from runtime import np
from afc import Control, N, RATE, measure
from cold import Warmup, saved_hint


def feed(ctrl, base, offset, rate=0, blocks=15):
    for j in range(blocks):
        t = (np.arange(N) + N * j) / RATE
        a = base.reshape(10, N)[j % 10]
        x = a * np.exp(2j * np.pi * (offset * t + rate * t * t / 2))
        ctrl.advance(x.astype(np.complex64))


def pair():
    # Simultaneous, opposite frequency shifts, 50 ms per symbol.
    t = np.arange(RATE) / RATE
    dev = np.where(np.arange(RATE) % (N) < N // 2, 450, 53)
    a = np.exp(2j * np.pi * np.cumsum(dev + 249500) / RATE)
    rng = np.random.default_rng(42)
    noise = rng.normal(size=RATE) + 1j * rng.normal(size=RATE)
    return ((a + a.conj()) * np.exp(2j * np.pi * t * 50000) + noise * 0.5).astype(
        np.complex64
    )


class Cold(unittest.TestCase):
    def test_bounds_and_dc(self):
        x = pair()
        for d in (-307900, -300000, -50000, 200000, 207900):
            ctrl = Control(2000)
            feed(ctrl, x, d)
            self.assertEqual(ctrl.mode, "lock", d)
            self.assertAlmostEqual(ctrl.offset, d, delta=2)
        for d in (-320000, 220000):
            self.assertIsNone(
                measure(x * np.exp(2j * np.pi * d * np.arange(RATE) / RATE))
            )

    def test_thermal(self):
        w = Warmup()
        for j in range(400):
            w.update("lock", j * 2)
        self.assertFalse(w.stable)
        for j in range(360):
            w.update("lock", 800 + j * 0.1)
        self.assertTrue(w.stable)
        for j in range(100):
            w.update("lock", 836 + j * 2)
        self.assertFalse(w.stable)
        for j in range(10):
            w.update("hold", 0)
        self.assertEqual(w.status("hold"), "search")

    def test_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "state.json"
            for data in ["{", "null", '{"last_good":999999}', '{"last_good":false}']:
                p.write_text(data)
                self.assertIsNone(saved_hint(p))
            p.write_text(json.dumps(dict(mode="hold", last_good=1234)))
            c = Control(saved_hint(p))
            self.assertEqual(c.hint, 1234)
            self.assertEqual(c.offset, 0)
            for _ in range(15):
                c.advance(np.zeros(N, np.complex64))
            self.assertEqual(c.mode, "search")

    def test_loss_and_restart(self):
        x = pair()
        ctrl = Control()
        feed(ctrl, x, 180000, 70, 20)
        self.assertAlmostEqual(ctrl.offset, 180126, delta=3)
        for _ in range(30):
            ctrl.advance(np.zeros(N, np.complex64))
        self.assertEqual(ctrl.mode, "hold")
        feed(ctrl, x, -303000)
        self.assertEqual(ctrl.mode, "lock")
        self.assertAlmostEqual(ctrl.offset, -303000, delta=2)

    def test_real_shift(self):
        if len(sys.argv) < 2 or sys.argv[1] != "-":
            self.skipTest("optional recording")
        x = np.frombuffer(sys.stdin.buffer.read(), np.complex64)
        ctrl = Control()
        feed(ctrl, x, 180000 - 369, 70, 40)
        self.assertEqual(ctrl.mode, "lock")
        self.assertAlmostEqual(ctrl.offset, 180266, delta=3)
        for _ in range(30):
            ctrl.advance(np.zeros(N, np.complex64))
        self.assertEqual(ctrl.mode, "hold")
        feed(ctrl, x, -303000 - 369, 0, 10)
        self.assertEqual(ctrl.mode, "lock")
        self.assertAlmostEqual(ctrl.offset, -303000, delta=3)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
