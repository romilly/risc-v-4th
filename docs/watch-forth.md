# Watch Forth run

Forth runs a program one word at a time. On this page you can watch it, and see what each word does to the stack.

[All the documentation](index.md) · [View the project on GitHub](https://github.com/romilly/risc-v-4th)

If there are no **Step** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/watch-forth). There is nothing to install: it runs on a simulated Pico, inside the page.

## Watch a definition

This defines `square`, which multiplies a number by itself. Then it squares 7 and shows the answer. Click **Step** to begin, and again for each word. Or click **Play**, and it goes by itself:

```forth
: square dup * ;
7 square .
```

The word that runs **next** is marked. So each time you click, the marked word runs, and you see what it did.

1. `7` goes on the data stack.
2. `square` is a definition, so Forth starts to work through its list of words.
3. `DUP` makes a copy of the number on top of the stack.
4. `*` takes both numbers off the stack, and puts 49 there.
5. `EXIT` ends the definition. You did not type it: `;` put it there.
6. `.` takes 49 off the stack and shows it, and Forth says `49 ok`.

The top of each stack is drawn at the top. Many of Forth's own words have names in capitals, but you can type them either way.

## Why there are two stacks

The **data stack** has the numbers that you are working with.

The **return stack** is where Forth keeps its place. When `square` starts, Forth puts a note there, of where to go back to. `EXIT` takes the note off, and Forth goes back.

It matters more when one definition uses another. Watch the return stack here:

```forth
: square dup * ;
: cube dup square * ;
3 cube .
```

Inside `square` there are two notes: back to `cube`, and below that, back to the prompt. In the list for `cube`, `square` is underlined, because `cube` waits there. The answer is `27 ok`.

## Watch your own words

Change the code in either box, and click **Step** or **Play**. The last line is the one that you watch. Put your definitions on the lines before it.

Forth's own words, such as `.`, always take one step. Many of them are definitions too, and you can [see how they are made](look-around.md).

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/animated.js"></script>
