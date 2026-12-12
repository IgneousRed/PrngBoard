"""Bounded pipe/argument checks against an inert consumer, not randomness tests."""

import argparse
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import tempfile


def expected_payload(seed, width, count):
    # Grow one buffer instead of retaining every individual sample until a join.
    mask = (1 << (8 * width)) - 1
    pattern = 0xfedcba98765432100123456789abcdef & mask
    expected = bytearray()
    for n in range((count + width - 1) // width):
        expected.extend((((seed + n) & mask) ^ pattern).to_bytes(width, "little"))
    del expected[count:]
    return expected


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("binary", type=Path)
args = parser.parse_args()
if not __debug__:
    parser.error("pipe checks require assertions; remove -O and unset PYTHONOPTIMIZE")
binary = args.binary.resolve(strict=True)
settings = ["stdin", "-tf", "2", "-te", "1", "-tlmin", "10", "-tlmax", "99",
            "-multithreaded", "-seed"]

# Ignoring SIGPIPE lets the writer observe stdio failures instead of being killed
# by the default signal action. Do not change production process signal policy.
assert signal.getsignal(signal.SIGPIPE) == signal.SIG_IGN
with tempfile.TemporaryDirectory(prefix="rng-pipe-", dir=os.environ.get("TASK_SCRATCH")) as name:
    capture = Path(name)
    consumer = Path(__file__).with_name("consumer.py").resolve()
    command = capture / "PractRandTest"
    command.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) + " " +
                       shlex.quote(str(consumer)) + ' "$@"\n')
    command.chmod(0o755)
    environment = dict(os.environ, PATH=str(capture), PRNG_PIPE_FIXTURE="1",
                       PRNG_PIPE_CAPTURE=str(capture))
    cases = [(width, 128, "one", 0) for width in range(1, 17)]
    cases += [(16, bits, seed, 0) for bits in (8, 16, 32, 64, 128)
              for seed in ("zero", "max")]
    cases += [(3, 64, "one", 7), (8, 64, "one", 0), ("default", 64, "one", 0)]
    for requested, bits, seed_name, exit_code in cases:
        width = 8 if requested == "default" else requested
        seed = {"zero": 0, "one": 1, "max": (1 << bits) - 1}[seed_name]
        # Cross a production buffer boundary, then close part-way through a write.
        count = 720720 + 257
        environment.update(PRNG_PIPE_BYTES=str(count), PRNG_PIPE_EXIT=str(exit_code))
        (capture / "args.json").unlink(missing_ok=True)
        (capture / "payload.bin").unlink(missing_ok=True)
        result = subprocess.run(
            [str(binary), str(requested), str(bits), seed_name], env=environment,
            capture_output=True, text=True, timeout=5, restore_signals=False,
        )
        assert result.returncode == 0, result
        assert result.stdout.strip() == "pipe writer returned", result
        arguments = json.loads((capture / "args.json").read_text())
        assert arguments[:-1] == settings, arguments
        assert arguments[-1].startswith("0x"), arguments
        assert int(arguments[-1], 16) == seed, arguments
        expected = expected_payload(seed, width, count)
        assert (capture / "payload.bin").read_bytes() == expected, (width, bits, seed_name)
        assert "write" in result.stderr, result
        assert ("status" in result.stderr) == (exit_code != 0), result

    # An absent command is a shell child failure, not necessarily a popen failure.
    command.unlink()
    result = subprocess.run([str(binary), "8", "64", "one"], env=environment,
                            capture_output=True, text=True, timeout=5,
                            restore_signals=False)
    assert result.returncode == 0 and "status" in result.stderr, result
print(f"{len(cases)} payload/seed/exit cases and missing consumer passed")
