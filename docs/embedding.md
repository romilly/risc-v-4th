# Put Forth in your own web page

You can put a piece of Forth in a lesson, for your readers to change and run on their own boards.

Your readers need Forth [running on a board](load-the-board.md), and Chrome or Edge, or a recent Firefox, on a computer. There is nothing to install.

## Add it to a page

Copy the `.js` files from [docs/web](https://github.com/romilly/risc-v-4th/tree/main/docs/web) into a folder next to your page. Then load the script, and put your Forth in a `<risc-v-4th>` element:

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

- **Run** types the code at the board, one line at a time, with an empty stack to begin with. It stops at the first mistake, and selects that line.
- **Stop** presses Ctrl-C.
- **Start again** puts back your code. It does not make the board forget anything.
- The prompt under the code is for trying things. The stack and all the words are still there after the code has run.

All the elements on a page share one connection.

## Give a step the words that it needs

Forth remembers words from one step to the next, but a reader may miss a step or unplug the board. Put any earlier words that the code uses in `needs`. They are loaded each time, before the code, and are not shown:

```html
<risc-v-4th needs=": squared dup * ;">
3 squared 4 squared + .
</risc-v-4th>
```

## Make the Forth in a Markdown page runnable

The [Two Minute Tutorial](two-minute-tutorial.md) is an ordinary page of Markdown, on GitHub Pages. This line at the end of it turns each block of code that is marked `forth` into an element:

```html
<script type="module" src="web/runnable.js"></script>
```

Each element needs the definitions in the blocks before it, so you do not have to list them. A definition must begin at the start of a line, and end with ` ;` at the end of one. Where the script cannot run, such as on GitHub itself, your readers see the code as usual.

## Use it from JavaScript

| Name | What it does |
|---|---|
| `element.value` | gets or sets the code |
| `element.needs` | gets or sets the words that it needs |
| `element.run()` | runs the code, and connects first if necessary |
| `element.stop()` | stops the program that is running |
| `element.connection` | a `Connection`, from `connection.js`. To use one of your own, set this before you add the element to the page |
| `done` event | comes after each run. `event.detail.problem` is the mistake, or `null` |

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
