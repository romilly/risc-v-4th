# Look around inside Forth

These words show what Forth is doing. They change nothing, so you can use them at any time.

| Type | To see |
|---|---|
| `.s` | the stack, with the top on the right |
| `words` | the names of all the words, newest first |
| `see name` | how a word is made |
| `address length dump` | what is in memory |

Addresses are in base 16. Yours may be different from the ones on this page.

If there are no **Run** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/look-around).

## See how a word is made

```forth
: parity 2 mod if ." odd " else ." even " then ;
see parity
```

Forth shows this:

```text
: parity
20012AFC LIT 2
20012B04 mod
20012B08 0BRANCH 20012B38
20012B10 s" odd "
20012B2C TYPE
20012B30 BRANCH 20012B5C
20012B38 s" even "
20012B58 TYPE
20012B5C EXIT ok
```

A definition is a list of words in memory. Each line has an address and the word that is there. `if`, `else` and `then` have gone, because they turned into branches:

- `0BRANCH` takes a number from the stack. If it is zero, Forth carries on from the address that follows.
- `BRANCH` always goes to its address.
- `LIT` puts the number that follows it on the stack.
- `EXIT` goes back to the word that used this one.

Loops become branches too. `do` turns into `(DO)`, and `loop` into `LIT 1 (+LOOP)`.

A word in machine code is shown as numbers, with one instruction on each line:

```forth
see dup
```

This is `dup`:

```text
code DUP
200002CC FFC10113
200002D0 01312023
200002D4 EC5FF06F ok
```

`see` only finds names in the vocabularies that Forth is searching. For any other word, it shows an address. Type `also assembler` first to see names from the assembler, and `previous` afterwards.

## See what is in memory

```forth
create numbers 10 , 20 , 30 ,
numbers 12 dump
```

These are the 12 bytes:

```text
20012B78 0A 00 00 00 14 00 00 00 1E 00 00 00             ............ ok
```

Each line has an address, up to 16 bytes, and the same bytes as characters. A dot stands for a byte that cannot be printed. The lowest byte of a number comes first, so 10 is `0A 00 00 00`.

If there is no memory at an address, Forth says `bad address`. Some addresses on the board control parts of the chip, and reading them can have an effect.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
