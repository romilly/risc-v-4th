# Blink the LED

A Pico 2 has a small green LED, which your programs can turn on and off. So does the simulated Pico on this page. Its LED appears above the prompt when you run the first example.

If there are no **Run** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/blink).

## Turn it on and off

The processor controls the LED with a pin called GP25. `constant` gives that number a name, and `pin-output` says that the pin is an output:

```forth
25 constant led
led pin-output
```

Now turn the LED on:

```forth
led pin-high
```

And turn it off again:

```forth
led pin-low
```

`pin-high` puts 3.3 volts on the pin, and `pin-low` puts 0 volts on it.

## Make it blink

`ms` waits for a number of milliseconds. There are 1000 of them in a second. This word turns the LED on and off once:

```forth
: blink led pin-high 200 ms led pin-low 200 ms ;
blink
```

This one takes a number from the stack, and blinks that many times:

```forth
: blinks 0 do blink loop ;
5 blinks
```

That takes 2 seconds. Forth does not say `ok` until the blinking has finished. If you ask for 1000 blinks, click **Stop** when you have seen enough.

Try making the LED blink faster, or give it a pattern of long and short blinks.

## Use a real LED

If you have a Pico 2 with [Forth on it](load-the-board.md), click **Use my own Pico** under any example, and run it again. The LED is on the top of the board. With the USB socket at the top, it is just below the socket's left corner, above the BOOTSEL button. It is tiny, and has `LED` printed beside it.

This will not work on a Pico Plus 2 W, because its LED is not connected to one of the processor's own pins.

## Where to go next

- [Load these words from a file](demos.md#load-a-file) onto your own Pico. They are in [blink.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/blink.fs).
- [Use the Pico's pins](pins.md) lists the other words for pins, and shows how to read a button.
- To see how `pin-high` works, type `see pin-high`, or read [pins_pico.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/forth/pins_pico.fs).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
