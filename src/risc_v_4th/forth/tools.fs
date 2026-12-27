
\ Tools for looking around inside Forth: .S shows the stack, WORDS lists the words, and
\ DUMP shows what is in memory.

\ PICK copies an item from further down the stack. 0 PICK is DUP, and 1 PICK is OVER.
\ Each item takes 4 bytes. The number is in the register TOS, so all the others are in
\ memory, and PSP has the address of the first.
code pick ( n -- item )
  tos tos 2 slli,
  tos psp tos add,
  tos 0 tos lw,
end-code

\ Show the whole stack, with the top item last. The count is above the items, so it
\ is also the number to give to PICK for the lowest one.
: .s ( -- ) depth begin dup 0 > while dup pick . 1- repeat drop ;

\ List the names in the vocabulary that is searched first, newest first. A vocabulary
\ points to its newest header, and the cell before a header points to the next one.
\ After the header's flags come the length of the name and the name, which is a counted
\ string. A link of 0 is the end.
: first-vocabulary ( -- vocabulary )
  get-order swap >r
  begin 1- dup while swap drop repeat drop
  r> ;

\ Start a new line if a name would go past the edge of the screen.
72 constant screen-width
variable column
: show-name ( address length -- )
  dup 1+ column +!
  column @ screen-width > if cr dup 1+ column ! then
  type space ;

: words ( -- )
  cr 0 column !
  first-vocabulary @
  begin dup while
    dup 1+ count show-name
    1 cells - @
  repeat drop ;

\ Show memory, 16 bytes to a line: the address, the bytes in base 16, and the same bytes
\ as characters. A dot stands for anything that cannot be printed.
: show-digits ( u count -- ) >r 0 <# r> 0 do # loop #> type space ;
: show-character ( char -- )
  dup bl - 95 u< 0= if drop [char] . then emit ;

: dump-line ( address length -- )
  cr over 8 show-digits
  2dup 0 do dup i + c@ 2 show-digits loop drop
  16 over - 3 * spaces            \ a short line has gaps instead of bytes
  0 do dup i + c@ show-character loop drop
  space ;

: dump ( address length -- )
  base @ >r hex
  begin dup while
    2dup 16 min dump-line
    dup 16 min >r
    r@ - swap r> + swap           \ go past the bytes that have been shown
  repeat 2drop
  r> base ! ;
