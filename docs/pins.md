# Use the Pico's pins

These words are for a Pico 2, real or simulated. They are not there under QEMU. Each takes the pin's GP number, which is not the same as its place on the edge of the board. The [Pico 2 datasheet](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf) has a drawing that shows both.

| Type | To |
|---|---|
| `25 pin-output` | make GP25 an output |
| `25 pin-high` | put 3.3 volts on it |
| `25 pin-low` | put 0 volts on it |
| `25 pin-toggle` | change it from one to the other |
| `15 pin-input` | make GP15 an input |
| `15 pin-read .` | print `-1` if GP15 is high, or `0` if it is low |
| `500 ms` | wait for half a second |

## Read a button

The simulated Pico on this page has a button on GP15. For a real one, connect one side of a button to GP15, and the other side to a GND pin. You need no other parts, because `pin-input` also connects the pin to 3.3 volts, through a large resistor inside the chip. So the pin is high until you press the button, which makes it low.

This waits for you to press the button:

```forth
15 pin-input
: wait-for-button begin 15 pin-read while repeat ;
wait-for-button
```

If there is no **Run** button here, open this page [on our website](https://romilly.github.io/risc-v-4th/pins).

## Run a word when a pin changes

These make the chip interrupt Forth, so they work while you type or run a program. The [button tutorial](button.md) uses them.

| Type | To |
|---|---|
| `' word 15 when-pin-falls` | run `word` each time that GP15 goes from high to low |
| `' word 15 when-pin-rises` | run `word` each time that GP15 goes from low to high |
| `15 ignore-pin` | stop doing either |
| `15 forget-changes` | ignore any change that has not been dealt with yet |

Each pin has one word, for falling or for rising. Use `pin-input` or `pin-output` first. The word must follow the [same rules](timer.md#what-the-word-can-do) as one that the timer runs. If it makes a mistake, Forth shows the message and returns to the prompt, but the pin keeps its word.

## Pins to leave alone

- **GP0 and GP1** are the serial port. If you use a serial cable and change them, Forth cannot hear you, and you have to [load it](load-the-board.md) again. If you only use USB, avoid them anyway, because Forth sends everything there too.
- **GP23, GP24 and GP29** are used by the Pico 2 itself, for its power supply.
- **Never connect more than 3.3 volts to a pin.** The 5 volts on the VBUS pin can damage the chip.
- Do not join an output pin directly to another output, to 3.3 volts or to ground. An LED of your own needs a resistor, such as 330 ohms.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
