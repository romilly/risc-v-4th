# Two Minute Tutorial

Forth is a small language that is available on many computers and microcontrollers. This version runs directly on a Raspberry Pi Pico 2, with no operating system.

You use it through a [REPL](https://en.wikipedia.org/wiki/Read%E2%80%93eval%E2%80%93print_loop), as you may have done with Python: you type some Forth, and it answers at once.

Forth looks a bit different to Python or C. But if you already know about functions, `if` statements and loops, it's easy to learn once you've mastered one new idea: the *stack*. You'll explore that, and more, in the examples below.

You can run each example on this page. They run on a *simulated* Pico, inside your browser, so there is nothing to buy or install. If you have a Pico of your own, you can [use that instead](#use-your-own-pico).

If there are no **Run** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/two-minute-tutorial).

## Say hello to Forth

Click **Run** under this example:

```forth
1 2 + .
```

Forth answers `3 ok`. In Python, you would write `print(1 + 2)`. The `ok` means that Forth has finished, and is ready for more.

You can change any example and run it again. You can also type at the `>` prompt below it, and press Enter.

## Numbers go on a stack

In Forth, the numbers come first. Each number that you type goes on top of a pile, called the *stack*. `+` takes two numbers off the stack, and puts their sum back. `.` takes the top number off, and prints it.

`.s` shows what is on the stack, and leaves it there:

```forth
7 8
.s
```

You see `7 8 ok`, with the top of the stack on the right. Both numbers are still there. Type `+ .` at the prompt, and Forth prints their sum, 15.

`dup` copies the top number. This is a way to square it:

```forth
5 dup * .
```

The answer is `25 ok`.

## Make a word of your own

Forth's commands are called *words*, even `+` and `.`. A word is like a function in Python. To make one, type a colon, its name, what it does, and a semicolon:

```forth
: square dup * ;
7 square .
```

The answer is `49 ok`. The new word has no parameters. It takes its number from the stack, and leaves its result there.

Now you can use `square` like any other word. This one uses it in a loop:

```forth
: squares 6 1 do i square . loop ;
squares
```

You see `1 4 9 16 25 ok`. `6 1 do` is like Python's `for i in range(1, 6)`, so it stops before it gets to 6. `i` puts the number that it has reached on the stack.

## Print some text

`."` prints everything up to the next `"`. Leave a space after it, because it is a word too:

```forth
: greet ." Hello, world! " ;
greet
```

You see `Hello, world! ok`.

## Make a mistake

Forth does not know this word:

```forth
hello
```

It answers `hello ?`, and empties the stack. Nothing is broken, and your own words are still there. Change `hello` to `greet`, and run it again.

## Use your own Pico

A real Pico runs exactly the same Forth. You need a Pico 2, a serial cable, and a computer with Chrome, Edge or a recent Firefox. [Load Forth onto the board](load-the-board.md) shows how to [connect the cables](load-the-board.md#2-connect-the-cables) and put Forth on your Pico.

When it is connected, click **Use my own Pico** under any example. Your browser asks which port to use. Choose the serial cable, which is usually called `FT232R` or `TTL232R`. If you use a Debug Probe, look for `CMSIS-DAP` in the name. From then on, every example on this page runs on your Pico.

To disconnect your Pico, click **Use the simulated Pico**. Other programs can then use the serial port.

## What next?

- Type `words` at a prompt, to see every word that Forth knows. The ones that you made are at the start.
- Try the [Five Minute Tutorial](five-minute-tutorial.md).
- If you have a Pico with Forth on it, open [Forth in your browser](https://romilly.github.io/risc-v-4th/web/) to type your own programs and [load them from files](demos.md#load-a-file).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
