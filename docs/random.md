# Use random numbers

`random` gives you a number that nobody can guess, for games and experiments. It takes a limit from the stack, and leaves a number that is less than the limit. So this rolls a die, by adding 1 to a number from 0 to 5:

```forth
: roll 6 random 1+ . ;
```

Run it, and then type `roll` at the prompt a few times. You need version 0.2.24 of Forth, or later.

If there are no **Run** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/random).

| Type this | What it does |
|---|---|
| `6 random` | leaves a number from 0 to 5 |
| `rnd` | leaves any number that fits in a cell, positive or negative |
| `1234 seed !` | begins again from a number that you choose |
| `0 seed !` | goes back to the board's own seed |

## Get the same numbers again

Each number is made from the one before, starting with a *seed*. If you choose the seed, you always get the same numbers, on every board. That helps when you are testing a program:

```forth
: rolls 10 0 do 6 random 1+ . loop ;
1234 seed !
rolls
```

You see `5 2 5 6 4 4 6 3 1 2 ok`, however many times you run it.

If you don't choose a seed, Forth asks for one the first time that you need a random number:

- **A Pico** has a ROM that makes a random number each time the chip starts.
- **The simulated Pico** gets one from your browser.
- **QEMU** has nothing random, so there the numbers are always the same.

`0 seed !` asks again, but a Pico gives the same answer until it is restarted. So you get the same numbers as before, from the beginning.

## Do not use these to keep secrets

Someone who sees a few of the numbers from `rnd` can work out the rest. That does no harm in a game, but do not use them for passwords.

## How it works

`rnd` uses a method called *xorshift*, by George Marsaglia. It is short enough to read in [the source](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/forth/random.fs).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
