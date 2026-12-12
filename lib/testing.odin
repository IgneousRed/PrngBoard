package lib

import "core:c"
import "core:c/libc"
import "core:fmt"
import "base:intrinsics"
import "core:testing"
import "core:time"

foreign import libc_ "system:c"

@(default_calling_convention = "c")
foreign libc_ {
	popen :: proc(command, type: cstring) -> ^libc.FILE ---
	pclose :: proc(f: ^libc.FILE) -> c.int ---
}

// -------------------------------- Public --------------------------------

// Runs an RNG for 1<<16 rounds of 1<<16 runs, reports the results of the fastest.
// Make sure your PC has minimal CPU usage for a minute before you run.
test_time :: proc(init: proc(_: $S) -> $R, next: proc(_: ^R) -> $O) {
	rng := init(0)
	best := fastest_batch(&rng, next, 1 << 16)
	fmt.printf("%f ns/op\n", f64(best) / TIMING_BATCH_SIZE)
}

@(private)
TIMING_BATCH_SIZE :: 1 << 16

@(private)
fastest_batch :: proc(rng: ^$R, next: proc(_: ^R) -> $O, rounds: int) -> time.Duration {
	// Allocate the 512 KiB buffer once, outside all timed intervals.
	buffer := new([TIMING_BATCH_SIZE]u64)
	defer free(buffer)
	bestTime, dummy := time.Duration(1) << 62, u64(0)
	for _ in 0 ..< rounds {
		start := time.now()
		for &b in buffer^ {b = next(rng)}
		bestTime = min(time.diff(start, time.now()), bestTime)
		for b in buffer^ {dummy += b}
	}
	intrinsics.volatile_store(&dummy, dummy)
	return bestTime
}

@(test)
timing_batch_test :: proc(t: ^testing.T) {
	next :: proc(counter: ^u64) -> u64 {
		counter^ += 1
		return counter^
	}
	counter: u64
	fastest_batch(&counter, next, 2)
	testing.expect_value(t, counter, u64(2 * 65_536))
}

@(private)
open_practrand :: proc(seed: u128) -> ^libc.FILE {
	args := fmt.caprintf(
		"PractRandTest stdin -tf 2 -te 1 -tlmin 10 -tlmax 99 -multithreaded -seed 0x%x",
		seed,
	)
	defer delete(args)
	return popen(args, "w")
}

// Test an RNG with PractRand `-tf 2 -te 1 -multithreaded`.
// This proc should not have performance overhead.
test_rng :: proc(
	init: proc(_: $S) -> $R,
	next: proc(_: ^R) -> $O,
	seed: S,
	outBytes := size_of(O),
) {
	ensure(S == u8 || S == u16 || S == u32 || S == u64 || S == u128)
	ensure(O == u8 || O == u16 || O == u32 || O == u64 || O == u128)
	ensure(outBytes > 0 && outBytes <= size_of(O))
	when ODIN_ENDIAN != .Little {
		fmt.println("WARNING: Your CPU may not be Little-Endian")
		fmt.println("Your test results may not be the same, open a PR and tell me!")
	}

	f := open_practrand(u128(seed))
	if f == nil {
		libc.perror("PractRandTest pipe open")
		return
	}
	defer {
		status := pclose(f)
		if status != 0 {
			fmt.eprintf("PractRandTest pipe close returned status %d\n", status)
		}
	}

	// Divisible by 1..=16, and less than 1 << 20
	buf := make([]u8, 720_720)
	defer delete(buf)
	rng := init(seed)
	for {
		for out := 0; out < len(buf); out += outBytes {
			val := next(&rng)
			for b := 0; b < outBytes; b += 1 {
				buf[out + b], val = u8(val), val >> 8
			}
		}
		if libc.fwrite(raw_data(buf), size_of(u8), len(buf), f) != len(buf) {
			libc.perror("PractRandTest pipe write")
			return
		}
	}
}
