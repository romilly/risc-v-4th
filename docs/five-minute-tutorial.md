# Five Minute Tutorial

This follows the [Two Minute Tutorial](two-minute-tutorial.md). You will write a word in Forth, then write it again in the chip's own machine code. Type each line and press Enter. Forth adds the answers, such as `ok`.

## Make a decision

`mod` gives the remainder after a division, and `0=` asks whether a number is zero. In Forth, `-1` means true and `0` means false:

```text
: even? 2 mod 0= ; ok
6 even? . -1 ok
7 even? . 0 ok
```

`if` takes that answer from the stack. The words up to `else` run if it is true, and the words from `else` to `then` run if it is false:

```text
: parity even? if ." even " else ." odd " then ; ok
6 parity even ok
7 parity odd ok
```

## Repeat until something is true

This finds the greatest number that divides two others. It is Euclid's method: replace the two numbers with the second one and the remainder, until the remainder is zero.

A definition can take several lines. Forth says `ok` when it is finished. The part in brackets is a comment: it says what the word takes from the stack, and what it leaves there.

```text
: gcd ( a b -- divisor )
begin dup while
swap over mod
repeat drop ; ok
48 18 gcd . 6 ok
```

`while` leaves the loop when the top number is zero, and `repeat` goes back to `begin`. This is what happens to the stack the first time round, with the top on the right:

| Word | Stack afterwards |
|---|---|
| | `48 18` |
| `swap` | `18 48` |
| `over` | `18 48 18` |
| `mod` | `18 12` |

## Write some machine code

`code` starts a word that is made of the chip's own instructions, and `end-code` finishes it. `tos` is the part of the chip that holds the top of the stack. This adds it to itself, and puts the result back in `tos`:

```text
code double ok
tos tos tos add, ok
end-code ok
21 double . 42 ok
```

You can use it like any other word:

```text
: quadruple double double ; ok
5 quadruple . 20 ok
```

## Write `gcd` in machine code

This works in the same way as `gcd`:

```text
code fast-gcd ok
a0 0 psp lw, ok
psp psp 4 addi, ok
label again ok
tos to done beqz, ok
t2 a0 tos remu, ok
a0 tos mv, ok
tos t2 mv, ok
to again j, ok
label done ok
tos a0 mv, ok
end-code ok
48 18 fast-gcd . 6 ok
```

`a0` and `t2` are two more places in the chip that can hold a number. They are called *registers*, and so is `tos`.

| Lines | What they do |
|---|---|
| `a0 0 psp lw,` | Copy the second number on the stack from memory into `a0` |
| `psp psp 4 addi,` | Take that number off the stack |
| `label again` | Name this place, so that the code can come back to it |
| `tos to done beqz,` | If `tos` is zero, go to `done` |
| `t2 a0 tos remu,` | Divide `a0` by `tos`, and put the remainder in `t2` |
| `a0 tos mv,` | Copy `tos` into `a0` |
| `tos t2 mv,` | Copy the remainder into `tos` |
| `to again j,` | Go back to `again` |
| `tos a0 mv,` | Leave the answer on top of the stack |

Do the two words agree? `2dup` copies the top two numbers, so that each word has its own:

```text
: both 2dup gcd . fast-gcd . ; ok
1071 462 both 21 21 ok
```

If you make a mistake in the middle of a `code` word, type `only`, then start the word again. If Forth stops answering, [load it](load-the-board.md) again.

## Where to go next

- [Blink the LED](blink.md) on a Pico 2.
- [Look around inside Forth](look-around.md) shows how to see what your words are made of. Try `see gcd`.
- [Write a word in assembly language](assembly-language.md) has more about registers, labels and mistakes.
- Forth itself is made in the same way. Look for `header *` in [arithmetic.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/metacompiler/arithmetic.fs), and for `: max` in [core.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/forth/core.fs).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
