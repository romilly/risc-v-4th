# Write a word in assembly language

`code` starts a word in machine code, and `end-code` finishes it. Instructions use the same names and order as in the [GNU assembler](https://github.com/riscv-non-isa/riscv-asm-manual), but the instruction comes last, with a comma after its name:

| GNU | Forth |
|---|---|
| `add t0, t1, t2` | `t0 t1 t2 add,` |
| `lw t0, 8(s2)` | `t0 8 s2 lw,` |
| `li t0, 1000` | `t0 1000 li,` |
| `beqz t0, done` | `t0 to done beqz,` |
| `done:` | `label done` |
| `.word done` | `address-of done` |
| `la t0, table` | `t0 to table la,` |
| `lw t0, table` | `t0 to table load,` |

You can run the examples on a simulated Pico in this page, or on your own. If there are no **Run** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/assembly-language).

## A first word

The top of the data stack is in the register `tos`. This doubles it:

```forth
code double tos tos tos add, end-code
21 double .
```

The answer is `42 ok`.

## Take two items from the stack

The other items are in memory, and `psp` holds the address of the first of them. Load it, then move `psp` up by 4 bytes. This is how `+` works:

```forth
code plus
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos add,
end-code
30 12 plus .
```

The answer is `42 ok` again.

## Loops and decisions

`label` names a place, and `to` refers to it, before or after. This finds the greatest number that divides two others:

```forth
code gcd
  a0 0 psp lw,
  psp psp 4 addi,
label again
  tos to done beqz,
  t2 a0 tos remu,
  a0 tos mv,
  tos t2 mv,
  to again j,
label done
  tos a0 mv,
end-code
48 18 gcd .
```

The answer is `6 ok`. Each `code` word has labels of its own, so you can use the same names in the next one.

## Which registers you can use

- Change any register whose name starts with `t` or `a`. Forth calls two of them `w` (`t0`) and `x` (`t1`).
- `tos`, `psp`, `rsp` and `ip` belong to Forth. Change them only to do what Forth expects.
- Leave the others alone.

## If it goes wrong

- If you used a label but never placed it, `end-code` shows its name and `?`.
- After any mistake, type `only` to stop using the assembler's names. Then start the word again.
- A branch reaches about 4000 bytes either way, and a jump about a million. If a place is `too far away` for a branch, branch around a jump instead.
- Nothing checks that a number fits in its instruction. `addi,` and the offsets of `lw,` and `sw,` can be from -2048 to 2047.
- A mistake in machine code can stop Forth. Reload this page, or load Forth onto your board again.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
