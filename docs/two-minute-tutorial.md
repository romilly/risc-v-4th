# Two Minute Tutorial

You need Forth [running on the board](load-the-board.md), with a terminal connected to it. Type each line and press Enter. Forth answers on the same line.

Forth keeps numbers on a *stack*. Typing a number puts it on top. A word such as `+` takes numbers from the top, and puts its result there. `.` takes the top number and prints it.

```text
1 2 + . 3 ok
```

You typed `1 2 + .` and Forth added `3 ok`. Now square a number. `dup` copies the top of the stack:

```text
5 dup * . 25 ok
```

The stack lasts from one line to the next. `.s` shows what is on it, with the top on the right:

```text
7 8 ok
.s 7 8 ok
+ . 15 ok
```

Numbers can be in any base. This switches to base 16, and back to 10, which is `a` in base 16:

```text
16 base ! ok
ff 1 + . 100 ok
a base ! ok
```

You can add words of your own. `:` starts a definition and `;` ends it:

```text
: square dup * ; ok
7 square . 49 ok
```

A definition can repeat something. `do` takes a limit and a first number, and `i` is the number that it has reached:

```text
: squares 6 1 do i square . loop ; ok
squares 1 4 9 16 25 ok
```

A definition can also print some text. Leave a space after `."`:

```text
: greet ." Hello, world! " ; ok
greet Hello, world! ok
```

`words` lists every word that Forth knows, starting with the newest. Try it.

If Forth does not know a word, it says so and empties the stack:

```text
hello hello ?
```

It also tells you if you take a number that is not there:

```text
drop stack underflow
```

`bye` stops Forth. You then have to load it again, or unplug the board and plug it in if you [keep Forth on the board](load-the-board.md#keep-forth-on-the-board).

Next, try the [Five Minute Tutorial](five-minute-tutorial.md).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
