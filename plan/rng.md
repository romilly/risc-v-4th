# Random Number Generation Plan for `risc-v-4th`

## 1. Forth-2012 Standard Status
* **Not Standardized:** The Forth-2012 specification does **not** include an official wordset or optional extension for random number generation.
* **De Facto Conventions:** Most modern Forth systems (such as Gforth, SwiftForth, and SwapForth) follow a shared informal convention for random number words, making third-party Forth code straightforward to port if those names are adopted.

---

## 2. Recommended Architecture for `risc-v-4th`
Because `risc-v-4th` targets both **QEMU (`rv32`)** and the **Raspberry Pi Pico 2 (RP2350)** under an MIT license, the cleanest design combines a **pure-Forth software PRNG** with optional **RP2350 hardware TRNG seeding**:

### A. Pure-Forth Software PRNG (Core Engine)
* **Why it fits:** Deterministic, fast, zero external dependencies, and works identically under both QEMU and real Pico 2 hardware.
* **Algorithm Options:**
  1. **Xorshift32 (Marsaglia `13, 17, 5` triplet):** Minimal (~10 lines of pure Forth using `XOR`, `LSHIFT`, `RSHIFT`), native to 32-bit cells, fast for games and general use (must ensure state is never `0`).
  2. **Xoshiro128++ or PCG32:** ~25 lines of pure Forth using 32-bit cells and `UM*`/`D+`; higher statistical quality, recommended if generating uniform floating-point numbers (`[0.0, 1.0)`) once the floating-point wordset is added.

### B. RP2350 Hardware TRNG (Entropy & Boot Seeding)
* **Hardware Capability:** The RP2350 includes a memory-mapped True Random Number Generator peripheral (`TRNG_BASE` at `0x400f0000`) driven by ring oscillators.
* **Integration:** Can be accessed directly via Forth `@` and `!` words to provide a raw hardware entropy word or to seed the software PRNG at boot so sequences differ across power cycles.
* **QEMU Caveat:** Standard QEMU `rv32` targets do not emulate RP2350-specific TRNG registers; hardware seeding should be guarded by a runtime board check or isolated to a Pico 2 initialization word.

---

## 3. Useful Reference Libraries & Implementations

| Source / Reference | License / Availability | Description | Applicability to `risc-v-4th` |
| :--- | :--- | :--- | :--- |
| **James Bowman's 32-bit Xorshift** | Public / Permissive (ANS Forth snippet) | Minimal 32-bit `xorshift` PRNG written for SwapForth/J1 using Core words. | Ideal baseline pattern for a lightweight, readable 32-bit Forth PRNG. |
| **`xor-prng` (`theForth.net`)** | Permissive Forth package | Standard Forth package implementing 16-bit and 32-bit xorshift generators. | Useful reference for standard Forth word factoring and testing. |
| **`gbforth` `random.fs`** | MIT | Compact xorshift generator (`seed` + `rand`). | MIT-compatible reference for minimal API structure. |
| **RP2350 Datasheet / Pico SDK (`pico_rand`)** | BSD-3-Clause (MIT-compatible) | Documents the RP2350 TRNG peripheral registers and ring-oscillator entropy polling. | Reference for implementing hardware entropy seeding on Pico 2. |

---

## 4. Recommended Wordset Interface

| Word | Stack Effect | Description |
| :--- | :--- | :--- |
| `SEED` | `( -- addr )` | `VARIABLE` (or state array) holding the current PRNG state. |
| `SRAND` | `( u -- )` | Initializes the PRNG state (substituting a non-zero constant if `0` is passed to xorshift). |
| `RANDOM` | `( -- u )` | Advances the PRNG and returns a full 32-bit unsigned random integer. |
| `CHOOSE` | `( u1 -- u2 )` | Returns a random integer in `0 <= u2 < u1` using `RANDOM SWAP UM* NIP` (avoids modulo bias). |
| `FRANDOM` | `( -- ) ( F: -- r )` | *(Optional, post-FP)* Converts the upper 23/24 bits of `RANDOM` into a uniform float in `[0.0, 1.0)`. |
