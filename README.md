# risc-v-4th

A small Forth for RISC-V, for anyone who wants to see how a language works all the way down to the chip. It runs directly on the board, with no operating system, and is written to be read.

![A terminal on a PC, joined by a USB cable to a Pico 2 that is running Forth](docs/images/overview.svg)

It runs on a Raspberry Pi Pico 2, a Pimoroni Pico Plus 2 W or a [Pimoroni Explorer](https://romilly.github.io/risc-v-4th/explorer), and on a PC under the QEMU emulator. The first Pico and Pico W will not work, because they have no RISC-V processor.

**Status:** you can type numbers and more than 170 built-in words, and define new words that make decisions and loop. You can also make new kinds of word with `CREATE` and `DOES>`. It has all of the Core words of the [Forth 2012 standard](https://forth-standard.org/), and passes the standard's tests for them, on the board and under QEMU. See [how it follows the standard](https://romilly.github.io/risc-v-4th/standard). You can also [write words in RISC-V assembly language](https://romilly.github.io/risc-v-4th/assembly-language). Forth can also rebuild itself, including its own machine code: a Pico 2 has built its own kernel, and run it.

**[Read the documentation](https://romilly.github.io/risc-v-4th/)**

## Get started

- [Two Minute Tutorial](https://romilly.github.io/risc-v-4th/two-minute-tutorial): try Forth in your browser now, on a simulated Pico
- [Five Minute Tutorial](https://romilly.github.io/risc-v-4th/five-minute-tutorial)
- [Blink the LED](https://romilly.github.io/risc-v-4th/blink)
- [Load Forth onto the board](https://romilly.github.io/risc-v-4th/load-the-board)
- [Use a Pimoroni Explorer](https://romilly.github.io/risc-v-4th/explorer): draw on its display, read its buttons, and play tic-tac-toe against it
- **[Forth in your browser](https://romilly.github.io/risc-v-4th/web/)**: once Forth is on your board, connect to it here, with nothing to install

## Documentation

[All the documentation](https://romilly.github.io/risc-v-4th/) · [How it is designed](plan/PROJECT_BRIEF.md) · [For developers](https://romilly.github.io/risc-v-4th/developers)

## Thanks

The design owes a lot to Brad Rodriguez's articles, [Moving Forth](https://www.bradrodriguez.com/papers/).

## Licence

[MIT](LICENSE)
