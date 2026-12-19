"""Generate profile-specific files locally, without committing station settings."""

import argparse
from pathlib import Path
from uuid import UUID

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdr", type=UUID)
    parser.add_argument("profile", type=UUID)
    args = parser.parse_args()
    root = Path(__file__).parent
    dst = root / "build"
    dst.mkdir(exist_ok=True)
    for name in ("96-qo100.in", "qo100.js"):
        output = dst / name.removesuffix(".in")
        source = (root / name).read_text()
        output.write_text(
            source.replace("@SDR@", str(args.sdr)).replace(
                "@PROFILE@", str(args.profile)
            )
        )
        if name.endswith(".in"):
            compile(output.read_text(), str(output), "exec")
            output.chmod(0o755)
