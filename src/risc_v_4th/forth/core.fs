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

\ Data space. A cell takes 4 bytes, and must be at a multiple of 4. A character
\ takes 1 byte.
: cells 4 * ;
: cell+ 4 + ;
: chars ;
: char+ 1 + ;
: aligned 3 + -4 and ;
: align here aligned here - allot ;
: c, here c! 1 allot ;

\ A word made by CREATE has two cells before its data: the code field, and the
\ spare cell that DOES> uses.
: >body 2 cells + ;

\ Storing numbers. 2! and 2@ store and fetch two cells, with the top one first.
: +! dup @ rot + swap ! ;
: 2! swap over ! cell+ ! ;
: 2@ dup cell+ @ swap @ ;
: variable create 0 , ;
: constant create , does> @ ;

\ A comment can also be in parentheses. Take one character after another, until one
\ is a closing parenthesis, which is character 41, or the line ends.
: (
  begin
    source >in @ swap <
    if >in @ + c@ 41 = 1 >in +! else drop -1 then
  until ; immediate

\ Pairs of items on the stack.
: 2drop ( a b -- ) drop drop ;
: 2dup ( a b -- a b a b ) over over ;
: 2swap ( a b c d -- c d a b ) rot >r rot r> ;
: 2over ( a b c d -- a b c d a b ) >r >r 2dup r> r> 2swap ;
: ?dup ( x -- 0 | x x ) dup if dup then ;

\ Arithmetic.
: 1+ ( n -- n+1 ) 1 + ;
: 1- ( n -- n-1 ) 1 - ;
: negate ( n -- -n ) 0 swap - ;
: invert ( x -- y ) -1 xor ;
: abs ( n -- u ) dup 0< if negate then ;
: 2* ( x -- 2x ) 1 lshift ;
: s>d ( n -- low high ) dup 0< ;

\ Comparisons.
: > ( n1 n2 -- flag ) swap < ;
: max ( n1 n2 -- n3 ) 2dup < if swap then drop ;
: min ( n1 n2 -- n3 ) 2dup > if swap then drop ;
