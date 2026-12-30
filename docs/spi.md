# Connect SPI devices

SPI is a fast way to connect devices such as displays, memory cards and chips that add more pins. This page is for a Pico 2 or a Pico Plus 2 W, with version 0.2.20 of Forth or later.

[All the documentation](index.md) · [View the project on GitHub](https://github.com/romilly/risc-v-4th)

SPI uses three wires that devices can share, and one more for each device, which selects it.

| Pico | Physical pin | What it does | Names on a device |
|---|---|---|---|
| GP10 | 14 | the clock | SCK, CLK |
| GP11 | 15 | what the Pico sends | SI, SDI, MOSI, DIN |
| GP8 | 11 | what the Pico hears | SO, SDO, MISO, DO |
| any other | | selects the device | CS, SS |

Use devices that work at 3.3 volts, and unplug the board while you change the wires.

## Test it with no device

The chip can listen to itself. Type:

```forth
spi-start-up
3 spi-control !
5 spi-transfer .
```

It sends 5, and hears it again, so the answer is `5 ok`. Type `spi-start-up` to go back to normal.

## Add 16 pins

The MCP23S17 is a chip with 16 pins that a Pico can control. Load [port-expander.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/port-expander.fs), which begins with a list of the connections. Then type:

```forth
expander-start
expander-test
```

If all is well, it says `The expander works.` If not, it says what it sent, and what came back. If that is always 255 or 0, check the wires and the power.

To light an LED, connect a resistor of about 330 ohms and an LED from GPA0, pin 21, to ground. Then make that pin an output, and high:

```forth
254 expander-inputs expander!
1 expander-pins expander!
```

## Try a colour display

Load [tft.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/tft.fs), which is for a 3.5 inch display with an ILI9488 chip. It begins with a list of the connections. Then type:

```forth
tft-start
tft-test
```

The screen turns red, green, blue and then white.

To show text, load [screen-text.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/screen-text.fs) and then [tft-text.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/tft-text.fs) as well. Then type:

```forth
tft-on
words
```

The display shows everything that Forth shows, in 20 lines of 40 characters, until you type `tft-off`. If a word does not fit at the end of a line, it goes on the next one. Three words change the size, and clear the screen:

| Word | Lines | Characters in a line |
|---|---|---|
| `large-letters` | 20 | 40 |
| `medium-letters` | 20 | 68, so a line of a [block](demos.md#keep-your-words-on-the-board) fits |
| `small-letters` | 40 | 80 |

To choose colours, type `red white tft-colours`, for example. The first is for the letters.

`tft-on` uses `every`, so your own program cannot use `every` at the same time. Drawing also holds up characters that arrive. That does not matter over USB, but over a serial cable some may be lost if you paste text or load a file, so type `tft-off` first.

### Start with the display on

You can keep the display's words on the board, in [blocks](demos.md#keep-your-words-on-the-board). Then you do not need to load the files each time. This needs version 0.2.21 of Forth or later.

1. Turn the power off and on, connect, and load [tft-blocks.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/tft-blocks.fs). It puts the words in blocks from 10 onwards, and says which it used. If you have put something else in one of them, it changes nothing.
2. Type `10 load tft-on`. The display comes on.
3. To make that happen whenever the power comes on, make these the first two lines of block 1:

   ```
   \ start-up: use the display
   10 load tft-on
   ```

### Add a keyboard

With a CardKB, a small [keyboard that uses I2C](i2c.md#try-a-small-keyboard), you have a computer that runs Forth without a PC. Its words are in the same blocks. Connect the keyboard, and use `tft-computer` instead of `tft-on`:

```
\ start-up: a small computer
10 load tft-computer .version
```

You can still type on the PC as well. Esc on the small keyboard stops a program, and `tft-off` turns off the display and the keyboard.

### Edit blocks without a PC

With the display and the keyboard working, type the number of a block and `edit`:

```
2 edit
```

The whole block appears, in medium letters.

| Key | What it does |
|---|---|
| Arrows | Move the cursor |
| Letters and other characters | Go in front of the cursor, and push the rest of the line along |
| Backspace | Rubs out the character before the cursor |
| Enter | Goes to the start of the next line |
| Esc | Leaves. If you changed anything, it asks whether to keep the changes |

Then type `2 load` to try what you wrote. Do not edit blocks 10 to 37 if they hold the display's own words. `1 last-block index` shows which blocks are in use.

A line has room for 63 characters. A block has 64 columns, but Forth would join a word in the last one to the first word of the next line.

If you stop the editor from the PC, with Ctrl-C or **Stop**, your changes are lost and the display stops. Type `tft-computer` on the PC to start it again.

## The words

| Word | What it does |
|---|---|
| `spi-start-up ( -- )` | Gets SPI ready, at just under 10 MHz |
| `spi-speed ( megahertz -- )` | Changes the speed. It is never more than you ask for |
| `spi-device ( pin -- )` | Gets the pin that selects a device ready. Do this once |
| `spi-begin ( pin -- )` | Selects a device, to begin a conversation |
| `spi-transfer ( byte -- byte )` | Sends a byte, and gives the one that came back |
| `spi-write ( address length -- )` | Sends several bytes, quickly |
| `spi-read ( address length -- )` | Receives several bytes |
| `spi-end ( -- )` | Ends the conversation |

These use SPI mode 0, which most devices understand.
