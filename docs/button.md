# Tutorial: a button that interrupts

In this tutorial, a button changes the Pico 2's LED, whatever else Forth is doing. You need a push button and two wires. Do the [blink tutorial](blink.md) first.

## 1. Connect the button

Connect one side of the button to GP15, which is pin 20, and the other side to GND, which is pin 18. Pin numbers are the places around the edge of the board. The [Pico 2 datasheet](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf) has a drawing.

You need no other parts. `pin-input` makes the pin high, and pressing the button makes it low:

```text
15 constant button ok
button pin-input ok
```

Type `button pin-read .` and Forth answers `-1`. Hold the button down and type it again, and the answer is `0`.

## 2. Run a word when it is pressed

Start by counting:

```text
variable presses ok
: count-press 1 presses +! ; ok
' count-press button when-pin-falls ok
```

Press the button five times, slowly. Then type `presses @ .` to see the count. It may well be more than 5.

## 3. Wait for it to stop bouncing

The two pieces of metal in a button bounce when they meet, and again when they part. So the pin can change many times in a few milliseconds. This word waits for that to end, and only counts if the button is still down:

```text
: is-pressed 10 ms button pin-read 0= button forget-changes ; ok
: count-press is-pressed if 1 presses +! then ; ok
0 presses ! ok
' count-press button when-pin-falls ok
```

`forget-changes` ignores the bounces that came during the wait. Press the button five more times, and `presses @ .` should give 5.

## 4. Change the LED

```text
25 constant led ok
led pin-output ok
: change-led is-pressed if led pin-toggle then ; ok
' change-led button when-pin-falls ok
```

Now each press turns the LED on or off. It works while you type, and while a program runs:

```text
: slow 10000 ms ; ok
```

Type `slow`, and press the button during the ten seconds that it takes.

To stop, type `button ignore-pin`.

## What next?

- [Use the Pico's pins](pins.md) lists all the words for pins.
- [Run a word at regular intervals](timer.md) uses the timer in the same way. Its rules about what a word can do are true here too.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
