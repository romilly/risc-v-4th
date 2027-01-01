# risc-v-4th documentation

[View the project on GitHub](https://github.com/romilly/risc-v-4th)

There is nothing to install:

- **No board?** Start with the [Two Minute Tutorial](two-minute-tutorial.md). Its examples run on a simulated Pico, inside the page.
- **Have a Pico 2?** [Load Forth onto it](load-the-board.md), then open **[Forth in your browser](https://romilly.github.io/risc-v-4th/web/)** to connect to it.

## Tutorials

You can run the examples in these pages on a simulated Pico, inside your browser. If you have a Pico 2, you can use that instead.

- [Two Minute Tutorial](two-minute-tutorial.md)
- [Watch Forth run](watch-forth.md), one word at a time, and see what happens to the stacks
- [Five Minute Tutorial](five-minute-tutorial.md): decisions, loops and variables, and a game to test how fast you are
- [Blink the LED](blink.md)
- [A button that interrupts](button.md)
- [Write some machine code](machine-code.md)

## How-to guides

- [Load Forth onto the board](load-the-board.md)
- [Use Forth in your browser](demos.md): connect to your board, load files, and play and record demos
- [Put Forth in your own web page](embedding.md), for lessons that run on a simulated Pico, or the reader's own
- [Use the Pico's pins](pins.md)
- [Talk to an I2C device](i2c.md), such as a sensor
- [Connect SPI devices](spi.md), such as a display or a chip that adds more pins
- [Use a Pimoroni Explorer](explorer.md): its display and buttons, and a game to play against the Pico
- [Run a word at regular intervals](timer.md)
- [Use random numbers](random.md)
- [Draw a chart](plot.md) of the numbers that your program prints
- [Use floating-point numbers](floating-point.md)
- [Look around inside Forth](look-around.md): show the stack, words and memory
- [Write a word in assembly language](assembly-language.md)

## Reference

- [How this Forth follows the standard](standard.md): sizes, choices, and what happens after a mistake

## Explanation

- [How Forth builds itself](metacompiler.md): the metacompiler, with a very small example to try
- [Project brief](https://github.com/romilly/risc-v-4th/blob/main/plan/PROJECT_BRIEF.md): the design, the decisions behind it, and what comes next

## Installation and development

- [For developers](developers.md)
- [Use the forth command](terminal.md): a prompt in a terminal, for people who have installed the project
