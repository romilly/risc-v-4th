# Put Forth in your own web page

You can put a piece of Forth in a lesson, for your readers to change and run. The [Two Minute Tutorial](two-minute-tutorial.md) shows what it looks like.

It runs on a simulated Pico, inside the browser, so your readers need nothing else. If they have Forth [running on a real one](load-the-board.md), they can click **Use my own Pico**. That needs Chrome, Edge or a recent Firefox, on a computer.

The simulated Pico runs exactly the same Forth. It has an LED on pin 25 and a button on pin 15, which appear when the code uses those pins. Nothing is connected to its other pins.

## Add it to a page

Copy the `.js` files and `kernel.bin` from [docs/web](https://github.com/romilly/risc-v-4th/tree/main/docs/web) into a folder next to your page. Then load the script, and put your Forth in a `<risc-v-4th>` element:

```html
<script type="module" src="web/risc-v-4th.js"></script>

<risc-v-4th>
: squared dup * ;
7 squared .
</risc-v-4th>
```

In HTML, write `<` as `&lt;` and `&` as `&amp;`.

Browsers only allow this on pages whose address begins with `https://` or `http://localhost`. To try a page on your own computer, run `python3 -m http.server` in its folder, and open `http://localhost:8000/`.

## What your readers can do

- **Run** types the code at Forth, one line at a time, with an empty stack to begin with. It stops at the first mistake, and selects that line.
- **Stop** presses Ctrl-C.
- **Start again** puts back your code. It does not make Forth forget anything.
- The prompt under the code is for trying things. The stack and all the words are still there after the code has run.

If a program prints lines of numbers with commas between them, a [chart](plot.md) of them appears under the prompt.

All the elements on a page use the same board.

## Give a step the words that it needs

Forth remembers words from one step to the next, but a reader may miss a step, or change to another board. Put any earlier words that the code uses in `needs`. They are loaded each time, before the code, and are not shown:

```html
<risc-v-4th needs=": squared dup * ;">
3 squared 4 squared + .
</risc-v-4th>
```

## Say how new their Forth must be

Your readers may have loaded Forth onto their Pico a long time ago, and it may not have all the words that you use. Put the oldest version that will do in `oldest`:

```html
<risc-v-4th oldest="0.2.24">
6 random .
</risc-v-4th>
```

If a reader's own Pico has an older one, the page tells them, with a link to [the instructions for loading it](load-the-board.md). The simulated Pico always has the version that came with your copy.

## Make the Forth in a Markdown page runnable

The [Two Minute Tutorial](two-minute-tutorial.md) is an ordinary page of Markdown, on GitHub Pages. This line at the end of it turns each block of code that is marked `forth` into an element:

```html
<script type="module" src="web/runnable.js"></script>
```

Each element needs the definitions in the blocks before it, so you do not have to list them. These are the words made with `:`, `code`, `constant`, `variable` and `create`, and any lines that set up a pin with `pin-output` or `pin-input`. Each must begin at the start of a line, with nothing after it on its last line. Where the script cannot run, such as on GitHub itself, your readers see the code as usual.

## Let your readers watch some Forth run

`<forth-animator>` runs some Forth one word at a time, and shows the stacks. [Watch Forth run](watch-forth.md) has some of them. It always uses a simulated Pico, and each one has its own. The LED and the button appear when the code uses their pins. A click presses the button, and another lets go, so that your readers can step through the code while it is down.

```html
<script type="module" src="web/forth-animator.js"></script>

<forth-animator needs=": double dup + ;">
: quad double double ;
4 quad .
</forth-animator>
```

It shows the last line running. The lines before it are loaded first, after any words in `needs`. In JavaScript, it has `value`, `needs`, `step()`, `play()`, `pause()` and `reset()`.

## Use it from JavaScript

These are for `<risc-v-4th>`:

| Name | What it does |
|---|---|
| `element.value` | gets or sets the code |
| `element.needs` | gets or sets the words that it needs |
| `element.oldest` | gets or sets the oldest version of Forth that will do |
| `element.run()` | runs the code |
| `element.stop()` | stops the program that is running |
| `element.boards` | the `Boards`, from `boards.js`, that it can use. To use your own, set this before you add the element to the page |
| `done` event | comes after each run. `event.detail.problem` is the mistake, or `null` |

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
