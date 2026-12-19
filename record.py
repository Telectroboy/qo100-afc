"""Write pairs of 100 ms beacon triplets to stdout inside the receiver container."""

import argparse
import json
import socket
import sys
from contextlib import ExitStack
from capture import channels
from legacy import STATUS
from runtime import np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_port", type=int)
    parser.add_argument("corrected_port", type=int)
    parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()
    state = json.loads(STATUS.read_text())
    if state["mode"] != "lock":
        parser.error("Wait for beacon lock")
    offset = round(-state["correction"] / 10)
    print("Raw reference shift (Hz)", offset * 10, file=sys.stderr)
    with ExitStack() as stack:
        streams = []
        for port in (args.raw_port, args.corrected_port):
            sock = stack.enter_context(socket.create_connection(("127.0.0.1", port), 5))
            streams.append(stack.enter_context(sock.makefile("rb")))
        for _ in range(10 * args.seconds):
            for j, stream in enumerate(streams):
                block = stream.read(819200)
                if len(block) != 819200:
                    raise EOFError("IQ stream interrupted")
                x = np.frombuffer(block, np.complex64)
                sys.stdout.buffer.write(channels(x, offset if j == 0 else 0).tobytes())


if __name__ == "__main__":
    main()
