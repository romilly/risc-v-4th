# Use floating-point numbers

Forth's usual numbers are whole. If you load a file of extra words, you can also use numbers such as 3.14, and very large or small ones.

This is a first version. It does arithmetic, but it does not have `fsin`, `fsqrt` and similar words yet.

## Load the words

You need version 0.2.25 of Forth, or later. With the [`forth` command](terminal.md), type this at the prompt:

```text
include examples/floating-point.fs
```

You can also [load the file from the web page](demos.md#load-a-file). It is [on GitHub](https://github.com/romilly/risc-v-4th/blob/main/examples/floating-point.fs).

## Type an E

**Every floating-point number needs an `e`,** even if nothing comes after it:

```text
> 3.14e f.
3.14 ok
> 3.14 f.
3.14 ?
```

That is what the Forth standard says. The `e` is short for *exponent*: `1.5e3` is 1.5 times 10 to the power 3, which is 1500.

## Calculate

These numbers have a stack of their own. So the words that use it have names of their own too, which begin with `f`:

```text
> 1.5e 2.25e f+ f.
3.75 ok
> : area ( F: radius -- area ) fdup f* 3.14159e f* ;
ok
> 2e area f.
12.56636 ok
```

`( F: radius -- area )` is the usual way to say what happens to the floating-point stack.

| Words | What they do |
|---|---|
| `f+` `f-` `f*` `f/` | arithmetic |
| `fnegate` `fabs` `fmax` `fmin` | the same as the words without `f` |
| `floor` `fround` `ftrunc` | round down, to the nearest whole number, or towards zero |
| `fdup` `fdrop` `fswap` `fover` `frot` `fdepth` | the same as the words without `f` |
| `f<` `f0<` `f0=` `f~` | comparisons, which leave a flag on the usual stack |
| `s>f` `f>s` | move a whole number to the floating-point stack, or back. `f>s` leaves out any fraction |
| `fvariable` `fconstant` `f@` `f!` | keep numbers in memory |
| `f.` `fs.` `fe.` | print a number, such as `12345.`, `1.2345E4` or `12.345E3` |
| `3 set-precision` | show 3 digits. At first it is 7, and the most is 9 |

`f~` asks whether two numbers are nearly equal, because arithmetic with fractions is rarely exact. This asks whether they differ by less than 0.001: `0.001e f~`.

## What to expect

- **About 7 digits are right.** Each number takes one cell, in the form called single precision. `0.1e` is really about 0.100000001.
- **The largest number** is about 3.4e38. Anything larger becomes `inf`, which is short for infinity.
- **The smallest,** apart from zero, is about 1.2e-38. Anything smaller becomes zero.
- `0e 0e f/` gives `nan`, which means "not a number".
- **The floating-point stack holds 32 numbers.** After a mistake, whatever is on it stays there.
- **It is much slower than whole numbers,** because the chip's RISC-V cores cannot do this arithmetic themselves. The words are written in Forth, so that you can read how it is done.

If you only need a fixed number of decimal places, whole numbers are often better. Keep 21.5 degrees as 215 tenths, and use `*/` to scale it.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
