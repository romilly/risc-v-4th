# Random Number Generation Plan for `risc-v-4th`

**Built in version 0.2.24,** on 31 December 2026. Romilly tried it on a board, and it works. `docs/random.md` explains the words. There is no `SRAND`: a seed of 0 asks for the board's own, so any number can be stored in `SEED`. It comes after the changes to the course outline, and before plotting and floating point.

* **Names follow Gforth:** `RND` gives a raw number, and `RANDOM` takes a limit. So `6 random 1+ .` rolls a die. There is no `CHOOSE`.
* **The first seed on a Pico comes from the boot ROM,** which makes a 128-bit random number each time that the chip starts. We do not run the TRNG ourselves.
* **The simulated Pico imitates that ROM function,** and gets its number from the browser's `crypto.getRandomValues()`. So the same Forth runs on both.
* **QEMU has no such ROM,** so it starts from a fixed seed.
* **A chosen seed always gives the same numbers,** which tests and lessons need.

## 1. Forth-2012 Standard Status
* **Not Standardized:** The Forth-2012 specification does **not** include an official wordset or optional extension for random number generation.
* **De Facto Conventions:** Most modern Forth systems (such as Gforth, SwiftForth, and SwapForth) follow a shared informal convention for random number words, making third-party Forth code straightforward to port if those names are adopted.

---

## 2. Recommended Architecture for `risc-v-4th`
Because `risc-v-4th` targets both **QEMU (`rv32`)** and the **Raspberry Pi Pico 2 (RP2350)** under an MIT license, the cleanest design combines a **pure-Forth software PRNG** with a seed from the **RP2350's boot ROM**:

### A. Pure-Forth Software PRNG (Core Engine)
* **Why it fits:** Deterministic, fast, zero external dependencies, and works identically under both QEMU and real Pico 2 hardware.
* **Algorithm Options:**
  1. **Xorshift32 (Marsaglia `13, 17, 5` triplet):** Minimal (~10 lines of pure Forth using `XOR`, `LSHIFT`, `RSHIFT`), native to 32-bit cells, fast for games and general use (must ensure state is never `0`).
  2. **Xoshiro128++ or PCG32:** ~25 lines of pure Forth using 32-bit cells and `UM*`/`D+`; higher statistical quality, recommended if generating uniform floating-point numbers (`[0.0, 1.0)`) once the floating-point wordset is added.

### B. A Seed from the Boot ROM
* **How:** the ROM function `get_sys_info` (code `GS`, datasheet section 5.4.8.17) with the flag `0x0010`, `BOOT_RANDOM`. It fills a buffer with a word that says which flags it supports, and then four random words. `ROM-CALL` in `rom_pico.fs` can call it. The number changes each time that the chip starts.
* **Checked on a board:** it works from our Forth, and the numbers are different after a restart.
* **Why not the TRNG directly:** the RP2350 includes a memory-mapped True Random Number Generator peripheral (`TRNG_BASE` at `0x400f0000`) driven by ring oscillators. It needs setting up, and can sometimes take more than 100 times as long as usual (section 12.12.4). The boot ROM has already used it.
* **Where the code goes:** in files ending in `_pico` and `_qemu`, like everything else that depends on a board.

---

## 3. Useful Reference Libraries & Implementations

| Source / Reference | License / Availability | Description | Applicability to `risc-v-4th` |
| :--- | :--- | :--- | :--- |
| **James Bowman's 32-bit Xorshift** | Public / Permissive (ANS Forth snippet) | Minimal 32-bit `xorshift` PRNG written for SwapForth/J1 using Core words. | Ideal baseline pattern for a lightweight, readable 32-bit Forth PRNG. |
| **`xor-prng` (`theForth.net`)** | Permissive Forth package | Standard Forth package implementing 16-bit and 32-bit xorshift generators. | Useful reference for standard Forth word factoring and testing. |
| **`gbforth` `random.fs`** | MIT | Compact xorshift generator (`seed` + `rand`). | MIT-compatible reference for minimal API structure. |
| **RP2350 Datasheet / Pico SDK (`pico_rand`)** | BSD-3-Clause (MIT-compatible) | Documents the RP2350 TRNG peripheral registers and ring-oscillator entropy polling. | Only needed if we ever use the TRNG directly. |

---

## 4. Recommended Wordset Interface

| Word | Stack Effect | Description |
| :--- | :--- | :--- |
| `SEED` | `( -- addr )` | `VARIABLE` (or state array) holding the current PRNG state. |
| `SRAND` | `( u -- )` | Initializes the PRNG state (substituting a non-zero constant if `0` is passed to xorshift). |
| `RND` | `( -- u )` | Advances the PRNG and returns a full 32-bit unsigned random integer. |
| `RANDOM` | `( u1 -- u2 )` | Returns a random integer in `0 <= u2 < u1` using `RND UM* NIP`. |
| `FRANDOM` | `( -- ) ( F: -- r )` | *(Optional, post-FP)* Converts the upper 23/24 bits of `RND` into a uniform float in `[0.0, 1.0)`. |
