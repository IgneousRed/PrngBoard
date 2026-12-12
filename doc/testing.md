# Testing guidance

A low statistical score does not prove a PRNG is non-random: even true random
data can consist entirely of zeroes. A high score does not prove randomness
either; a generator may have been lucky, though that can be very unlikely.

Always verify that the pipe contains the intended data and output width, not
buffer addresses or another value. Sending 32-bit values as 64-bit data can
fail immediately; interpreting 64-bit data as 32-bit output can instead improve
the apparent outcome without making the mistake obvious. Take particular care
with non-power-of-two generators and non-byte output widths.

The public helper `lib.test_rng` feeds bytes to `PractRandTest stdin` with
`-tf 2 -te 1 -tlmin 10 -tlmax 99 -multithreaded` and the specified seed. Its
default output width is the generator return type's byte width; an explicit
`outBytes` selects its low bytes. Record the exact tested source, seed, output
width, settings, tool version and results together. Do not assume an older
record's embedded source is identical to today's maintained implementation.

The helper passes the seed as one hexadecimal argument. It reports a failed
pipe open or short write and returns; on return it closes the pipe and reports
a nonzero consumer status. It does not change the process's SIGPIPE policy, so
the default signal action may terminate the writer when a consumer closes early.
The output buffer is allocated once per invocation, outside the generation loop.

Use [the locked setup](practrand.md) for current tools. Setup checks and bounded
smoke tests do not establish the historical multi-terabyte claims in README.
Historical personal campaign durations are not setup prerequisites or current
runtime estimates. No performance pass/fail threshold is defined by this project.

## Bounded setup and functional checks

The default public harness checks the selectable 64-bit procedure signatures at
compile time and runs no timing/statistical invocation. The bounded smoke target
exercises all 23 maintained generator/width variants at three seeds for 1000
steps each, checking repeatability and state advancement. A sieve checks both
prime helpers through 4095. Fixed cases cover cache growth, strong pseudoprimes
and products near the 64-bit limit. The library tests also exercise balanced
prime widths and two timing batches with a counting generator.
These checks do not prove algorithm correctness, randomness, period or speed.

```sh
mkdir -p .work/build
./tool/dev odin test lib -thread-count:1 -debug \
  -vet -vet-tabs -vet-using-param -vet-nil-deref -vet-uninitialized \
  -vet-atomic-access -strict-style -warnings-as-errors -out:.work/build/test-lib
./tool/dev odin build script/test-generators -thread-count:1 -debug \
  -vet -vet-tabs -vet-using-param -vet-nil-deref -vet-uninitialized \
  -vet-atomic-access -strict-style -warnings-as-errors \
  -vet-unused-procedures -vet-packages:main -out:.work/build/test-generators
./tool/dev .work/build/test-generators
./tool/dev PractRandTest --self_test
```

The same maximal application flags apply to checking/building the public root.
The timing harness allocates the output buffer before measurement and reports
the fastest of 65,536 batches of 65,536 calls, in nanoseconds per call.
Remove generated executables and debug bundles after their last consumer.
The dedicated pipe fixture uses an inert bounded reader in place of PractRand,
checks low-byte payloads at widths 1 through 16, the default width of a 64-bit
generator and seed arguments, and exercises consumer exit and missing-command
handling. Both Odin fixtures and the Python checker require assertions enabled.
The pipe fixture ignores SIGPIPE only in its child
writer so stdio error handling can be checked. It runs no statistical campaign:

```sh
./tool/dev odin build script/test-rng-pipe -thread-count:1 -debug \
  -vet -vet-tabs -vet-using-param -vet-nil-deref -vet-uninitialized \
  -vet-atomic-access -strict-style -warnings-as-errors \
  -vet-unused-procedures -vet-packages:main -out:.work/build/test-rng-pipe
./tool/dev python3 -B script/test-rng-pipe/check.py .work/build/test-rng-pipe
```

The offline bootstrap checks cover bytes/modes against the tracked lock,
reserved private-input boundaries, new-capture retention, public instruction
staging and shell fallback. Shared launcher/maintenance tests live in the pinned
`nix-deps` owner; no owner checkout is needed for consumer setup.

```sh
./tool/dev python3 -B script/test-dev.py
./tool/dev check-publication --staged
./tool/dev check-publication --revision HEAD
./tool/dev check-deps
```
