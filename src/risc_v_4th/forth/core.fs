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

\ Loops that repeat until a flag changes. BEGIN keeps the address to go back to on
\ the stack, and UNTIL compiles a branch to it.
\   BEGIN ... flag UNTIL              repeats until the flag is true
\   BEGIN ... flag WHILE ... REPEAT   stops in the middle if the flag is false
\ WHILE is like an IF inside the loop, and REPEAT ends both.
: begin here ; immediate
: until postpone 0branch , ; immediate
: while postpone if swap ; immediate
: repeat postpone branch , postpone then ; immediate

\ Loops that count.
\   limit first DO ... LOOP           adds 1 each time
\   limit first DO ... step +LOOP     adds any number, which can be negative
\ The kernel's word (DO) is followed by a cell for the address of the loop's end,
\ which LEAVE uses. DO keeps the address of that cell on the stack. The loop goes
\ back to just after the cell, and +LOOP fills it in.
: do postpone (do) here 0 , ; immediate
: +loop postpone (+loop) dup 4 + , here swap ! ; immediate
: loop 1 postpone literal postpone +loop ; immediate
