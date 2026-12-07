"""Inert reader used instead of PractRand; never performs statistical tests."""

import json
import os
from pathlib import Path
import sys

destination = Path(os.environ["PRNG_PIPE_CAPTURE"])
(destination / "args.json").write_text(json.dumps(sys.argv[1:]))
remaining = int(os.environ["PRNG_PIPE_BYTES"])
with (destination / "payload.bin").open("wb") as output:
    while remaining:
        block = sys.stdin.buffer.read(min(remaining, 65536))
        if not block:
            sys.exit("writer closed before requested payload arrived")
        output.write(block)
        remaining -= len(block)
sys.exit(int(os.environ["PRNG_PIPE_EXIT"]))
