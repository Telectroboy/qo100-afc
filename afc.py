"""Station SAT • AFC FT8. The connector remains the only hardware owner."""

import json
import socket
import subprocess
import sys
import time
from collections import deque

from runtime import np

from capture import channels
from legacy import RATE, STATUS, LOW, HIGH, measure, locate, spectrum
from cold import Warmup, saved_hint
from precise import Path as Track
from tracker import fine

N = RATE // 10
STEP = 4096
T = np.arange(N, dtype=np.float64) / N


def rotate_path(x, start, knots, phase):
    # Integrate each linear 25 ms ramp without a discontinuity in phase.
    result = np.empty_like(x)
    u = T[::4]
    for part, out, end in zip(x.reshape(4, -1), result.reshape(4, -1), knots):
        cycles = phase - 0.025 * u * (start + 0.5 * (end - start) * u)
        out[:] = part * np.exp(2j * np.pi * cycles).astype(np.complex64)
        phase = (phase - 0.0125 * (start + end)) % 1
        start = end
    return result, phase


class Control:
    def __init__(self, hint=None):
        self.hint = hint
        self.thermal = Warmup()
        self.spectra = deque(maxlen=10)
        self.raw = deque(maxlen=10)
        self.narrow = deque(maxlen=5)
        self.knots = np.zeros(4)
        self.origin = 0
        self.tracker = None
        self.offset = 0.0
        self.pending = None
        self.count = 0
        self.mode = "search"
        self.residual = None
        self.outbuf = deque(maxlen=4)

    def advance(self, x):
        self.count += 1
        self.raw.append(x)
        t = self.tracker
        acquired = False
        if t is None or t.age >= 40:
            self.spectra.append(spectrum(x))
            if len(self.spectra) >= 5 and self.count % 5 == 0:
                rows = list(self.spectra)
                d = locate(rows[-5:], self.hint)
                if d is None and len(rows) == 10:
                    d = locate(rows, self.hint)
                if (
                    d is not None
                    and self.pending is not None
                    and abs(d - self.pending) <= 65
                ):
                    velocity = (d - self.pending) * 2
                    self.origin = round(d / 10) * 10
                    t = self.tracker = Track(d - self.origin - 0.05 * velocity)
                    t.speed = float(np.clip(velocity, -120, 120))
                    self.narrow.clear()
                    for old in list(self.raw)[-5:-1]:
                        self.narrow.append(channels(old, self.origin // 10))
                    self.thermal = Warmup()
                    self.outbuf.clear()
                    acquired = True
                self.pending = d
            if t is None:
                return self.offset
        else:
            self.spectra.clear()
            self.pending = None
        self.narrow.append(channels(x, self.origin // 10))
        targets = self.origin + t.step(
            np.array(self.narrow), warming=not self.thermal.stable
        )
        last = self.offset
        for i, value in enumerate(targets):
            last += np.clip(value - last, -20.0, 20.0) if not acquired else value - last
            self.knots[i] = last
        self.offset = float(last)
        self.mode = (
            ("predict" if t.age <= 8 else "hold")
            if t.age
            else ("lock" if abs(last - targets[-1]) < 0.5 else "catchup")
        )
        self.thermal.update(self.mode, self.offset)
        if self.mode == "lock" and LOW <= self.offset <= HIGH:
            self.hint = self.offset
        if abs(t.last) > 2100:
            shift = int(
                np.clip(round(t.last / 10) * 10, LOW - self.origin, HIGH - self.origin)
            )
            self.origin += shift
            t.last -= shift
            t.pending = None
            self.narrow.clear()
            for old in list(self.raw)[-5:]:
                self.narrow.append(channels(old, self.origin // 10))
        return self.offset

    def publish(self, out):
        self.outbuf.append(channels(out, 0))
        if self.count % 5:
            return
        t = self.tracker
        residual = (
            fine(np.array(self.outbuf), 0)
            if len(self.outbuf) == 4 and self.mode == "lock"
            else None
        )
        state = dict(
            time=time.time(),
            mode=self.mode,
            correction=-self.offset,
            drift=float(self.origin + t.last)
            if self.mode in ("lock", "catchup")
            else None,
            velocity=float(t.speed) if t and self.mode == "lock" else None,
            residual=residual,
            last_good=self.hint,
            thermal=self.thermal.status(self.mode),
            slope_5s=self.thermal.slope,
            stable_seconds=self.thermal.steady // 10,
        )
        tmp = STATUS.with_suffix(".tmp")
        tmp.write_text(json.dumps(state))
        tmp.chmod(0o644)
        tmp.replace(STATUS)


def relay(source, listener):
    ctrl = Control(saved_hint())
    listener.setblocking(False)
    clients = []
    pending = deque()
    stream = source.makefile("rb")
    phase = 0.0
    packet = None
    while True:
        x = np.empty(N, np.complex64)
        for pos in range(0, N, STEP):
            try:
                client, _ = listener.accept()
                client.settimeout(0.5)
                clients.append(client)
            except BlockingIOError:
                pass
            if stream.readinto(x[pos : pos + STEP]) != STEP * 8:
                return
            if packet is not None:
                for client in clients.copy():
                    try:
                        client.sendall(packet[pos : pos + STEP])
                    except OSError:
                        clients.remove(client)
                        client.close()
        pending.append(x)
        start = ctrl.offset
        ctrl.advance(x)
        if len(pending) >= 3:
            packet, phase = rotate_path(pending.popleft(), start, ctrl.knots, phase)
            try:
                ctrl.publish(packet)
            except OSError as exc:
                print("Télémétrie AFC", exc, file=sys.stderr)


def main(args):
    idx = args.index("-p") + 1
    port = int(args[idx])
    with socket.socket() as reserve:
        reserve.bind(("127.0.0.1", 0))
        args[idx] = str(reserve.getsockname()[1])
    with subprocess.Popen(args) as child:
        try:
            for _ in range(100):
                if child.poll() is not None:
                    raise RuntimeError("rtl_connector arrêté")
                try:
                    source = socket.create_connection(("127.0.0.1", int(args[idx])), 4)
                    break
                except ConnectionRefusedError:
                    time.sleep(0.05)
            else:
                raise TimeoutError("rtl_connector")
            with source, socket.socket() as listener:
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                listener.bind(("127.0.0.1", port))
                listener.listen()
                relay(source, listener)
        finally:
            child.terminate()


if __name__ == "__main__":
    main(sys.argv[1:])
