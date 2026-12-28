# Load Forth onto the board

You need:

- a Raspberry Pi Pico 2 with header pins. A [Pico Plus 2 W](#using-a-pico-plus-2-w) also works.
- a USB cable for it that carries data. Some cables only carry power.
- a **3.3 V** FTDI serial cable, such as the TTL-232R-3V3, or a [Raspberry Pi Debug Probe](#using-a-debug-probe)
- three jump wires, to join an FTDI cable to the pins
- a desktop or laptop computer with Chrome or Edge, or a recent Firefox

There is nothing to install. We have only tried this on Linux.

## 1. Download Forth

Download **[forth.uf2](downloads/forth.uf2)**. It runs until you unplug the board, and does not change what is stored there.

There is also a file that [stays on the board](#keep-forth-on-the-board). If you would rather build the files, see [For developers](developers.md#make-the-files-for-the-board).

## 2. Connect the cables

Unplug both USB cables first. Hold the board with its USB socket at the top. Pin 1 is at the top left, and the numbers go down that side.

| Pico 2 | FTDI cable |
|---|---|
| pin 6 (GP4, the board sends) | yellow (RXD) |
| pin 7 (GP5, the board receives) | orange (TXD) |
| pin 8 (GND) | black (GND) |
| | red, brown and green: **do not connect** |

The FTDI cable's red wire carries 5 V, which could damage the board. Do not push the cable's own plug onto the pins, because its wires are in a different order.

### Using a Debug Probe

The Raspberry Pi Debug Probe can take the place of the FTDI cable. It comes with a cable that has a small plug at one end and three loose wires at the other. Push the small plug firmly into the socket marked **U**, until it will go no further. Leave the socket marked **D** empty.

| Pico 2 | Debug Probe |
|---|---|
| pin 6 (GP4, the board sends) | yellow |
| pin 7 (GP5, the board receives) | orange |
| pin 8 (GND) | black |

The probe does not power the board, so each needs its own USB cable. In the steps below, plug in the probe where they say the FTDI cable.

## 3. Load Forth

1. Plug in the FTDI cable.
2. Hold down BOOTSEL on the board while you plug in its own USB cable. A disk called `RP2350` appears.
3. Copy `forth.uf2` to that disk. The disk vanishes, and Forth starts.
4. Open [Forth in your browser](https://romilly.github.io/risc-v-4th/web/), click **Connect** and choose the FTDI cable. It is usually called `FT232R` or `TTL232R`. A Debug Probe has `CMSIS-DAP` in its name.
5. Type `1 2 + .` and press Enter. Forth answers `3 ok`.

You can use a terminal program instead of the browser, such as `tio` on Linux: run `tio /dev/ttyUSB0`, or `tio /dev/ttyACM0` for a Debug Probe. Forth uses 115200 bits per second. If the terminal is open before you load Forth, you will see its name and version when it starts.

Your flash is not changed. Forth is only in the board's working memory, so load it again after you unplug the board.

## Keep Forth on the board

Flash keeps what is in it when the power is off. If Forth is there, it starts whenever the board has power, from a PC or any other USB supply.

**This replaces the program that is in the board's flash now.** Follow the same steps as before, but download and copy **[forth-flash.uf2](downloads/forth-flash.uf2)** instead. After that, just plug the board in, without holding BOOTSEL.

- The words that you define are not kept. They are only in the working memory.
- To put a newer Forth in flash, do the same again.
- You can still load `forth.uf2`. It runs until you unplug the board, and leaves the flash alone.
- Holding BOOTSEL always gives you the disk, whatever is in the flash, because that part of the chip cannot be changed.

## If nothing happens

- If no disk appears, make sure that you are holding BOOTSEL as the USB cable goes in. Then try another cable, or plug it straight into the PC instead of a hub.
- Check that no wire has come loose, and that yellow and orange are the right way round.
- Only one program can use the serial port. If the browser cannot open it, close any other one, such as `tio`.
- If the PC says that you are not authorized to mount the disk, you may be using its desktop through VNC. Mount the disk in a terminal, with `sudo mount`, or use the PC's own screen.
- If you have a Debug Probe, check that its small plug is pushed fully into the **U** socket. It is easy to stop too soon.
- Test the FTDI cable or the Debug Probe on its own. Take its wires off the board, join orange to yellow, and type in a terminal program. The characters should appear.
- On Linux, if nothing can open the port, you may need to join the `dialout` group: run `sudo usermod -aG dialout $USER`, then log out and in again.

## Using a Pico Plus 2 W

Pimoroni's Pico Plus 2 W runs the same files. If you solder header pins to it, connect it just like a Pico 2. Without them, you can use its 4-pin Qw/ST socket. You need a Qw/ST cable with **4 wires** and loose ends, which is also sold as Qwiic or STEMMA QT. A 3-wire debug cable will not do. Check the colours of your cable, because they can vary.

| Qw/ST cable | FTDI cable or Debug Probe |
|---|---|
| black (GND) | black (GND) |
| blue (GP4, the board sends) | yellow (RXD) |
| yellow (GP5, the board receives) | orange (TXD) |
| red (3.3 V): **do not connect** | an FTDI cable's red, brown and green: **do not connect** |

The two yellow wires do not go together.

Next, try the [Two Minute Tutorial](two-minute-tutorial.md). When you have words that you want to keep, [load them from a file](demos.md#load-a-file).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
