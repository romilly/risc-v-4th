# Run a word at regular intervals

`every` runs one of your words again and again, while you carry on typing or run other programs. This blinks the LED on a Pico 2, or on the simulated one here:

```forth
25 constant led
led pin-output
: change-led led pin-toggle ;
' change-led 500 every
```

The LED changes every 500 milliseconds, so it blinks once a second. Forth still answers you:

```forth
1 2 + .
```

The answer is `3 ok`, and the LED carries on. To stop it, type `timer-off` at a prompt.

If there are no **Run** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/timer).

| Type this | What it does |
|---|---|
| `' word 500 every` | run `word` every 500 milliseconds. The shortest interval is 1 |
| `timer-off` | stop running it. The word can also do this itself |

There is one timer, so `every` replaces the word that was running before.

## What the word can do

The processor interrupts whatever Forth is doing, runs your word, and then carries on. Your word has stacks of its own, so the program that was interrupted does not notice. But it can run at any moment, so follow these rules:

- **Leave the stack as you found it.** The word gets nothing on the stack, and must leave nothing.
- **Be quick.** Nothing else happens while the word runs, and Ctrl-C has to wait for it.
- **Do not wait for a key.** `key` and `accept` would wait for ever, because characters arrive by interrupt too.
- **Do not print numbers or define words.** `.` and `:` use memory that the program may be in the middle of using. To see what the word is doing, store a number in a variable and look at it from the prompt.

If the word makes a mistake, Forth shows the message, returns to the prompt and stops the timer. The program that was interrupted is stopped too.

Ctrl-C stops the program that is running, but not the timer.

## Share data safely

Suppose that your word changes two variables, and a program reads both. The interrupt could come after the program has read the first, and then the two would not match. Put the part that reads them in a word, and run it with `critical`, which holds back interrupts until it has finished:

```forth
variable minutes variable seconds
: read-time minutes @ seconds @ ;
: show-time ['] read-time critical swap . . ;
show-time
```

Nothing has changed the variables yet, so the answer is `0 0 ok`.

A program that only reads or stores one variable does not need this. `+!` in a program does, if your word changes the same variable.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
