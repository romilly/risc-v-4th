# Five Minute Tutorial

This follows the [Two Minute Tutorial](two-minute-tutorial.md). You will write a word in Forth, then write it again in the chip's own machine code. Run each example on the simulated Pico, or on your own.

If there are no **Run** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/five-minute-tutorial).

## Make a decision

`mod` gives the remainder after a division, and `0=` asks whether a number is zero. In Forth, `-1` means true and `0` means false:

```forth
: even? 2 mod 0= ;
6 even? .
7 even? .
```

The answers are `-1 ok` for 6, and `0 ok` for 7.

`if` takes that answer from the stack. The words up to `else` run if it is true, and the words from `else` to `then` run if it is false:

```forth
: parity even? if ." even " else ." odd " then ;
6 parity
7 parity
```

You see `even ok`, and then `odd ok`.

## Repeat until something is true

This finds the greatest number that divides two others. It is Euclid's method: replace the two numbers with the second one and the remainder, until the remainder is zero.

A definition can take several lines. Forth says `ok` when it is finished. The part in brackets is a comment: it says what the word takes from the stack, and what it leaves there.

```forth
: gcd ( a b -- divisor )
  begin dup while
    swap over mod
  repeat drop ;
48 18 gcd .
```

The answer is `6 ok`.

`while` leaves the loop when the top number is zero, and `repeat` goes back to `begin`. This is what happens to the stack the first time round, with the top on the right:

| Word | Stack afterwards |
|---|---|
| | `48 18` |
| `swap` | `18 48` |
| `over` | `18 48 18` |
| `mod` | `18 12` |

## Write some machine code

`code` starts a word that is made of the chip's own instructions, and `end-code` finishes it. `tos` is the part of the chip that holds the top of the stack. This adds it to itself, and puts the result back in `tos`:

```forth
code double
  tos tos tos add,
end-code
21 double .
```

The answer is `42 ok`. Even the simulated Pico runs real machine code, by doing what a RISC-V processor would do for each instruction.

You can use it like any other word:

```forth
: quadruple double double ;
5 quadruple .
```

The answer is `20 ok`.

## Write `gcd` in machine code

This works in the same way as `gcd`:

```forth
code fast-gcd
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
48 18 fast-gcd .
```

The answer is `6 ok` again. `a0` and `t2` are two more places in the chip that can hold a number. They are called *registers*, and so is `tos`.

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

```forth
: both 2dup gcd . fast-gcd . ;
1071 462 both
```

They do: you see `21 21 ok`.

If you make a mistake in the middle of a `code` word, type `only` at the prompt, then run the example again. If Forth stops answering, reload this page. On your own Pico, [load Forth](load-the-board.md) again.

## Where to go next

- [Blink the LED](blink.md), on the simulated Pico or your own.
- [Look around inside Forth](look-around.md) shows how to see what your words are made of. Try `see gcd`.
- [Write a word in assembly language](assembly-language.md) has more about registers, labels and mistakes.
- Forth itself is made in the same way. Look for `header *` in [arithmetic.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/metacompiler/arithmetic.fs), and for `: max` in [core.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/forth/core.fs).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
