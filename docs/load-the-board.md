# Load Forth onto the board

You need:

- a Raspberry Pi Pico 2 with header pins. A [Pico Plus 2 W](#using-a-pico-plus-2-w) also works.
- a USB cable for it that carries data. Some cables only carry power.
- a **3.3 V** FTDI serial cable, such as the TTL-232R-3V3
- three jump wires, to join the serial cable to the pins
- a terminal program, such as `tio`
- a Linux PC with Python 3.12 or later, to make the file. Only Linux has been tried.

## 1. Make the file

On Ubuntu or Linux Mint:

```bash
sudo apt install qemu-system-misc binutils-riscv64-unknown-elf tio
git clone https://github.com/romilly/risc-v-4th.git
cd risc-v-4th
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-test.txt
pip install -e .
pytest tests/test_pico_kernel.py
```

The last command builds the kernel under QEMU, and writes two files in `tests/output`. `forth.uf2` runs until you unplug the board. `forth-flash.uf2` [stays on the board](#keep-forth-on-the-board).

## 2. Connect the cables

Unplug both USB cables first. Hold the board with its USB socket at the top. Pin 1 is at the top left, and the numbers go down that side.

| Pico 2 | FTDI cable |
|---|---|
| pin 6 (GP4, the board sends) | yellow (RXD) |
| pin 7 (GP5, the board receives) | orange (TXD) |
| pin 8 (GND) | black (GND) |
| | red, brown and green: **do not connect** |

The FTDI cable's red wire carries 5 V, which could damage the board. Do not push the cable's own plug onto the pins, because its wires are in a different order.

## 3. Load Forth

1. Plug in the FTDI cable, and run `tio /dev/ttyUSB0`.
2. Hold down BOOTSEL on the board while you plug in its own USB cable. A disk called `RP2350` appears.
3. Copy `tests/output/forth.uf2` to that disk. The disk vanishes, and Forth starts.
4. Forth says its name and version, such as `risc-v-4th 0.2.11`. If you opened the terminal later than that, you will not see it. Press Enter, and Forth answers `ok`.

Your flash is not changed. Forth is only in the board's working memory, so load it again after you unplug the board.

## Keep Forth on the board

Flash keeps what is in it when the power is off. If Forth is there, it starts whenever the board has power, from a PC or any other USB supply.

**This replaces the program that is in the board's flash now.** Follow the same steps as before, but copy `tests/output/forth-flash.uf2` instead. After that, just plug the board in, without holding BOOTSEL.

- The words that you define are not kept. They are only in the working memory.
- To put a newer Forth in flash, do the same again.
- You can still load `forth.uf2`. It runs until you unplug the board, and leaves the flash alone.
- Holding BOOTSEL always gives you the disk, whatever is in the flash, because that part of the chip cannot be changed.

## If nothing happens

- If no disk appears, make sure that you are holding BOOTSEL as the USB cable goes in. Then try another cable, or plug it straight into the PC instead of a hub.
- Check that no wire has come loose, and that yellow and orange are the right way round.
- If the PC says that you are not authorized to mount the disk, you may be using its desktop through VNC. Mount the disk in a terminal, with `sudo mount`, or use the PC's own screen.
- Test the FTDI cable on its own. Join its orange and yellow wires, and type in the terminal. The characters should appear.
- If `tio` cannot open the port, you may need to join the `dialout` group: run `sudo usermod -aG dialout $USER`, then log out and in again.

## Using a Pico Plus 2 W

Pimoroni's Pico Plus 2 W runs the same file. It comes without header pins, but you can use its 4-pin Qw/ST socket. You need a Qw/ST cable with **4 wires** and loose ends, which is also sold as Qwiic or STEMMA QT. A 3-wire debug cable will not do. Check the colours of your cable, because they can vary.

| Qw/ST cable | FTDI cable |
|---|---|
| black (GND) | black (GND) |
| blue (GP4, the board sends) | yellow (RXD) |
| yellow (GP5, the board receives) | orange (TXD) |
| red (3.3 V): **do not connect** | red, brown and green: **do not connect** |

The two yellow wires do not go together.

Next, try the [Two Minute Tutorial](two-minute-tutorial.md). When you have words that you want to keep, [load them from a file](terminal.md).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
