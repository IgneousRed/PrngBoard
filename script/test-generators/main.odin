package main

import "../../FSR"
import "../../MWC"
import "../../MWCP"
import "../../Odin"
import "../../SFC"
import "../../SFCK"
import "../../WYR"
import "../../lib"
import "base:intrinsics"
import "core:fmt"

#assert(!ODIN_DISABLE_ASSERT, "Generator checks require assertions")

// Bounded repeatability/state smoke checks, not randomness or performance tests.
smoke :: proc(init: proc(_: $S) -> $R, next: proc(_: ^R) -> $O) {
	seeds := [3]S{0, 1, ~S(0)}
	for seed in seeds {
		left, right := init(seed), init(seed)
		initial := left
		nonzero := false
		for _ in 0 ..< 1000 {
			a, b := next(&left), next(&right)
			assert(a == b)
			nonzero = nonzero || a != 0
		}
		assert(left == right)
		assert(left != initial)
		assert(nonzero)
	}
}

check_primes :: proc() {
	// Compare both public helpers to a sieve, including squares and cache growth.
	composite: [4096]bool
	index: uint
	for n in 2 ..< len(composite) {
		assert(lib.is_prime(u64(n)) == !composite[n])
		if composite[n] {continue}
		assert(lib.nth_prime(index) == uint(n))
		index += 1
		for multiple := n * n; multiple < len(composite); multiple += n {
			composite[multiple] = true
		}
	}
	assert(lib.nth_prime(0) == 2)
	assert(lib.nth_prime(9_999) == 104_729)
	assert(lib.nth_prime(24) == 97)

	// Exercise full-width products, a large prime square and strong pseudoprimes.
	assert(!lib.is_prime(0))
	assert(!lib.is_prime(1))
	assert(lib.is_prime(65_537))
	assert(lib.is_prime(18_446_744_073_709_551_557))
	assert(!lib.is_prime(4_294_967_291 * 4_294_967_291))
	assert(!lib.is_prime(341_550_071_728_321))
	assert(!lib.is_prime(3_825_123_056_546_413_051))
	assert(!lib.is_prime(~u64(0)))
}

main :: proc() {
	smoke(FSR.FSR8_init, FSR.FSR8_u8)
	smoke(FSR.FSR16_init, FSR.FSR16_u16)
	smoke(FSR.FSR32_init, FSR.FSR32_u32)
	smoke(FSR.FSR64_init, FSR.FSR64_u64)
	smoke(MWC.MWC8_init, MWC.MWC8_u8)
	smoke(MWC.MWC16_init, MWC.MWC16_u16)
	smoke(MWC.MWC32_init, MWC.MWC32_u32)
	smoke(MWC.MWC64_init, MWC.MWC64_u64)
	smoke(MWCP.MWCP8_init, MWCP.MWCP8_u8)
	smoke(MWCP.MWCP16_init, MWCP.MWCP16_u16)
	smoke(MWCP.MWCP32_init, MWCP.MWCP32_u32)
	smoke(MWCP.MWCP64_init, MWCP.MWCP64_u64)
	smoke(SFC.SFC8_init, SFC.SFC8_u8)
	smoke(SFC.SFC16_init, SFC.SFC16_u16)
	smoke(SFC.SFC32_init, SFC.SFC32_u32)
	smoke(SFC.SFC64_init, SFC.SFC64_u64)
	smoke(SFCK.SFCK8_init, SFCK.SFCK8_u8)
	smoke(SFCK.SFCK16_init, SFCK.SFCK16_u16)
	smoke(SFCK.SFCK32_init, SFCK.SFCK32_u32)
	smoke(SFCK.SFCK64_init, SFCK.SFCK64_u64)
	smoke(WYR.WYR32_init, WYR.WYR32_u32)
	smoke(WYR.WYR64_init, WYR.WYR64_u64)
	smoke(Odin.Odin_init, Odin.Odin_u64)

	// Mathematical fixtures, independent of generated PRNG output.
	check_primes()
	assert(lib.balanced_prime(2) == 2)
	assert(intrinsics.count_ones(u8(0x0f)) == 4)
	assert(intrinsics.count_trailing_zeros(u64(16)) == 4)
	fmt.println("23 generator variants: 3 seeds x 1000 steps; prime/intrinsic checks passed")
}
