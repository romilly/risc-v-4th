# Blink the LED

You need Forth [running on a Pico 2](load-the-board.md), with a terminal connected to it. The LED is on the top of the board. With the USB socket at the top, it is just below the socket's left corner, above the BOOTSEL button. It is tiny, and has `LED` printed beside it.

This will not work on a Pico Plus 2 W, because its LED is not connected to one of the processor's own pins.

## Turn it on and off

The processor controls the LED with a pin called GP25. Give that number a name, and say that the pin is an output:

```text
25 constant led ok
led pin-output ok
```

Now turn the LED on. Find it before you turn it off again:

```text
led pin-high ok
led pin-low ok
```

`pin-high` puts 3.3 volts on the pin, and `pin-low` puts 0 volts on it.

## Make it blink

`ms` waits for a number of milliseconds. There are 1000 of them in a second. This word turns the LED on and off once:

```text
: blink led pin-high 200 ms led pin-low 200 ms ; ok
blink ok
```

This one takes a number from the stack, and blinks that many times:

```text
: blinks 0 do blink loop ; ok
20 blinks ok
```

That takes 8 seconds. Forth does not say `ok` until the blinking has finished. Nothing you type can stop it early, so do not ask for thousands.

Try making the LED blink faster, or give it a pattern of long and short blinks.

## Where to go next

- [Use the forth command](terminal.md) to load these words from a file, `examples/blink.fs`.
- [Use the Pico's pins](pins.md) lists the other words for pins, and shows how to read a button.
- To see how `pin-high` works, type `see pin-high`, or read [pins_pico.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/forth/pins_pico.fs).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
