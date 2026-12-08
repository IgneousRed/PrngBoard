package main

import "../../lib"
import "core:fmt"
import "core:os"
import "core:strconv"

init_u8 :: proc(seed: u8) -> u128 {return u128(seed)}
init_u16 :: proc(seed: u16) -> u128 {return u128(seed)}
init_u32 :: proc(seed: u32) -> u128 {return u128(seed)}
init_u64 :: proc(seed: u64) -> u128 {return u128(seed)}
init_u128 :: proc(seed: u128) -> u128 {return seed}

next :: proc(state: ^u128) -> u128 {
	value := state^ ~ 0xfedcba98765432100123456789abcdef
	state^ += 1
	return value
}

// Only run through check.py: it replaces PractRand with a bounded inert reader.
main :: proc() {
	fixture := os.get_env("PRNG_PIPE_FIXTURE", context.temp_allocator)
	assert(fixture == "1")
	assert(len(os.args) == 4)
	width, ok := strconv.parse_int(os.args[1])
	assert(ok)
	seed: u128
	switch os.args[3] {
	case "zero": seed = 0
	case "one": seed = 1
	case "max": seed = ~u128(0)
	case: panic("unknown seed")
	}
	switch os.args[2] {
	case "8": lib.test_rng(init_u8, next, u8(seed), int(width))
	case "16": lib.test_rng(init_u16, next, u16(seed), int(width))
	case "32": lib.test_rng(init_u32, next, u32(seed), int(width))
	case "64": lib.test_rng(init_u64, next, u64(seed), int(width))
	case "128": lib.test_rng(init_u128, next, seed, int(width))
	case: panic("unknown seed type")
	}
	fmt.println("pipe writer returned")
}
