"""Acquisition and thermal stability inferred from the received beacon drift."""

import json
from collections import deque

from legacy import STATUS, LOW, HIGH


def saved_hint(path=STATUS):
    # Read the last atomic publication, even after a power loss during search.
    # This is only a search hint, never a command to the frequency shifter.
    try:
        state = json.loads(path.read_text())
        d = state.get("last_good")
        if d is None and state.get("mode") == "lock":
            d = state.get("drift")
        if type(d) in (float, int) and LOW <= d <= HIGH:
            return float(d)
    except (OSError, ValueError, AttributeError):
        pass
    return None


class Warmup:
    """One sample per 100 ms. Keep telemetry independent of browser polling."""

    def __init__(self):
        self.samples = deque(maxlen=51)
        self.slope = None
        self.steady = 0
        self.fast = 0
        self.stable = False
        self.gap = 0

    def update(self, mode, freq):
        if mode != "lock":
            self.gap += 1
            if self.gap >= 10:
                self.__init__()
                return
        else:
            self.gap = 0
        self.samples.append(freq if mode == "lock" else None)
        if len(self.samples) < 51:
            return
        a = self.samples[0]
        if a is None or mode != "lock":
            return
        self.slope = (freq - a) / 5
        if abs(self.slope) <= 5:
            self.steady = min(300, self.steady + 1)
        else:
            self.steady = 0
        self.fast = self.fast + 1 if abs(self.slope) > 8 else 0
        if self.steady >= 300:
            self.stable = True
        if self.fast >= 30:
            self.stable = False

    def status(self, mode):
        if mode == "search" or not any(v is not None for v in self.samples):
            return "search"
        return "stable" if self.stable else "warming"
