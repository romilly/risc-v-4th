# Five Minute Tutorial

This follows the [Two Minute Tutorial](two-minute-tutorial.md). You will learn how Forth makes decisions, repeats things and remembers them. Then you will use all three to make a game that tests how fast you are.

Run each example on the simulated Pico, inside this page. If there are no **Run** buttons below, open the page [on our website](https://romilly.github.io/risc-v-4th/five-minute-tutorial).

## Make a decision

`<` compares two numbers, and leaves the answer on the stack. In Forth, `-1` means true and `0` means false:

```forth
3 5 < .
5 3 < .
```

The answers are `-1 ok`, because 3 is less than 5, and `0 ok`.

`if` takes an answer like that from the stack. The words up to `else` run if it is true, and the words from `else` to `then` run if it is false:

```forth
: compare < if ." less " else ." not less " then ;
3 5 compare
5 3 compare
```

You see `less ok`, and then `not less ok`.

In Python, the test comes after `if`. In Forth it comes before, because `if` needs its answer to be on the stack already. `then` only marks the end. You can leave out `else`, as you can in Python.

## Repeat until something is true

`begin` marks the start of a loop. `until` takes a number from the stack, and goes back to `begin` unless it is true:

```forth
: countdown begin dup . 1- dup 0= until drop ;
5 countdown
```

You see `5 4 3 2 1 ok`. Each time round, `dup .` prints a copy of the number, and `1-` takes one from it. `0=` asks whether a number is zero. At the end, `drop` throws away the zero that is left.

## Remember something

So far, every number has been on the stack. A *variable* keeps a number until you need it. `!` stores a number in it, and `@` fetches the number back:

```forth
variable score
5 score !
score @ .
```

The answer is `5 ok`. The name `score` does not give you the number itself. It says where the number is kept, like a pointer in C, so you need `@` to look there.

`+!` adds to a variable. A word can use it to keep count:

```forth
: win 10 score +! ;
0 score !
win win win
score @ .
```

The answer is `30 ok`.

## Get the LED and the button ready

The game needs a light and a button. The simulated Pico has an LED on pin 25, and a button on pin 15:

```forth
25 constant led
15 constant button
led pin-output
button pin-input
```

`constant` gives a number a name. The LED and the button appear above the prompt.

The next two words measure how long you take to press the button. `button pin-read` is `0` while you hold it down, and `-1` when you don't:

```forth
: wait-for-press begin button pin-read 0= until ;
: time-press timer wait-for-press timer swap - ticks-per-millisecond / ;
```

`timer` is a clock inside the chip, which changes 150 million times a second. `time-press` puts the time on the stack before you press the button, and again afterwards. `swap` changes the two over, so that `-` takes the start from the finish. Then `/` divides by `ticks-per-millisecond`, which leaves the number of milliseconds on the stack. This works for times up to 14 seconds.

## Play the game

Click **Run**, then watch the LED. When it comes on, press the button on pin 15, above the prompt, as fast as you can:

```forth
variable best
1000 best !
: wait-a-while timer 3000 mod abs 1000 + ms ;
: play
  wait-a-while
  led pin-high time-press led pin-low
  dup . ." milliseconds "
  dup best @ < if best ! ." Your best so far! " else drop then ;
play
```

You see something like `312 milliseconds Your best so far! ok`.

To play again, type `play` at the prompt. Forth remembers your best time until you click **Run**, which starts again.

- `wait-a-while` waits for between one and four seconds. `timer` changes so fast that nobody can guess it. `3000 mod` gives the remainder after dividing it by 3000, and `abs` removes the minus sign if there is one.
- `dup best @ <` asks whether this time is less than the best one. If it is, `best !` stores it.

**Can you improve it?** If you hold the button down before the LED comes on, your time is `0`. Change `play` so that it says `Too soon!` instead.

## Play it on a real Pico

Put [Forth on your Pico 2](load-the-board.md), and [connect a button](button.md#connect-a-real-button) to pin 15. Then click **Use my own Pico** under any example, and run the game again. Watch the LED on the board, not on this page.

## Where to go next

- [Blink the LED](blink.md), and [use a button that interrupts](button.md).
- [Write some machine code](machine-code.md): make a word from the chip's own instructions.
- [Look around inside Forth](look-around.md) shows how to see what your words are made of. Try `see play`.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
