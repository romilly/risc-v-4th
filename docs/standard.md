# How this Forth follows the standard

This is a **Forth-2012 System, providing `.(`, `.R`, `0<>`, `0>`, `<>`, `?DO`, `AGAIN`, `CASE`, `ENDCASE`, `ENDOF`, `ERASE`, `FALSE`, `HEX`, `OF`, `PARSE`, `PARSE-NAME`, `PICK`, `REFILL`, `TRUE`, `U.R` and `\` from the Core Extensions word set, and `.S`, `DUMP`, `SEE` and `WORDS` from the Programming-Tools word set, and `MS` from the Facility Extensions word set, and the Block word set, with `LIST`, `SCR`, `THRU` and `\` from the Block Extensions word set**. It has all 133 Core words, and passes John Hayes's core tests on a Pico 2, on a Pico Plus 2 W and under QEMU.

The [Forth 2012 standard](https://forth-standard.org/) leaves some choices to each system, and [asks for them to be listed](https://forth-standard.org/standard/doc). This page lists ours.

## Blocks

| | |
|---|---|
| Where blocks are kept | on a Pico, in its flash, from 2 MB after the start up to 4 MB. Under QEMU, in memory, so they are lost when it stops |
| Block numbers | 1 to `LAST-BLOCK`, which gives 511 on a Pico and 32 under QEMU |
| A block that was never written | is full of spaces |
| How many blocks are in memory | 1. If a program asks for another, the first is written if it was updated |
| What `LIST` shows | 16 numbered lines of 64 characters |
| The length of a line for `\` in a block | 64 characters |
| Blocks that load each other for ever | after 16, `too many blocks are loading each other` |
| A block number that does not exist | `no such block`, and Forth returns to the prompt |
| The flash gives an error | `flash error`, and Forth returns to the prompt |
| `UPDATE` when no block is in memory | does nothing |
| The power fails while a block is written | that block may be lost, but not the others |

## Numbers and memory

| | |
|---|---|
| Cell | 4 bytes, 32 bits |
| Character | 1 byte |
| Address unit | 1 byte, 8 bits |
| Address of a cell | must be a multiple of 4 |
| Address of a character | any |
| Signed numbers | two's complement, -2147483648 to 2147483647 |
| Unsigned numbers | 0 to 4294967295 |
| Double numbers | 64 bits, with the high half on top of the stack |
| Overflow | the extra high bits are lost, so `2147483647 1+` is -2147483648 |
| Division | rounds towards zero, so `-7 2 /` is -3 |
| `LSHIFT` and `RSHIFT` | use only the lowest 5 bits of the count, so 32 acts as 0 |
| True, and `STATE` while compiling | -1 |

## Sizes

| | |
|---|---|
| Data stack | 1024 cells |
| Return stack | 1024 cells. Each `DO` loop uses 3, and each call uses 1 |
| Free memory for new words | about 465,000 bytes on the board, and 8,330,000 under QEMU |
| Kernel, stacks and built-in words | about 68,000 bytes on the board |
| Typed line | 256 characters. The rest is ignored |
| Name of a word | 255 characters |
| Counted string | 255 characters |
| Text from `PARSE` | the rest of the line |
| Text for `ENVIRONMENT?` | any length |
| Space used by `WORD` | 256 bytes, used again each time |
| Space for `<# ... #>` | 68 characters |

There is no `PAD`. No memory is read-only.

## Typing and printing

- The console is USB and the serial port together. Forth listens to both, and shows everything on both. There is no way to choose just one. Under QEMU, it is only the serial port.
- If a program on the PC opens the USB port but does not read from it, Forth waits for it after about 255 characters. It carries on when that program closes the port.
- Characters are 8 bits. `EMIT` passes on every value unchanged, and so does `KEY`, except for Ctrl-C (3).
- `ACCEPT` ends at a carriage return or a new line, and shows nothing for it. Backspace and Delete rub out the last character. It has no other editing.
- **Ctrl-C stops the program** that is running, and Forth says `stopped`. Forth then does the same as `ABORT`. It also forgets any characters that no program has read.
- Up to 255 characters can wait to be read. If more arrive, Ctrl-C does not work until some are read, and the board can lose characters.
- **Ctrl-D stops Forth** if it is typed while Forth is reading a line. The tests use this.
- Forth sends the control character XON (17) each time that it is ready for a line. Terminals do not show it. The [forth command](terminal.md) uses it.
- Forth shows `ok` after each line, unless it is in the middle of a definition.
- `NOT-FOUND` is a cell that holds a word. Forth runs that word, with `( address length -- )`, for each name that is not a word or a number. `examples/floating-point.fs` uses it to understand `3.14e`. It is not a standard word.
- The case of the letters A to Z is ignored in names and in digits.
- Any control character, such as a tab, counts as a space between names. For `WORD` and `PARSE`, only the character that you ask for counts.
- In bases above 36, the digits after Z are the characters that follow it in ASCII. The first is `[`.

## Looking around

- `.S` shows the whole stack in the current base, with the top item last.
- `WORDS` lists the vocabulary that is searched first, with the newest word first.
- `DUMP` always uses base 16. Each line has an address, 16 bytes, and the same bytes as characters. A dot stands for a byte that cannot be printed.
- `SEE` reads a word from memory, not from its source text. It shows the list of words in a definition, or machine code as numbers in base 16. Addresses are in base 16, and other numbers in the current base. A word that is not in a vocabulary being searched is shown as its address.
- `.S`, `DUMP` and `SEE` use the space for `<# ... #>`.
- `.VERSION` shows the version of this Forth. It is not a standard word.

## Time

- `MS` uses a timer that counts 150 million times a second on the board, and 10 million under QEMU. It waits a little longer than you ask, because Forth takes some time to count.
- While `MS` waits, only interrupts can do anything else. Ctrl-C can stop it.

## Random numbers

- The standard has no words for these. `RND ( -- x )` gives any cell, and `RANDOM ( limit -- n )` gives a number from 0 to one less than the limit, as in Gforth. `SEED` is a variable. [Use random numbers](random.md) explains them.

## Interrupts

- `CRITICAL ( word -- )` runs a word and holds back interrupts until it has finished. `' update critical` runs `update`. The word can use the stack as usual, and can run other critical words. This is not a standard word.
- Ctrl-C uses an interrupt, so it waits for a critical word to finish. Keep critical words short, and do not use `KEY` or `ACCEPT` in them. They would wait for ever, because characters arrive by interrupt too.
- A mistake or `ABORT` in a critical word turns interrupts on again.
- `EVERY ( word milliseconds -- )` runs a word at regular intervals, and `TIMER-OFF ( -- )` stops it. [Run a word at regular intervals](timer.md) explains them. They are not standard words.
- The word that `EVERY` runs has stacks of its own, with 1024 bytes each. Nothing checks that they are not full. Other interrupts wait until it has finished.
- If the word takes longer than the interval, the next interval starts when it has finished.

## Compiling

- A definition is a list of addresses, in the same memory as data.
- While compiling, `IF`, `BEGIN` and `DO` each keep one address on the data stack.
- A word cannot be found until its `;`. `DOES>` does not change that.
- `COMPILE-ONLY ( -- )` marks the newest word, as `IMMEDIATE` does. If someone uses it at the prompt, Forth says that it only works inside a definition. It is not a standard word, but some other Forths have it.

## Mistakes that Forth reports

After these, it empties both stacks, abandons any unfinished definition and waits for a new line.

| Mistake | Message |
|---|---|
| A name that is not a word or a number, also after `'`, `[']` or `POSTPONE` | the name and `?` |
| `'` or `POSTPONE` at the end of a line, with no name | `?` |
| Taking too much from the data stack | `stack underflow`. This is checked only after each word that is typed, not inside a definition |
| A word such as `IF`, `DO`, `."` or `R>` at the prompt | the name and `only works inside a definition` |
| `ABORT"` with a true flag | its own message |
| Using an address where there is no memory, or that cannot be changed | `bad address` |
| Using a cell at an address that is not a multiple of 4. QEMU allows this. `,` needs `ALIGN` first if you have used `C,` or `ALLOT` | `address is not a multiple of 4` |
| Running something that is not machine code | `bad instruction` |

The processor finds the last three, inside a definition too. It cannot find every mistake: an address that is wrong but does exist looks the same as a right one.


`ABORT` does the same without a message. `QUIT` keeps the data stack.

## Mistakes that Forth does not report

Forth makes few checks, so that its code stays short and easy to read.

**These give a result that may surprise you:**

| Mistake | What happens |
|---|---|
| Dividing by zero | the quotient is -1, or 1 if the number divided is negative. The remainder is the number itself |
| A quotient that is too large for a cell | the result is wrong |
| A typed number that is too large for a cell | the extra high bits are lost |
| A flag used as a number, or any other wrong type | it is treated as a number |
| `:` or `CREATE` with no name | makes a word that cannot be found. After `:`, Forth is compiling until you type `;` |
| `>IN` set beyond the end of the line | the rest of the line is ignored |
| `'` used on such a word | gives its address as usual |
| `RECURSE` after `DOES>` | runs the whole word again, not just the part after `DOES>` |
| `IMMEDIATE` after a word with no name | marks that word |

**These can damage Forth or stop it.** If it stops answering, load it again.

- `I`, `J`, `LEAVE` or `UNLOOP` outside a loop, or `EXIT` from a loop without `UNLOOP`.
- `PICK` with a number that is not less than the number of items below it.
- Taking too much from the return stack, or filling either stack or the dictionary.
- Giving back memory that holds definitions, with a negative `ALLOT`.
- Writing to the wrong address. All of Forth can be overwritten, including its built-in words.
- `>BODY` or `DOES>` with a word that `CREATE` did not make.
- `HOLD`, `#`, `#S` or `SIGN` outside `<# ... #>`, or with more than 68 characters.
- Changing the text of a string or of the typed line is allowed, but writing past its end is not checked.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)
