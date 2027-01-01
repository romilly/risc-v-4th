# How Forth builds itself

A **metacompiler** is a program in Forth that builds a new Forth. Ours is short: most of it is in [image.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/metacompiler/image.fs). But it can be hard to follow, because two Forths are involved at once. This page explains the ideas, and then you can build something very small and look at every byte.

It helps to know how to [write a word](two-minute-tutorial.md) and what [`see`](look-around.md) shows.

## Why do it?

The heart of Forth is its **kernel**: the words that everything else is made from, such as `dup`, `+` and `:`. Something has to turn the kernel's source into the bytes that go into the board's memory. Usually that is a tool from elsewhere, such as a C compiler or an assembler.

But Forth already has an assembler and a compiler of its own. If it can build its own kernel, you need no other language to understand all of it, or to change it.

## Which Forth builds the first one?

You need a Forth before you can build a Forth. So there are generations:

| Generation | What builds it |
|---|---|
| 1 | the GNU assembler, on a PC. This is an old version that never changes |
| 2 | generation 1. **This is the Forth that you use** |
| 3 | generation 2, from the same source |

Generations 2 and 3 must be the same, byte for byte. A test checks this. If they were different, then a Forth built by itself would not be the same as the Forth that you use.

## The new kernel is only data

A running Forth builds the new kernel in its own dictionary, with `,` and `c,`, just as you might build a table of numbers. This is called the **image**. While it is being built, nothing runs it, and the words that are running do not change.

At the end, `show-image` prints the image as hexadecimal numbers. A program on the PC reads them, and makes the file that you load.

So the metacompiler has the same job as `:` has every day, which is to add cells to the dictionary. There are three differences.

## Difference 1: addresses

A definition is a list of the addresses of other words. But the image is built at one place in memory, and will run at another. On a Pico, the new kernel will start at address `20000000`, where the old kernel is still running.

So each address in the image has to be the one that will be right later, which is called its **target address**. `>target` works it out by adding a fixed distance.

Branches and jumps in machine code need no change, because they hold a distance. If everything moves together, distances stay the same.

## Difference 2: words that do not exist yet

When you type a definition, each word in it must be there already. In the kernel that would be awkward. For example, `:` is written in Forth, and uses words that come after it in the source.

So the metacompiler keeps a list of names, with the target address of each one. If a name has no address yet, it leaves a gap, and remembers where the gap is. When the word is made, it fills in every gap that was waiting. At the end, it reports any name that is still missing.

## Difference 3: words with two meanings

This is the part that confuses everyone at first. Look at this definition from the kernel's source:

```forth
: space 32 emit ;
```

The running Forth has its own `:`, `emit` and `;`. If it used those, it would make a new word for itself, and nothing for the image. So each of these names needs a second meaning, which builds the image instead:

| Name | In the running Forth | When building the image |
|---|---|---|
| `emit` | the address of its own `emit` | the target address of the new kernel's `emit` |
| `32` | its own `LIT`, and then 32 | the new kernel's `LIT`, and then 32 |
| `if` | its own `0BRANCH`, and a gap | the new kernel's `0BRANCH`, and a gap |
| `:` | starts a word of its own | starts a word in the image |

There are two tricks that keep the meanings apart:

- **A vocabulary.** The second meanings of `if`, `begin`, `;` and similar words are in a vocabulary called `image-compiler`. The metacompiler looks there first. If a name is not there, it must be a number, or a word in the new kernel. It never looks among the running Forth's words.
- **The order of the definitions.** `image.fs` gives `:` its second meaning on its very last lines. Until then, it still needs the first one to define everything else.

That is why Forth must be started again after it has built a kernel. Its `:` no longer makes words for you.

## Try it

This builds an image with one word in it. In the project's folder, start Forth with `forth --qemu`, and load the metacompiler:

```text
> include src/risc_v_4th/metacompiler/image.fs
src/risc_v_4th/metacompiler/image.fs: 235 lines loaded
> also assembler
ok
```

Start an image that will run at address 1000. All the numbers here are hexadecimal:

```text
> hex 1000 image
ok
```

`double` will need `dup`, `+` and `exit`, and the machine code called `enter`, which runs a definition. A real kernel would hold those too. Here, pretend that they are somewhere else, at addresses that are easy to recognise:

```text
> 2000 known-label enter
ok
> 2004 known-word dup
ok
> 2008 known-word +
ok
> 200c known-word exit
ok
```

Now define `double`. This `:` is the new one, so it builds the image:

```text
> : double dup + ;
ok
> end-image show-image

000000000006646F75626C650020000004200000082000000C200000 ok
```

Here is every byte. RISC-V puts the lowest byte of a cell first, so `00200000` is the address 2000.

| Bytes | Meaning |
|---|---|
| `00000000` | the link to the word before. This is the first one, so there is none |
| `00` | flags. 1 would mean that the word is immediate, and 2 that it only works inside a definition. 3 is both |
| `06` | the length of the name |
| `646F75626C65` | the name: d, o, u, b, l, e |
| `00200000` | the code field: this word is a definition, so `enter` runs it |
| `04200000` | `dup` |
| `08200000` | `+` |
| `0C200000` | `exit`, which `;` added |

That is all a definition is. The whole kernel is made in the same way, with about 35 definitions like this one. Its other words are in machine code.

The running Forth has not changed, so it has no word called `double`:

```text
> double
double ?
```

Type `bye` when you have finished, because this Forth can no longer define words of its own.

## The rest of Forth

The kernel is only part of Forth. The other words, such as `max` and `.s`, are in files like [core.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/forth/core.fs). The metacompiler does not compile those. It copies their text into the image, and the new kernel compiles the text each time that it starts, with its own ordinary `:`.

This keeps the metacompiler small, because it only has to understand the few words that the kernel's source uses.

## Read the source

1. [image.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/metacompiler/image.fs) is the metacompiler. Read it from the top, and look for `compile-name`, which decides what each name means.
2. [compiler.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/metacompiler/compiler.fs) has the kernel's own `:` and `;`, for comparison.
3. The end of [assembler.fs](https://github.com/romilly/risc-v-4th/blob/main/src/risc_v_4th/forth/assembler.fs) has labels, which fill in the gaps.
4. [For developers](developers.md#let-forth-build-itself) shows how to build a whole kernel, under QEMU or on the board itself.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
