# Talk to an I2C device

Many sensors and small displays use I2C. It needs only two wires for data, and several devices can share them. This page finds a device and reads a number from it, with a BME680 sensor as the example. It measures temperature, humidity, pressure and gas.

You need a Pico 2, a Pico Plus 2 W or a Pimoroni Explorer with [Forth on it](load-the-board.md), an I2C device that works at 3.3 volts, and a way to connect it: a breadboard and four jump wires, or a Qw/ST cable for one of Pimoroni's boards. The simulated Pico has no I2C.

## 1. Connect the device

Unplug the Pico first.

**On a Pico Plus 2 W,** if your device has a Qw/ST socket, join it to the one on the Pico. The cable is also sold as Qwiic or STEMMA QT. The Pico has two small sockets, so use the one marked `QW/ST`, not `DEBUG`.

**On a Pimoroni Explorer,** use either of its Qw/ST sockets. They are on other pins, so type `20 i2c-pins` before anything else on this page. This needs version 0.2.23 of Forth, or later.

**On a Pico 2,** or for a device with pins, use four wires:

| Device | Pico | Usual Qw/ST colour |
|---|---|---|
| SDA, or SDI (data) | pin 6 (GP4) | blue |
| SCL, or SCK (clock) | pin 7 (GP5) | yellow |
| GND | pin 8 (GND) | black |
| 3V3, or VIN | pin 36 (3V3 OUT) | red |

- With the USB socket at the top, pin 1 is at the top left and pin 40 is at the top right. The numbers go down the left side, and up the right. Count the holes in the breadboard: it is easy to be one out.
- Do not use pin 40 for power, because it carries 5 volts.
- This needs version 0.2.13 of Forth, or later. If `i2c-start-up` gives `i2c-start-up ?`, [load Forth](load-the-board.md) again.

## 2. Find the device

Plug in the Pico, open [Forth in your browser](https://romilly.github.io/risc-v-4th/web/), and click **Connect**.

Each device has an address. They are usually given in hexadecimal, so change to that first:

```forth
i2c-start-up
hex i2c-scan
```

Forth lists the address of each device that answers. A BME680 is at `76` or `77`:

```text
76 ok
```

## 3. Read and write

Most devices have numbered registers, with one byte in each. The device's data sheet says what they are for. Register D0 of a BME680 always holds 61, so it is a good one to try:

```forth
d0 76 i2c@ .
```

```text
61 ok
```

Register 72 holds a setting, so you can change it. This writes 1 there, and reads it back:

```forth
1 72 76 i2c!
72 76 i2c@ .
```

```text
1 ok
```

Forth keeps using hexadecimal until you type `decimal`.

| Word | What it does |
|---|---|
| `i2c-start-up` ( -- ) | gets the two pins ready. Use it first |
| `i2c-pins` ( pin -- ) | [chooses other pins](#use-other-pins). Use it before `i2c-start-up` |
| `i2c-scan` ( -- ) | shows the address of each device that answers |
| `i2c-answers?` ( device -- flag ) | says whether one device answers |
| `i2c@` ( register device -- byte ) | reads a register |
| `i2c!` ( byte register device -- ) | writes to a register |
| `i2c-read` ( address length device -- ) | reads several bytes, and puts them in memory at `address` |
| `i2c-write` ( address length device -- ) | writes several bytes from memory |

## 4. Read or write several bytes

Sensors often give a reading in two or three bytes, which must be read together. First make some space for them with `create` and `allot`. This reads three registers of a BME680, starting at D0:

```forth
create numbers 3 allot
d0 numbers c!
numbers 1 76 i2c-write
numbers 3 76 i2c-read
numbers c@ .
```

```text
61 ok
```

`c!` puts D0 in the first byte, and `i2c-write` sends it, to say which register to start from. Then `i2c-read` fetches three bytes. `numbers c@` is the first, `numbers 1 + c@` is the second, and so on.

Some devices have no registers. You write a command to them, and read the answer. These two words can do that too.

## Try an EEPROM

An EEPROM is a chip that keeps bytes when the power is off. Its name is usually something like 24C02 or 24C256, and its address is usually `50`. Download [eeprom.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/eeprom.fs), and use **Load a file** to load it. Then type:

```forth
i2c-start-up
eeprom-start
eeprom-test
```

`eeprom-start` finds out which kind of chip you have. `eeprom-test` changes the first 8 bytes, and then puts the old ones back:

```text
It holds 0 0 0 0 0 0 255 255
It changed to 255 255 255 255 255 255 0 0
Writing works, and the old bytes are back. ok
```

If the chip holds something important, do not unplug it during the test.

## Try a small keyboard

The M5Stack [CardKB](https://docs.m5stack.com/en/unit/cardkb) is a keyboard the size of a bank card. Its address is `5F`. Download [cardkb.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/cardkb.fs), and use **Load a file** to load it. Then type:

```forth
card-on
```

Now you can type at Forth on the small keyboard, such as `2 3 + .` and then Enter. The PC still works too, and shows what you type. The Esc key stops a program, as Ctrl-C does. Type `card-off` to turn the keyboard off.

It uses `every` to look for a key 50 times a second, so your own program cannot use `every` at the same time.

## Try a small display

Seeed's [Grove OLED Display 1.12"](https://wiki.seeedstudio.com/Grove-OLED_Display_1.12inch/), version 2, has 128 by 128 pixels. That is enough for 16 lines of 21 small characters. Its address is `3C`. Connect it to 3.3 volts, and not to 5 volts, because it would put 5 volts on the I2C wires too. Load [screen-text.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/screen-text.fs), which has the shapes of the letters, and then [oled.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/oled.fs). Then type:

```forth
oled-start
oled-test
```

It shows every character. To show some text of your own:

```forth
: hello oled-clear s" Hello from Forth" oled-type ;
hello
```

`oled-on` shows everything that Forth shows, and `oled-off` ends that.

With the keyboard as well, you have a small computer that runs Forth. Load `cardkb.fs`, `screen-text.fs`, `oled.fs`, and then [computer.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/computer.fs). Then type `computer`.

## If it does not work

| You see | Try |
|---|---|
| only `ok` after the scan | nothing answered. Test the wiring, as below |
| `no device answered` | use the address that the scan showed |
| `I2C is stuck: check the wires` | something is holding a wire low. Check the power and GND, then connect one device at a time, as below |

If you have several devices, find the one that causes the trouble:

1. Unplug the USB cable each time, before you change anything.
2. Connect one device by itself. Then type `i2c-start-up` and `i2c-scan`.
3. If it fails, try another socket and another cable before you blame the device. One bad socket on a hub can stop everything that is connected to it.
4. Add the others one at a time, with a scan after each.

To test the wiring, type:

```forth
4 pulled-high? . 5 pulled-high? .
```

| You see | It means |
|---|---|
| `-1 -1` | the device has power, and both wires reach the Pico. SDA and SCL may be the wrong way round |
| `0 0` | neither wire reaches the Pico, or the device has no power |
| `0 -1` | the wire to pin 6 (GP4) is in the wrong place, or loose |
| `-1 0` | the wire to pin 7 (GP5) is in the wrong place, or loose |

This relies on resistors that most I2C boards have. If yours has none, you will see `0 0` even when the wires are right. Type `i2c-start-up` again after this test.

## Use other pins

You can choose the pin for SDA, and SCL is always the next one. SDA can be 0, 4, 8, 12, 16, 20, 24 or 28, in decimal. This uses GP20 and GP21:

```forth
decimal
20 i2c-pins
i2c-start-up
```

- Do not choose 0, because GP0 and GP1 are the serial port.
- Only one pair of pins works at a time. Forth goes back to GP4 and GP5 when the board starts.
- To test the wiring, use the numbers of your own pins with `pulled-high?`.
- This needs version 0.2.23 of Forth, or later.

## How it works

The chip has a part that deals with I2C, so Forth only tells it what to send, and waits. [i2c_pico.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/forth/i2c_pico.fs) is short, and has comments that explain each step.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
