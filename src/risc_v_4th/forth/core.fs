: \ source >in ! drop ; immediate

\ The part of Forth that is written in Forth. The kernel holds this text, and
\ interprets it one line at a time whenever it starts. The word above makes the
\ rest of a line a comment, by saying that the whole line has been used.

\ LITERAL takes a number while compiling, and compiles it. The new word then
\ gives that number. LIT is the kernel's word that comes before a number.
\ It only works inside a definition, as do many of the words below. COMPILE-ONLY marks them,
\ so that Forth can say so if they are used at the prompt.
: literal postpone lit , ; immediate compile-only

\ ['] name gives the address of a word that is already known while compiling.
: ['] ' postpone literal ; immediate compile-only

\ Decisions. IF compiles a branch before anyone knows where it should go. So it
\ leaves a cell empty after the branch, and keeps the address of that cell on the
\ stack. THEN fills the cell in. ELSE ends the first part with a branch of its
\ own, which jumps over the second part.
: if postpone 0branch here 0 , ; immediate compile-only
: then here swap ! ; immediate compile-only
: else postpone branch here 0 , swap postpone then ; immediate compile-only

\ Loops that repeat until a flag changes. BEGIN keeps the address to go back to on
\ the stack, and UNTIL compiles a branch to it.
\   BEGIN ... flag UNTIL              repeats until the flag is true
\   BEGIN ... flag WHILE ... REPEAT   stops in the middle if the flag is false
\   BEGIN ... AGAIN                   never stops by itself, but Ctrl-C or EXIT ends it
\ WHILE is like an IF inside the loop, and REPEAT ends both.
: begin here ; immediate compile-only
: until postpone 0branch , ; immediate compile-only
: while postpone if swap ; immediate compile-only
: again postpone branch , ; immediate compile-only
: repeat postpone again postpone then ; immediate compile-only

\ Loops that count.
\   limit first DO ... LOOP           adds 1 each time
\   limit first DO ... step +LOOP     adds any number, which can be negative
\ The kernel's word (DO) is followed by a cell for the address of the loop's end,
\ which LEAVE uses. DO keeps two addresses on the stack: that cell, which +LOOP fills
\ in, and the place that the loop goes back to.
: do postpone (do) here 0 , here ; immediate compile-only
: +loop postpone (+loop) , here swap ! ; immediate compile-only
: loop 1 postpone literal postpone +loop ; immediate compile-only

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

\ Taking text from the line. >IN says how much of the line has been used.
: more? >in @ source swap drop < ;              \ ( -- flag )
: next-character source drop >in @ + c@ ;       \ ( -- char )

\ PARSE takes everything up to a character, or to the end of the line. That character
\ is used up too, but is not part of the result.
: parse                                         \ ( char -- address length )
  source drop >in @ + swap
  begin more? if dup next-character = 0= else 0 then
  while 1 >in +! repeat drop
  source drop >in @ + over -
  more? if 1 >in +! then ;

\ A comment can also be in parentheses. Character 41 is the closing one.
: ( 41 parse drop drop ; immediate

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

\ D+ adds two double numbers. If the sum of the low cells is less than one of them, it
\ was too large for a cell. Then U< gives -1, and subtracting that adds 1 to the high
\ cells.
: d+ ( low1 high1 low2 high2 -- low high )
  rot + >r                          \ add the high cells
  over + swap over swap u<          ( low carry )
  r> swap - ;

\ Comparisons.
: true ( -- flag ) -1 ;
: false ( -- flag ) 0 ;
: > ( n1 n2 -- flag ) swap < ;
: max ( n1 n2 -- n3 ) 2dup < if swap then drop ;
: min ( n1 n2 -- n3 ) 2dup > if swap then drop ;
: <> ( x1 x2 -- flag ) = 0= ;
: 0<> ( x -- flag ) 0= 0= ;
: 0> ( n -- flag ) 0 > ;

\ ?DO is like DO, but does nothing if the limit and the first number are equal. DO
\ would go all the way round, through every number. The test comes before the loop
\ begins, and its flag waits under the two numbers. Then LEAVE ends the loop at once.
\ +LOOP goes back to the place after this, so it happens only once.
: ?do
  postpone 2dup postpone = postpone rot postpone rot
  postpone (do) here 0 ,
  postpone if postpone leave postpone then
  here ; immediate compile-only

\ Choose by a number.
\   n CASE  1 OF ... ENDOF  2 OF ... ENDOF  ...  ENDCASE
\ Each OF is an IF, and each ENDOF is an ELSE. ENDCASE needs a THEN for every one of
\ them, so CASE puts 0 on the stack to mark where they begin. If nothing matches, the
\ number is still there at ENDCASE, which drops it.
: case 0 ; immediate compile-only
: of postpone over postpone = postpone if postpone drop ; immediate compile-only
: endof postpone else ; immediate compile-only
: endcase postpone drop begin ?dup while postpone then repeat ; immediate compile-only

\ Numbers that take two cells, with the high half on top.
: dnegate ( low high -- low high ) invert swap negate swap over 0= - ;
: dabs ( low high -- low high ) dup 0< if dnegate then ;

\ Signed multiplication and division. Work with numbers that have no sign, and then
\ put the sign right. Exclusive-or gives a negative number when two signs differ.
: m* ( n1 n2 -- low high )
  2dup xor >r
  abs swap abs um*
  r> 0< if dnegate then ;

\ Divide, rounding towards zero. The remainder has the sign of the dividend.
: sm/rem ( low high divisor -- remainder quotient )
  2dup xor >r             \ the sign of the quotient
  over >r                 \ the sign of the remainder
  abs >r dabs r> um/mod
  swap r> 0< if negate then
  swap r> 0< if negate then ;

\ Divide, rounding down. If rounding towards zero left a remainder with the wrong
\ sign, the quotient is one too many.
: fm/mod ( low high divisor -- remainder quotient )
  dup >r sm/rem
  over if                 \ is there a remainder?
    over r@ xor 0<        \ is its sign different from the divisor's?
    if 1- swap r@ + swap then
  then
  r> drop ;

\ The other words for division round towards zero.
: /mod ( n1 n2 -- remainder quotient ) >r s>d r> sm/rem ;
: / ( n1 n2 -- quotient ) /mod swap drop ;
: mod ( n1 n2 -- remainder ) /mod drop ;
: */mod ( n1 n2 n3 -- remainder quotient ) >r m* r> sm/rem ;
: */ ( n1 n2 n3 -- quotient ) */mod swap drop ;

\ Characters and number bases.
: bl ( -- char ) 32 ;
: char ( "name" -- char ) parse-name drop c@ ;
: [char] ( "name" -- ) char postpone literal ; immediate compile-only
: spaces ( n -- ) begin dup 0 > while space 1- repeat drop ;
: decimal ( -- ) 10 base ! ;
: hex ( -- ) 16 base ! ;

\ Turning a number into text. The last digit is found first, so the text is built
\ backwards, from the end of some space that is kept for it. A number of two cells
\ has 64 digits in base 2, and there may be a sign and a point as well.
create number-text 68 allot
here constant number-end
variable number-start

: <# ( -- ) number-end number-start ! ;
: hold ( char -- ) -1 number-start +! number-start @ c! ;
: sign ( n -- ) 0< if [char] - hold then ;
: #> ( low high -- address length ) 2drop number-start @ number-end over - ;

\ A comes after 9, but there are 7 other characters between them.
: digit ( n -- char ) 9 over < 7 and + [char] 0 + ;

\ # divides the number by the base, and holds the remainder as a digit. This is long
\ division: first the high half, and then its remainder with the low half.
: # ( low high -- low high )
  0 base @ um/mod >r
  base @ um/mod swap digit hold
  r> ;
: #s ( low high -- 0 0 ) begin # 2dup or 0= until ;

\ Numbers in columns. Spaces before the number make it as wide as you ask.
: type-right ( address length width -- ) over - spaces type ;
: u.r ( u width -- ) >r 0 <# #s #> r> type-right ;
: .r ( n width -- ) >r dup abs 0 <# #s rot sign #> r> type-right ;

\ Copying memory. The two places may overlap, so if the text is to move up, start with
\ the last byte.
: copy-byte ( from to offset -- from to ) >r over r@ + c@ over r> + c! ;
: move ( from to length -- )
  >r 2dup u<
  if r> begin dup while 1- dup >r copy-byte r> repeat
  else r> dup if 0 do i copy-byte loop 0 then
  then drop 2drop ;
: fill ( address length char -- )
  >r begin dup while 1- 2dup + r@ swap c! repeat
  2drop r> drop ;
: erase ( address length -- ) 0 fill ;

\ A counted string is a byte that holds a length, and then that many characters.
: count ( address -- address length ) dup 1+ swap c@ ;

\ WORD leaves its counted string here, until the next time that it is used.
create word-text 256 allot
: skip ( char -- )
  begin more? if dup next-character = else 0 then
  while 1 >in +! repeat drop ;
: word ( char "text" -- address )
  dup skip parse
  dup word-text c!
  word-text 1+ swap move
  word-text ;
: find ( address -- address 0 | word 1 | word -1 )
  dup count find-in-order dup if rot drop then ;

\ Text inside a definition. S" compiles a branch over the text, as IF would, and then
\ the address and length of the text.
: text, ( address length -- ) here over allot swap move ;
: s" ( "text" -- )
  postpone branch here 0 ,
  [char] " parse dup >r
  here >r text, align
  postpone then
  r> postpone literal r> postpone literal ; immediate compile-only
: ." ( "text" -- ) postpone s" postpone type ; immediate compile-only

\ This prints its text at once, even inside a definition.
: .( ( "text" -- ) [char] ) parse type ; immediate

\ Stop with a message if a flag is true. The message is the text up to a quote.
: abort" ( "text" -- )
  postpone if postpone ." postpone cr postpone abort postpone then ; immediate compile-only

\ Vocabularies. A vocabulary is a cell that points to its newest word. New words go
\ into the current one, which at first is the one that holds all the usual words.
get-current constant forth-wordlist
: wordlist ( -- vocabulary ) align here 0 , ;

\ The search order is the list of vocabularies to look in. ALSO adds one, by making a
\ second copy of the first. The name of a vocabulary then replaces the first. So
\ ALSO ASSEMBLER looks in the assembler's words before the others, and PREVIOUS
\ undoes that.
: also ( -- ) get-order over swap 1+ set-order ;
: previous ( -- ) get-order swap drop 1- set-order ;
: only ( -- ) -1 set-order ;
: search-first ( vocabulary -- ) >r get-order swap drop r> swap set-order ;
: vocabulary ( "name" -- ) create 0 , does> search-first ;
: forth ( -- ) forth-wordlist search-first ;

\ Put new words into the vocabulary that is searched first.
: definitions ( -- ) get-order over set-current set-order ;

\ ENVIRONMENT? answers questions about this Forth. Each question is a word that gives
\ the answer. They are in a vocabulary of their own, so that they do not get mixed up
\ with other words.
wordlist constant environment
get-current environment set-current
255 constant /counted-string
68 constant /hold
8 constant address-unit-bits
false constant floored
255 constant max-char
-1 constant max-u
-1 1 rshift constant max-n
: max-ud ( -- low high ) -1 -1 ;
: max-d ( -- low high ) -1 -1 1 rshift ;
1024 constant return-stack-cells
1024 constant stack-cells
set-current

: environment? ( address length -- 0 | answer -1 )
  environment search-wordlist if execute true else false then ;
