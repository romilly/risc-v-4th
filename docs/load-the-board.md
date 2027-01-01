# Load Forth onto the board

You need:

- a Raspberry Pi Pico 2. A Pimoroni [Pico Plus 2 W](#using-a-pico-plus-2-w) or [Explorer](explorer.md) also works.
- a USB cable for it that carries data. Some cables only carry power.
- a desktop or laptop computer with Chrome or Edge, or a recent Firefox

There is nothing to install or solder. We have only tried this on Linux.

## 1. Download Forth

Download **[forth.uf2](downloads/forth.uf2)**. It runs until you unplug the board, and does not change what is stored there.

There is also a file that [stays on the board](#keep-forth-on-the-board). If you would rather build the files, see [For developers](developers.md#make-the-files-for-the-board).

## 2. Load it

1. Unplug the board.
2. Hold down BOOTSEL on the board while you plug in its USB cable. A disk called `RP2350` appears.
3. Copy `forth.uf2` to that disk. The disk vanishes, and Forth starts.

## 3. Talk to Forth

1. Open [Forth in your browser](https://romilly.github.io/risc-v-4th/web/), click **Connect** and choose `risc-v-4th`. Four letters or digits come after the name, such as `risc-v-4th 3C4D`. Firefox on Linux may call it `pid.codes Test PID` instead. If so, choose that.
2. Type `1 2 + .` and press Enter. Forth answers `3 ok`.

Forth is only in the board's working memory, so load it again after you unplug the board.

You can use a terminal program instead of the browser. On Linux, run `tio /dev/ttyACM0`.

Next, try the [Two Minute Tutorial](two-minute-tutorial.md) on your own Pico. When you have words that you want to keep, [load them from a file](demos.md#load-a-file).

## Keep Forth on the board

Flash keeps what is in it when the power is off. If Forth is there, it starts whenever the board has power, from a PC or any other USB supply.

**This replaces the program that is in the board's flash now.** Follow the same steps as before, but download and copy **[forth-flash.uf2](downloads/forth-flash.uf2)** instead. After that, just plug the board in, without holding BOOTSEL.

- The words that you define are not kept. They are only in the working memory.
- To put a newer Forth in flash, do the same again. The [web page](web/) shows which version you have when it connects, or you can type `.version`.
- You can still load `forth.uf2`. It runs until you unplug the board, and leaves the flash alone.
- Holding BOOTSEL always gives you the disk, whatever is in the flash, because that part of the chip cannot be changed.

## If you have more than one board

Each board has its own name, such as `risc-v-4th 3C4D`. The last part comes from a number inside the chip, so it is always the same for that board. Plug in one board at a time to find out its name, and write it on a label.

This needs version 0.2.22 of Forth, or later. Before that, every board was just called `risc-v-4th`.

## If nothing happens

- If no disk appears, make sure that you are holding BOOTSEL as the USB cable goes in. Then try another cable, or plug it straight into the PC instead of a hub.
- If the browser does not offer `risc-v-4th`, load Forth again. USB needs version 0.2.13 or later, and older versions only used a serial cable.
- Only one program can use the board at a time. If the browser cannot open it, close any other one, such as `tio`.
- If the PC says that you are not authorized to mount the disk, you may be using its desktop through VNC. Mount the disk in a terminal, with `sudo mount`, or use the PC's own screen.
- On Linux, if nothing can open the port, you may need to join the `dialout` group: run `sudo usermod -aG dialout $USER`, then log out and in again.

## Using a Pico Plus 2 W

Pimoroni's Pico Plus 2 W runs the same files, and you load it just like a Pico 2. It comes without header pins, but you only need those to connect things to its pins.

Its Qw/ST socket is for [sensors and other I2C devices](i2c.md), with no soldering.

## This is experimental

Every kind of USB device has an ID. For now, Forth uses `1209:0001`, which is a shared one for testing, so another experimental device could have the same ID. We have [asked for one of our own](https://github.com/pidcodes/pidcodes.github.com/pull/1521). Please do not put this version in anything that you sell.

## Use a serial cable instead

Most people do not need this. Forth also uses two of the board's pins as a serial port, at the same time as USB. That is useful if USB does not work, or if you want to see Forth's version and any messages as it starts.

You need a board with header pins, three jump wires, and one of these:

- a **3.3 V** FTDI serial cable, such as the TTL-232R-3V3
- a Raspberry Pi Debug Probe

Unplug both USB cables before you connect the wires. Hold the board with its USB socket at the top. Pin 1 is at the top left, and the numbers go down that side.

| Pico 2 | FTDI cable | Debug Probe |
|---|---|---|
| pin 1 (GP0, the board sends) | yellow (RXD) | yellow |
| pin 2 (GP1, the board receives) | orange (TXD) | orange |
| pin 3 (GND) | black (GND) | black |

**Do not connect the FTDI cable's other wires.** The red one carries 5 V, which could damage the board. Do not push the cable's own plug onto the pins, because its wires are in a different order.

A Debug Probe comes with a cable that has a small plug at one end and three loose wires at the other. Push the small plug firmly into the socket marked **U**, until it will go no further. Leave the socket marked **D** empty.

Neither of these powers the board, so plug in its own USB cable too. Then connect to the serial cable instead of `risc-v-4th`:

| | FTDI cable | Debug Probe |
|---|---|---|
| Name in the browser | `FT232R` or `TTL232R` | has `CMSIS-DAP` in it |
| Port on Linux, for `tio` | `/dev/ttyUSB0` | often `/dev/ttyACM0` or `/dev/ttyACM1` |

Forth uses 115200 bits per second. If it does not answer:

- Check that no wire has come loose, and that yellow and orange are the right way round.
- Check that the Debug Probe's small plug is pushed fully into the **U** socket. It is easy to stop too soon.
- Test the cable or the probe on its own. Take its wires off the board, join orange to yellow, and type in a terminal program. The characters should appear.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
