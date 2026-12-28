# Tutorial: a button that interrupts

In this tutorial, a button changes the Pico's LED, whatever else Forth is doing. Do the [blink tutorial](blink.md) first.

If there are no **Run** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/button).

## 1. Connect the button

The simulated Pico has a button on pin GP15, so there is nothing to connect. To use your own Pico, [connect a real one](#connect-a-real-button) first.

`pin-input` makes the pin high, and pressing the button makes it low:

```forth
15 constant button
button pin-input
```

The simulated button appears above the prompt. Type `button pin-read .` at the prompt, and Forth answers `-1 ok`, because the pin is high. While you hold the button down, the answer would be `0 ok`. This waits for you to press it:

```forth
: wait-for-button begin button pin-read while repeat ;
wait-for-button
```

Forth says `ok` when you do.

## 2. Run a word when it is pressed

Start by counting. `variable` makes a place to keep a number, and `+!` adds to it:

```forth
variable presses
: count-press 1 presses +! ;
' count-press button when-pin-falls
```

Now Forth runs `count-press` each time that the pin goes from high to low. Press the button five times, slowly. Then type `presses @ .` at the prompt to see the count. It is probably more than 5!

## 3. Wait for it to stop bouncing

The two pieces of metal in a button bounce when they meet, and again when they part. So the pin can change many times in a few milliseconds. The simulated button does the same. This word waits for that to end, and only counts if the button is still down:

```forth
: is-pressed 10 ms button pin-read 0= button forget-changes ;
: count-press is-pressed if 1 presses +! then ;
0 presses !
' count-press button when-pin-falls
```

`forget-changes` ignores the bounces that came during the wait. Press the button five more times, and `presses @ .` should give `5 ok`.

## 4. Change the LED

```forth
25 constant led
led pin-output
: change-led is-pressed if led pin-toggle then ;
' change-led button when-pin-falls
```

Now each press turns the LED on or off. It works while you type, and while a program runs:

```forth
: slow 10000 ms ;
```

Type `slow` at the prompt, and press the button during the ten seconds that it takes.

To stop, type `button ignore-pin`.

## Connect a real button

You need a Pico 2 with [Forth on it](load-the-board.md), a push button and two wires. Connect one side of the button to GP15, which is pin 20, and the other side to GND, which is pin 18. Pin numbers are the places around the edge of the board. The [Pico 2 datasheet](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf) has a drawing. You need no other parts.

Then click **Use my own Pico** under any example.

## What next?

- [Use the Pico's pins](pins.md) lists all the words for pins.
- [Run a word at regular intervals](timer.md) uses the timer in the same way. Its rules about what a word can do are true here too.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
