# Use Forth in your browser

**[Forth in your browser](https://romilly.github.io/risc-v-4th/web/)** is a page that connects to your board. You can type at Forth there, load a file, or play a **demo**: a file of Forth that types itself, with captions. It can record the demo as a video.

You need Forth [running on the board](load-the-board.md), and Chrome or Edge, or a recent Firefox, on a desktop or laptop computer. There is nothing to install.

## Connect

1. Close any other program that is connected to the board, such as `tio` or `forth`.
2. Open the page and click **Connect**. Choose `risc-v-4th` from the browser's list. If you use a [serial cable](load-the-board.md#use-a-serial-cable-instead), choose that instead.
3. Type at the prompt. **Stop** or Ctrl-C stops a program.

If you paste several lines, they run one at a time. The last one waits for you to press Enter.

## Keep your words on the board

Forth forgets your words when the power goes off, but it can keep their source text in **blocks**. A block is a page of 16 lines, with 64 characters in each. This needs version 0.2.19 of Forth or later.

1. Click **Edit blocks**. Block 1 opens beside the Forth window.
2. Type some Forth. Use the first line to say what the block is for:

   ```
   \ Squares
   : squared ( n -- n*n )  dup * ;
   5 squared .
   ```

3. Click **Save and run**. The page saves the block on the board, then types `1 load`. Forth answers `25`.

Unplug the board, plug it in again and connect. Your words have gone, but `1 load` brings them back. Your blocks also stay when you load a new version of Forth.

One block can load others. So a larger program can have a first block that only loads the rest:

```
\ My application
2 load   \ squares
3 load   \ the table
```

Keep each block short, with one idea in it. The list under the text shows the first line of each block that is not empty.

A block is really one long line. If a word ends in the last column, it joins the first word of the next line. The page warns you if that happens.

### Load a block when the power comes on

If the first line of block 1 begins with `\ start-up`, Forth loads that block whenever the board starts. This needs version 0.2.21 of Forth, or later, loaded from `forth-flash.uf2`. For example:

```
\ start-up: flash an LED on GP15
: flash 15 pin-output begin 15 pin-toggle 500 ms again ;
flash
```

That program never ends, so the page stops it when you connect, after about 3 seconds. In a terminal, press Ctrl-C. To stop it from starting next time, change the first line. Test a block with `1 load` before you mark it.

If a start-up block ever stops you from using the board, load [forth.uf2](downloads/forth.uf2) instead. It never loads a block by itself, and it does not change your blocks. Change block 1, then turn the power off and on.

### Use blocks without the page

You can use blocks without the page too:

| Type | It does this |
|---|---|
| `1 list` | shows block 1 |
| `2 put 5 squared .` | replaces line 2 of the block that was listed |
| `flush` | saves the changes |
| `1 load` | runs block 1 |
| `2 4 thru` | runs blocks 2, 3 and 4 |
| `1 last-block index` | shows the first line of each block that is not empty |

## Load a file

Write your words in a file, with any editor, and give it a name that ends in `.fs`. Click **Load a file** and choose it. To try one, download [blink.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/blink.fs).

You see anything that the file shows, but not an `ok` for each line. Loading stops at the first mistake, and shows you which line it was on. Correct the file, and load it again. Forth uses the newest word with each name.

`include` does not work on the page, so a file cannot load others.

## Play a demo

1. Click **Choose a demo**, and choose a file. To try one, download [meet-forth-demo.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/meet-forth-demo.fs), a two-minute introduction, or [blink-demo.fs](https://github.com/romilly/risc-v-4th/blob/main/examples/blink-demo.fs), which blinks the LED on a Pico 2.
2. Set the speed and the size of the text.
3. Click **Play**. The buttons disappear until the demo ends. Press Esc to end it early.

If you change the file, choose it again before you play it.

A demo stops at the first mistake, and shows you which line it was on. It does not clear Forth first, so words from earlier are still there.

## Record a video

Tick **Record a video** before you click **Play**. The browser asks what to share: choose this tab. When the demo ends, the video is saved with your downloads, as a `.webm` file with no sound.

Make the browser's window the shape that you want for the video. For YouTube that is usually 16 wide by 9 high. You can also use your own screen recorder, and leave the box empty.

## Write a demo

A demo is an ordinary file of Forth. Instructions go in comments that begin with `\ @`:

```forth
\ @say Forth can add. The numbers go on the stack first
1 2 + .
\ @pause 2

\ @say This word never ends, so Ctrl-C stops it
: forever begin again ;
\ @stop-after 3
forever

\ @say Forth tells you if it does not know a word
\ @mistake
frob
```

| Instruction | What it does |
|---|---|
| `\ @say Some text` | shows a caption, until the next one. With no text, it hides the caption |
| `\ @pause 2` | waits for 2 seconds. The speed changes this |
| `\ @stop-after 3` | presses Ctrl-C 3 seconds after the next line is typed. The speed does not change this |
| `\ @mistake` | says that the next line is meant to be a mistake, so the demo carries on |

Blank lines and other comments that begin with `\` are left out.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
