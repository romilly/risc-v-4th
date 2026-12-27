# Load Forth onto the board

You need:

- a Pimoroni Pico Plus 2 W
- a **3.3 V** FTDI serial cable, such as the TTL-232R-3V3
- a Qw/ST cable with **4 wires** and loose ends. It is also sold as Qwiic or STEMMA QT. A 3-wire debug cable will not do.
- jump wires, if both cables have sockets
- a terminal program, such as `tio`
- a Linux PC with Python 3.12 or later, to make the file. Only Linux has been tried.

## 1. Make the file

On Ubuntu or Linux Mint:

```bash
sudo apt install binutils-riscv64-unknown-elf tio
git clone https://github.com/romilly/risc-v-4th.git
cd risc-v-4th
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-test.txt
pip install -e .
pytest tests/test_pico_kernel.py
```

The last command checks the kernel, and writes it to `tests/output/forth.uf2`.

## 2. Connect the cables

Unplug both USB cables first. Check the colours of your cables, because they can vary.

| Qw/ST cable | FTDI cable |
|---|---|
| black (GND) | black (GND) |
| blue (GP4, the board sends) | yellow (RXD) |
| yellow (GP5, the board receives) | orange (TXD) |
| red (3.3 V): **do not connect** | red, brown and green: **do not connect** |

The two yellow wires do not go together. The FTDI cable's red wire carries 5 V, which could damage the board.

Push the Qw/ST plug into the 4-pin socket on the board.

## 3. Load Forth

1. Plug in the FTDI cable, and run `tio /dev/ttyUSB0`.
2. Hold down BOOTSEL on the board while you plug in its own USB cable. A disk called `RP2350` appears.
3. Copy `tests/output/forth.uf2` to that disk. The disk vanishes, and Forth starts.
4. Press Enter in the terminal. Forth answers `ok`.

Your flash is not changed. Forth is only in the board's working memory, so load it again after you unplug the board.

## If nothing happens

- Check that no wire has come loose, and that blue and yellow are the right way round at the FTDI cable.
- If the PC says that you are not authorized to mount the disk, you may be using its desktop through VNC. Mount the disk in a terminal, with `sudo mount`, or use the PC's own screen.
- Test the FTDI cable on its own. Join its orange and yellow wires, and type in the terminal. The characters should appear.
- If `tio` cannot open the port, you may need to join the `dialout` group: run `sudo usermod -aG dialout $USER`, then log out and in again.

Next, try the [Two Minute Tutorial](two-minute-tutorial.md).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
