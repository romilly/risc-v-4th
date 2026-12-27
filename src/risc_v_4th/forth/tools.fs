
\ Tools for looking around inside Forth: .S shows the stack, WORDS lists the words, DUMP
\ shows what is in memory, and SEE shows how a word is made.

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

\ Headers. A vocabulary points to its newest header. The cell before a header is a
\ link to an older one, or 0 if there are no more. After the header's flags come the
\ length of the name and the name, which is a counted string. Then comes the word's
\ code field.
: older ( header -- header | 0 ) 1 cells - @ ;
: header-name ( header -- address length ) 1+ count ;
: header>word ( header -- word ) header-name + aligned ;

\ List the names in the vocabulary that is searched first, newest first.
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
    dup header-name show-name
    older
  repeat drop ;

\ Show memory, 16 bytes to a line: the address, the bytes in base 16, and the same bytes
\ as characters. A dot stands for anything that cannot be printed.
: show-digits ( u count -- )
  base @ >r hex
  swap 0 <# rot 0 do # loop #> type space
  r> base ! ;
: show-address ( address -- ) 8 show-digits ;
: show-character ( char -- )
  dup bl - 95 u< 0= if drop [char] . then emit ;

: dump-line ( address length -- )
  cr over show-address
  2dup 0 do dup i + c@ 2 show-digits loop drop
  16 over - 3 * spaces            \ a short line has gaps instead of bytes
  0 do dup i + c@ show-character loop drop
  space ;

: dump ( address length -- )
  begin dup while
    2dup 16 min dump-line
    dup 16 min >r
    r@ - swap r> + swap           \ go past the bytes that have been shown
  repeat 2drop ;

\ SEE needs to find a word's name from the address of its code field. It looks in all
\ the vocabularies that are being searched.
: find-header ( word vocabulary -- header | 0 )
  @ begin dup if 2dup header>word = 0= else 0 then while older repeat
  swap drop ;

variable found
: word>header ( word -- header | 0 )
  0 found !
  >r get-order
  begin dup while
    1- swap r@ swap find-header ?dup if found ! then
  repeat drop
  r> drop found @ ;

: show-word ( word -- )
  dup word>header ?dup
  if header-name type space drop else show-address then ;

\ Where does a word end? At the first EXIT, or in machine code at the first jump,
\ unless a branch before it goes further. So remember the furthest place that a branch
\ goes to.
variable furthest
: reach ( address -- ) furthest @ max furthest ! ;
: past-branches? ( address -- flag ) furthest @ < 0= ;

\ These words are followed by the address of another place in the thread.
: goes-to? ( word -- flag )
  dup ['] branch = over ['] 0branch = or
  over ['] (do) = or swap ['] (+loop) = or ;

\ S" compiles a branch over its text. The branch goes to LIT and the address of the
\ text, which is just after the branch, and then to LIT and the length.
: branch-over-text? ( address -- flag )
  dup @ ['] branch = 0= if drop false exit then
  cell+ dup @                     \ the cell after BRANCH, and where it goes
  dup @ ['] lit = if cell+ @ swap cell+ = else 2drop false then ;
: show-text ( address -- next-address )
  cell+ @
  [char] s emit [char] " emit space
  dup cell+ @ over 3 cells + @ type
  [char] " emit space
  4 cells + ;

\ Show one word of a thread, with the number or address that belongs to it.
: show-step ( address -- next-address )
  cr dup show-address
  dup branch-over-text? if show-text exit then
  dup cell+ swap @
  dup show-word
  dup goes-to? if drop dup @ dup reach show-address cell+ exit then
  ['] lit = if dup @ . cell+ then ;

: show-thread ( address -- )
  dup furthest !
  begin
    dup @ ['] exit = over past-branches? and >r
    show-step
  r> until drop ;

\ In machine code, the lowest 7 bits say what kind of instruction it is. A branch has
\ the distance that it goes in four pieces. The RISC-V manual calls this the B format.
: branch? ( instruction -- flag ) 127 and 99 = ;
: branch-distance ( instruction -- n )
  dup 8 rshift 15 and 1 lshift
  over 25 rshift 63 and 5 lshift or
  over 7 rshift 1 and 11 lshift or
  swap 0< 4096 and - ;

\ A jump that does not keep the address to come back to, in register 0: j or jr.
: jump? ( instruction -- flag ) 4095 and dup 111 = swap 103 = or ;

: show-code ( address -- )
  dup furthest !
  begin
    cr dup show-address dup @ show-address
    dup @ branch? if dup @ branch-distance over + reach then
    dup @ jump? over past-branches? and
    swap cell+ swap
  until drop ;

\ The first cell of a word says what kind of word it is. Take these from words of each
\ kind: a definition, a word made by CREATE, and one that DOES> has changed.
' words @ constant thread-kind
' column @ constant data-kind
' screen-width @ constant action-kind

: show-title ( word -- )
  dup show-word
  word>header ?dup if c@ 1 and if ." immediate " then then ;
: show-data ( word -- ) ." create " dup show-title ." data at " >body show-address ;

: see ( "name" -- )
  ' cr dup @
  dup thread-kind = if drop ." : " dup show-title cell+ show-thread exit then
  dup data-kind = if drop show-data exit then
  action-kind = if dup show-data cell+ @ show-thread exit then
  ." code " dup show-title @ show-code ;
