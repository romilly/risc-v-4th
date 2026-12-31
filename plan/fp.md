# Floating-Point Implementation Plan for `risc-v-4th`

**Stage 1 is begun,** on 31 December 2026: `examples/floating-point.fs` has the stack, arithmetic, comparisons, conversions, memory, input and output. Romilly tried it on a board, and it works. Still to come: the words for double precision in memory (`DF@` and the others), `FVALUE`, `FFIELD:`, the transcendental functions, the standard's test suite, and Stage 2.

It was decided to do this last, after the course outline, random numbers and plotting.

* **Numbers are typed as the standard says:** `3.14e`, not `3.14`. The course must explain this, because it will surprise people who know Python.
* **The optional extensions are included,** with the transcendental functions, such as `FSIN`, `FEXP` and `FLN`.
* **The fast code is adapted from the Pico SDK,** so its BSD notice must be kept. Section 6 says how.

## 1. Project Context & Constraints
* **Project:** `risc-v-4th` (`github.com/romilly/risc-v-4th`)
* **Target Hardware & Emulation:** Raspberry Pi Pico 2 (RP2350 Hazard3 RISC-V cores, `RV32IMACZb*`) and QEMU (`rv32`), running bare-metal with no operating system or C runtime.
* **Architecture:** Self-hosting Forth kernel bootstrapped via GNU assembler, featuring its own built-in RISC-V Forth assembler.
* **Standards Compliance:** Must remain **Forth-2012** compliant (including a dedicated floating-point stack separate from the data stack) and pass the floating-point tests that suit it in Gerry Jackson's Forth 2012 test suite (the folder `src/fp`, which has several files).
* **Licensing:** MIT-compatible (all integrated code or reference ports must be MIT, BSD-3-Clause, Unlicense, or written from scratch; GPLv3 libraries such as `amforth-float` must not be copied).

---

## 2. Strategic Decision: Two-Stage Implementation
To preserve readability, self-hosting simplicity, and high execution speed where needed, floating-point support will be built in two interchangeable layers sharing the exact same Forth-2012 word interface and floating-point stack representation:

1. **Stage 1: Pure Forth Implementation (Reference & Portability)**
   * Written entirely in high-level Forth-2012.
   * Serves as the readable, self-contained baseline and reference oracle.
   * Requires zero assembler changes and works immediately on both QEMU and RP2350 hardware.
2. **Stage 2: RISC-V Forth Assembler Implementation (Performance Option)**
   * Drop-in `CODE` word replacements for the core arithmetic and conversion primitives using `risc-v-4th`'s native Forth assembler.
   * Adapted from MIT-compatible RP2350 RISC-V assembly (`pico_float`, and perhaps `PicoLibSDK`).

---

## 3. MIT-Compatible Reference Libraries Evaluated

| Library | License | Language | Key Characteristics | Role in `risc-v-4th` |
| :--- | :--- | :--- | :--- | :--- |
| **Raspberry Pi Pico SDK (`pico_float`)** | BSD-3-Clause | Hazard3 RISC-V ASM (`float_single_hazard3.S`) | Hand-tuned RV32 assembly for RP2350. Only adds, subtracts and multiplies. Rounds to nearest, but treats subnormals as zero, so it is not fully IEEE-754 compliant. | **Primary reference** for `F+`, `F-` and `F*` in Stage 2. Division is ours to write. |
| **PicoLibSDK** | Unlicense | Hazard3 RISC-V ASM (`sdk_float_riscv.S`) | Standalone RV32 float & scientific math (`sin`, `cos`, `sqrt`, `log`, `exp`); trades strict 1-LSB IEEE compliance for speed. | **Secondary reference** for optional Forth-2012 Floating-Point Extension (`FLOATING EXT`) transcendental words. **Not checked yet:** its files and its licence. |
| **Berkeley SoftFloat 3e** | BSD-3-Clause | Portable C | Reference IEEE-754 implementation (16/32/64-bit, rounding modes, exceptions). | Useful for verifying edge cases (NaNs, subnormals, rounding) if needed. |
| **amforth-float** | GPLv3 | Pure Forth | Pure Forth float implementation for 8/16-bit AVR. | **Excluded from code reuse** due to GPLv3 license incompatibility with MIT. |

---

## 4. Technical Design for Forth-2012 Compliance

### Representation & Memory Layout
* **Precision:** 32-bit IEEE-754 single-precision (`1` sign bit, `8` exponent bits, `23` mantissa bits). Fits natively in a single 32-bit RISC-V cell (`1 FLOATS = 4` bytes, `ALIGNED` and `FALIGNED` are identical).
* **Floating-Point Stack:** Allocate a dedicated stack buffer in RAM (e.g., 16 to 32 cells) with a dedicated stack pointer (either a reserved RISC-V register or a `VARIABLE` in the pure Forth version) to satisfy the Forth-2012 requirement that the floating-point stack is separate from the data stack.
* **Environment Queries:** Update `ENVIRONMENT?` to report `FLOATING`, `FLOATING-STACK`, and `MAX-FLOAT` accurately.

* **Subnormals:** Stage 1 treats them as zero too, so that both stages give the same answers.
* **Transcendental functions:** written in Forth, on top of the arithmetic words, so they work in both stages. The Pico SDK has none for RISC-V in `pico_float`.

### Words to provide

The standard's `FLOATING` word set is smaller than this list. `S>F`, `F>S`, `FABS`, `F~`, `F.`, `FE.`, `FS.`, `PRECISION`, `SET-PRECISION` and the `SF` and `DF` words are in `FLOATING EXT`. We want both.

* **Stack Manipulation:** `FDROP`, `FDUP`, `FOVER`, `FROT`, `FSWAP`, `FDEPTH`
* **Memory Access:** `F@`, `F!`, `SF@`, `SF!`, `DF@`, `DF!`, `FLOATS`, `FLOAT+`, `FALIGN`, `FALIGNED`, `SFLOATS`, `SFLOAT+`, `DFLOATS`, `DFLOAT+`
* **Literals & Variables:** `FLITERAL`, `FCONSTANT`, `FVARIABLE`
* **Conversions:** `S>F`, `F>S`, `D>F`, `F>D`, `REPRESENT`, `>FLOAT`
* **Arithmetic & Comparisons:** `F+`, `F-`, `F*`, `F/`, `FNEGATE`, `FABS`, `FMAX`, `FMIN`, `FLOOR`, `FROUND`, `F0=`, `F0<`, `F<`, `F~`
* **Input / Output:** `F.`, `FE.`, `FS.`, `PRECISION`, `SET-PRECISION`
* **Transcendental and power functions:** `FSQRT`, `F**`, `FEXP`, `FEXPM1`, `FLN`, `FLNP1`, `FLOG`, `FALOG`, `FSIN`, `FCOS`, `FSINCOS`, `FTAN`, `FASIN`, `FACOS`, `FATAN`, `FATAN2`, `FSINH`, `FCOSH`, `FTANH`, `FASINH`, `FACOSH`, `FATANH`
* **The other extensions:** `FTRUNC`, `FVALUE`, `FFIELD:`, `SFALIGN`, `SFALIGNED`, `DFALIGN`, `DFALIGNED`. `FVALUE` needs `TO`, which is already a word in our assembler, so this needs thought.

*(Note: Keep `>FLOAT`, `REPRESENT`, `F.`, `FE.`, and `FS.` in high-level Forth across both Stage 1 and Stage 2 so assembly primitives remain minimal.)*

---

## 5. Next Steps for Implementation (with Claude Code)
1. **Scaffold the FP Stack & Memory Words:** Define the separate floating-point stack, stack-checking helpers, memory words (`F@`, `F!`, `FLOATS`, `FALIGN`), and defining words (`FVARIABLE`, `FCONSTANT`, `FLITERAL`).
2. **Implement Stage 1 (Pure Forth Primitives):** Write clean MIT-licensed 32-bit IEEE-754 unpack/pack helpers and implement `S>F`, `F>S`, `F+`, `F-`, `F*`, `F/`, `FNEGATE`, `FABS`, `F0=`, `F0<`, and `F<`.
3. **Implement Formatting & Parsing:** Add `>FLOAT`, `REPRESENT`, `F.`, `FS.`, and `FE.` in pure Forth, and hook floating-point literal recognition into the outer interpreter (`INTERPRET`).
4. **Validate with Forth-2012 Test Suite:** Run the suitable files from `src/fp` in Gerry Jackson's suite under QEMU to verify Forth-2012 compliance and IEEE-754 edge cases.
5. **Write the Transcendental Functions** in Forth, and test them in the same way.
6. **Implement Stage 2 (Optional Assembler Speedup):** Port `F+`, `F-` and `F*` from `pico_float`'s `float_single_hazard3.S` as drop-in `CODE` words, write `F/`, and re-run the tests on both QEMU and the Pico 2. Check first which of its instructions our assembler has: it uses `binvi`, `bseti`, `clz`, `max`, `packh` and `h3.bextmi`. The last is special to Hazard3, and optional, so leave it out if QEMU is to test the code.

---

## 6. The licence

`risc-v-4th` is MIT. The code adapted from the Pico SDK is under the BSD 3-Clause licence, which asks for its notice in the source, and in the documentation or other material that comes with a compiled copy. When Stage 2 is added:

1. Keep Raspberry Pi's copyright notice, conditions and disclaimer at the top of the adapted file.
2. Add `THIRD-PARTY-LICENSES.md` with the full text, and link to it from the page with the downloads.
3. Say in the README: "MIT, except for the fast floating-point code, which is adapted from the Pico SDK under the BSD 3-Clause licence". Check the licence in `pyproject.toml` too.

Keep the fast code in a separate file to load, if possible. Then `forth.uf2` has none of it. Stage 1 is our own work, so it needs none of this.
