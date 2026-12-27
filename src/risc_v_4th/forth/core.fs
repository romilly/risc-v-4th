: \ source >in ! drop ; immediate

\ The part of Forth that is written in Forth. The kernel holds this text, and
\ interprets it one line at a time whenever it starts. The word above makes the
\ rest of a line a comment, by saying that the whole line has been used.

\ LITERAL takes a number while compiling, and compiles it. The new word then
\ gives that number. LIT is the kernel's word that comes before a number.
: literal postpone lit , ; immediate

\ ['] name gives the address of a word that is already known while compiling.
: ['] ' postpone literal ; immediate

\ Decisions. IF compiles a branch before anyone knows where it should go. So it
\ leaves a cell empty after the branch, and keeps the address of that cell on the
\ stack. THEN fills the cell in. ELSE ends the first part with a branch of its
\ own, which jumps over the second part.
: if postpone 0branch here 0 , ; immediate
: then here swap ! ; immediate
: else postpone branch here 0 , swap postpone then ; immediate
