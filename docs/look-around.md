# Look around inside Forth

These words show what Forth is doing. They change nothing, so you can use them at any time.

| Type | To see |
|---|---|
| `.s` | the stack, with the top on the right |
| `words` | the names of all the words, newest first |
| `see name` | how a word is made |
| `address length dump` | what is in memory |

Addresses are in base 16. Yours will be different from the ones on this page.

## See how a word is made

```text
: parity 2 mod if ." odd " else ." even " then ; ok
see parity
: parity
8000F524 LIT 2
8000F52C mod
8000F530 0BRANCH 8000F560
8000F538 s" odd "
8000F554 TYPE
8000F558 BRANCH 8000F584
8000F560 s" even "
8000F580 TYPE
8000F584 EXIT ok
```

A definition is a list of words in memory. Each line has an address and the word that is there. `if`, `else` and `then` have gone, because they turned into branches:

- `0BRANCH` takes a number from the stack. If it is zero, Forth carries on from the address that follows.
- `BRANCH` always goes to its address.
- `LIT` puts the number that follows it on the stack.
- `EXIT` goes back to the word that used this one.

Loops become branches too. `do` turns into `(DO)`, and `loop` into `LIT 1 (+LOOP)`.

A word in machine code is shown as numbers, with one instruction on each line:

```text
see dup
code DUP
80000150 FFC10113
80000154 01312023
80000158 EC5FF06F ok
```

`see` only finds names in the vocabularies that Forth is searching. For any other word, it shows an address. Type `also assembler` first to see names from the assembler, and `previous` afterwards.

## See what is in memory

```text
create numbers 10 , 20 , 30 , ok
numbers 12 dump
8000F5A0 0A 00 00 00 14 00 00 00 1E 00 00 00             ............ ok
```

Each line has an address, up to 16 bytes, and the same bytes as characters. A dot stands for a byte that cannot be printed. The lowest byte of a number comes first, so 10 is `0A 00 00 00`.

If there is no memory at an address, Forth says `bad address`. Some addresses on the board control parts of the chip, and reading them can have an effect.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
