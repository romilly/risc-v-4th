# Talk to an I2C device

Many sensors and small displays use I2C. It needs only two wires for data, and several devices can share them. This page finds a device and reads a number from it, with a BME680 sensor as the example. It measures temperature, humidity, pressure and gas.

You need a Pico 2 or a Pico Plus 2 W with [Forth on it](load-the-board.md), an I2C device that works at 3.3 volts, and a way to connect it: a breadboard and four jump wires, or a Qw/ST cable for a Pico Plus 2 W. The simulated Pico has no I2C.

## 1. Connect the device

Unplug the Pico first.

**On a Pico Plus 2 W,** if your device has a Qw/ST socket, join it to the one on the Pico. The cable is also sold as Qwiic or STEMMA QT. The Pico has two small sockets, so use the one marked `QW/ST`, not `DEBUG`.

**On a Pico 2,** or for a device with pins, use four wires:

| Device | Pico | Usual Qw/ST colour |
|---|---|---|
| SDA, or SDI (data) | pin 6 (GP4) | blue |
| SCL, or SCK (clock) | pin 7 (GP5) | yellow |
| GND | pin 8 (GND) | black |
| 3V3, or VIN | pin 36 (3V3 OUT) | red |

- With the USB socket at the top, pin 1 is at the top left and pin 40 is at the top right. The numbers go down the left side, and up the right. Count the holes in the breadboard: it is easy to be one out.
- Do not use pin 40 for power, because it carries 5 volts.
- This needs version 0.2.12 of Forth, or later. Older ones used GP4 and GP5 for the serial port.

## 2. Load the I2C words

Download [i2c.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/i2c.fs). Plug in the Pico, open [Forth in your browser](https://romilly.github.io/risc-v-4th/web/), and click **Connect**. Then click **Load a file** and choose `i2c.fs`.

The words are lost when you unplug the Pico, so load the file again after that.

## 3. Find the device

Each device has an address. They are usually given in hexadecimal, so change to that first:

```forth
i2c-start-up
hex i2c-scan
```

Forth lists the address of each device that answers. A BME680 is at `76` or `77`:

```text
76 ok
```

## 4. Read and write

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
| `i2c-scan` ( -- ) | shows the address of each device that answers |
| `i2c-answers?` ( device -- flag ) | says whether one device answers |
| `i2c@` ( register device -- byte ) | reads a register |
| `i2c!` ( byte register device -- ) | writes to a register |

## If it does not work

| You see | Try |
|---|---|
| only `ok` after the scan | nothing answered. Test the wiring, as below |
| `no device answered` | use the address that the scan showed |
| `I2C is stuck: check the wires` | check the power and GND, then type `i2c-start-up` again |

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

## How it works

The chip has a part that deals with I2C, so Forth only tells it what to send, and waits. [i2c.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/i2c.fs) is short, and has comments that explain each step.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
