# Use the forth command

Most people do not need this command. [Forth in your browser](demos.md) does nearly the same, with nothing to install. The command is for people who have installed the project, and prefer a terminal or want files that `include` others.

`forth` runs on your PC. It gives you a prompt for the Forth on your board, and loads files of Forth from your PC. You need the project [installed](developers.md#set-up), with its `venv` active.

## Start it

| Type | To |
|---|---|
| `forth` | use the board. It finds the board's own USB cable, or else uses a [serial cable](load-the-board.md#use-a-serial-cable-instead) on `/dev/ttyUSB0` |
| `forth /dev/ttyACM0` | use another port, such as a Debug Probe's |
| `forth --qemu` | try Forth without a board |

If you have two boards, `forth` uses the first name in the list that `ls /dev/serial/by-id` shows. To use the other, give its name, as in `forth /dev/serial/by-id/usb-1209_risc-v-4th_3C4D-if00`. [Each board has its own name](load-the-board.md#if-you-have-more-than-one-board).

Close `tio` and disconnect the web page first, because only one program can use the port. The board needs version 0.2.6 of Forth, or later.

```text
$ forth --qemu
risc-v-4th 0.2.27
> 1 2 + .
3 ok
```

Use the up arrow to bring back earlier lines, and the left and right arrows to change them. You can paste several lines at once: press Enter, and Forth runs them one at a time. `bye` or Ctrl-D takes you back to the PC. Forth carries on running on the board, and keeps the words that you have defined.

## Load a file

Write your words in a file, with any editor. Then load it with `include`:

```text
> include examples/gcd.fs
examples/gcd.fs: 5 lines loaded
> 48 18 gcd .
6 ok
```

- The name is relative to the folder where you started `forth`. It cannot have spaces in it.
- A file can include others, as [explorer-all.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/explorer-all.fs) does. Their names are relative to its own folder. `include` must be on a line of its own.
- A line can have up to 256 characters.

Loading stops at the first mistake, and shows you where it is:

```text
> include gcd.fs
gcd.fs, line 4:     swap over modd
modd ?
```

Correct the file and load it again. The words from before the mistake are still there, and so are any from the last time. That does no harm, because Forth uses the newest word with each name, but they take up memory. To start again with none of them, unplug the board or load Forth again.

## While a program is running

The prompt comes back when Forth is ready for another line. Until then, any keys that you press go to the program, for words such as `key`.

Ctrl-C stops the program, and brings the prompt back. Your words are kept, but the stacks are emptied:

```text
> : forever begin again ;
ok
> forever

stopped
> 
```

At the prompt, Ctrl-C forgets the line that you are typing.

If Ctrl-C does nothing, press Ctrl-\ to end the `forth` command. The program carries on, so unplug the board to stop it. This can happen if the program has damaged Forth, or is in a [critical word](standard.md#interrupts) that never ends.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
