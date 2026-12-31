# Use a Pimoroni Explorer

The [Pimoroni Explorer](https://shop.pimoroni.com/products/explorer) has a colour display and six buttons, so you can write games on it with nothing to connect. This page shows you how to draw, use the buttons, and play tic-tac-toe against the board.

[All the documentation](index.md) · [View the project on GitHub](https://github.com/romilly/risc-v-4th)

![Tic-tac-toe on the display. X and O have each played twice, and the chosen square is blue](images/explorer-game.png)

## 1. Load Forth

1. Download **[forth.uf2](downloads/forth.uf2)**. You need version 0.2.23 or later.
2. Connect the Explorer to your computer with a USB cable.
3. Hold down BOOT on the back of the board, and press RESET, which is next to it. A disk called `RP2350` appears.
4. Copy `forth.uf2` to that disk. The disk vanishes, and Forth starts.
5. Open [Forth in your browser](https://romilly.github.io/risc-v-4th/web/), click **Connect** and choose `risc-v-4th`.

The Explorer comes with MicroPython. `forth.uf2` leaves it alone, so it is back when you press RESET or unplug the board. Two things do change it:

- `forth-flash.uf2` replaces MicroPython.
- Keeping your words in [blocks](demos.md#keep-your-words-on-the-board) writes over the place where MicroPython has its files.

If you do either, Pimoroni explains [how to put MicroPython back](https://github.com/pimoroni/explorer#readme).

## 2. Turn on the display

Download [explorer-display.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/explorer-display.fs), click **Load a file** and choose it. Then type:

```forth
lcd-start
lcd-test
```

The screen turns red, green, blue and then white.

## 3. Draw rectangles

The display has 320 columns of pixels and 240 rows. Both count from 0, at the top left. This makes the screen black, then draws an orange rectangle:

```forth
0 0 0 lcd-fill
255 128 0 lcd-colour 100 60 50 20 lcd-rectangle
```

The first three numbers are the amounts of red, green and blue, from 0 to 255. The next four say where the rectangle is: 100 pixels from the left and 60 from the top, 50 wide and 20 tall. It must fit on the screen.

## 4. Show some text

Load [screen-text.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/screen-text.fs), which has the shapes of the letters, and then [explorer-text.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/explorer-text.fs). This shows a word in large yellow letters, 40 pixels from the left and 100 from the top:

```forth
4 lcd-size !
255 255 0 lcd-colour lcd-ink !
: greet s" Hello" 40 100 lcd-text ;
greet
```

In size 1, a letter is 6 pixels wide and 8 tall. In size 4 it is four times as large, so 13 letters fit across the screen. Text must fit too, because it does not start new lines.

## 5. Read a button

A button connects its pin to ground while you hold it down, so the pin is then low. This reads button A:

```forth
16 pin-input
16 pin-read .
```

The answer is `-1 ok`. Hold the button down and type the second line again, and it is `0`.

| Button | A | B | C | X | Y | Z |
|---|---|---|---|---|---|---|
| Pin | 16 | 15 | 14 | 17 | 18 | 19 |

[A button that interrupts](button.md) shows how to run a word whenever someone presses a button. Its button is on pin 15, which is button B here.

## 6. Play a game

Load [tic-tac-toe.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/tic-tac-toe.fs), which has the rules, then [qwst-pad.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/qwst-pad.fs), and then [explorer-game.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/explorer-game.fs). Type `one-player explorer-game` to play against the board, or `two-players explorer-game` to play against a friend.

A and B move left and right, X and Y move up and down, and C plays in the chosen square. Z starts a new game. You are X, and you go first. The board can be beaten!

Click **Stop** to go back to the prompt.

You can also play with a [Qw/ST Pad](https://shop.pimoroni.com/products/qwst-pad), Pimoroni's small game controller. Connect it to either Qw/ST socket while the board is unplugged. Its arrows move, A plays and + starts a new game. The game looks for the pad when it starts, and the Explorer's own buttons still work.

## Connect a sensor

The two Qw/ST sockets are for sensors and other I2C devices. Unplug the board, connect the device with a Qw/ST cable, and load Forth again. Then type:

```forth
20 i2c-pins
i2c-start-up
hex i2c-scan decimal
```

Forth lists the address of each device that answers, in hexadecimal. The sockets are on GP20 and GP21, and the first line chooses those. This needs version 0.2.23 of Forth, or later. [Talk to an I2C device](i2c.md) shows you what to do next.

## See how much faster machine code is

Load [timing.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/timing.fs). `how-long` runs a word, and says how long it took. There are two words that fill the screen, so time them both:

```forth
255 0 0 ' lcd-fill-slowly how-long
0 0 255 ' lcd-fill how-long
```

This is what we measured:

| Word | How it sends the pixels | Time |
|---|---|---|
| `lcd-fill-slowly` | in Forth | 538 milliseconds |
| `lcd-fill` | in machine code | 11 milliseconds |

That is 47 times faster. Both are in `explorer-display.fs`, so you can compare them. Only the loop that sends the pixels is in machine code, because nearly all the time was spent there. [Write some machine code](machine-code.md) shows you how to begin.

You can time your own words, on any board. Put what the word needs first, then `'` and its name. It works for anything that takes less than 28 seconds.

## If you use the forth command

The [forth command](terminal.md) can load all of these files at once:

```text
> include examples/explorer-all.fs
```

## What does not work yet

- [Pin words](pins.md) such as `pin-high` only reach GP31. The display's words use the later pins in another way.
- There are no words for the speaker or the servos.

## The words

| Word | What it does |
|---|---|
| `lcd-start ( -- )` | Starts the display, and makes it black |
| `lcd-colour ( red green blue -- colour )` | Makes a colour. Each number is from 0 to 255 |
| `lcd-fill ( red green blue -- )` | Fills the screen |
| `lcd-rectangle ( colour left top width height -- )` | Fills a rectangle |
| `lcd-text ( address length left top -- )` | Shows some text |
| `lcd-letter ( char left top -- )` | Shows one letter |
| `lcd-size`, `lcd-ink`, `lcd-paper` | Variables: the size of letters, their colour, and the colour behind them |
| `pad-here? ( -- flag )` | Is there a Qw/ST Pad? Type `20 i2c-pins i2c-start-up` before this |
| `pad-buttons ( -- buttons )` | Which of the pad's buttons are down. Each one has a bit |
| `how-long ( word -- )` | Runs a word, and says how long it took |
