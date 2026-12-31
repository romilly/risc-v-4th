\ Floating-point numbers, such as 3.14e. This needs version 0.2.25 of Forth, or later.
\
\ Each number is one cell, in the usual form for single precision (IEEE 754):
\
\   the sign, 1 bit | the exponent, 8 bits | the fraction, 23 bits
\
\ The value is 1.fraction times 2 to the power of (exponent - 127). An exponent of 0 means
\ zero. An exponent of 255 means infinity, or "not a number" if the fraction is not 0, which
\ is the answer to 0e 0e f/. Numbers that are too small for this become zero.
\
\ In stack comments, R is one of these cells. The words that begin with R work with them on
\ the usual stack. The standard's words, near the end, use the floating-point stack.

hex
80000000 constant minus                 \ the bit for the sign
7f800000 constant infinity
7fc00000 constant nan                   \ not a number

: r-sign ( r -- sign ) minus and ;
: rabs ( r -- r ) 7fffffff and ;
: rnegate ( r -- r ) minus xor ;
: zero? ( r -- flag ) infinity and 0= ;
: special? ( r -- flag ) infinity and infinity = ;
: nan? ( r -- flag ) rabs infinity > ;
: either? ( r1 r2 word -- flag ) >r r@ execute swap r> execute or ;

\ --- Working with 32 bits

\ To calculate, split a number into a whole number U and an exponent E. Its value is U times
\ 2 to the power E. A number has 24 bits, counting the 1 that is not stored, and U has 32.
\ So there are 8 more, which keep the answer right until it is rounded.
\
\ If bits are lost at the right of U, its last bit is made 1. That is enough to show that
\ the true answer is a little larger, when it is time to round it.

: split ( r -- u e )
  dup 17 rshift 0ff and  ?dup 0= if drop 0 0 exit then
  swap 8 lshift minus or  swap 9e - ;

\ Move U to the left, until its first bit is 1.
: normal ( u e -- u e )
  over 0= if exit then
  begin over 0< 0= while 1- swap 2* swap repeat ;

\ Keep 24 bits, and round to the nearest. If it is exactly in the middle, choose the even one.
: round-24 ( u -- n ) dup 8 rshift swap 0ff and  over 1 and +  80 > - ;

\ Put a number together again. If rounding makes a 25th bit, it carries into the exponent,
\ and that is right.
: join ( u e sign -- r )
  >r normal over 0= if 2drop r> exit then
  9e +  dup 1 < if 2drop r> exit then
  dup 0fe > if 2drop r> infinity or exit then
  17 lshift swap round-24 + 800000 -  r> or ;

: mark-lost ( u lost -- u ) 0<> 1 and or ;
: x* ( u1 e1 u2 e2 -- u e ) rot + 20 + >r  um* swap mark-lost r> ;

\ U2 must be normal. Dividing U1 times 2^31 by it gives at least 30 bits.
: x/ ( u1 e1 u2 e2 -- u e )
  rot swap - 1f - >r
  swap dup 1f lshift swap 1 rshift  rot um/mod  swap mark-lost r> ;

: shift-right ( u n -- u )
  ?dup 0= if exit then
  dup 1f > if drop 0<> 1 and exit then
  2dup rshift >r  20 swap - lshift  r> swap mark-lost ;

\ --- Arithmetic

\ The sign of zero or infinity matters: 1e -0e f/ is minus infinity.
: r*-special ( r1 r2 -- r3 )
  2dup ['] nan? either? >r 2dup ['] zero? either? r> or if 2drop nan exit then
  xor r-sign infinity or ;
: r* ( r1 r2 -- r3 )
  2dup ['] special? either? if r*-special exit then
  2dup xor r-sign >r  split rot split x* r> join ;

: r/-special ( r1 r2 -- r3 )
  2dup ['] nan? either? if 2drop nan exit then
  over special? over special? and if 2drop nan exit then
  over zero? over zero? and if 2drop nan exit then
  2dup xor r-sign >r  special? swap drop if 0 else infinity then r> or ;
: r/ ( r1 r2 -- r3 )
  2dup ['] special? either? over zero? or if r/-special exit then
  2dup xor r-sign >r  swap split rot split x/ r> join ;

\ To add, give both numbers the larger exponent. Half of each leaves space for a carry.
: line-up ( r1 r2 -- u1 u2 e )
  split rot split                       ( u2 e2 u1 e1 )
  rot over swap - >r                    ( u2 u1 e1 )
  swap 1 rshift  rot 1 rshift r> shift-right  rot 1+ ;

\ R1 has the larger size, so it decides the sign. If nothing is left, the answer is 0e.
: add-smaller ( r1 r2 -- r3 )
  2dup line-up >r                       ( r1 r2 u1 u2 )
  2over xor 0< if - else + then
  rot rot drop r-sign                   ( u sign )
  over 0= if 2drop r> drop 0 exit then
  r> swap join ;

: r+-special ( r1 r2 -- r3 )
  2dup ['] nan? either? if 2drop nan exit then
  over special? over special? and if 2dup <> if 2drop nan exit then then
  dup special? if swap then drop ;
: r+ ( r1 r2 -- r3 )
  2dup ['] special? either? if r+-special exit then
  over rabs over rabs < if swap then
  over zero? if and r-sign exit then
  dup zero? if drop exit then
  add-smaller ;
: r- ( r1 r2 -- r3 ) rnegate r+ ;

\ --- Comparing

\ Give a number that is in the same order as R. Both zeros give 0.
: order ( r -- n ) dup zero? if drop 0 exit then  dup 0< if minus swap - then ;
: r< ( r1 r2 -- flag )
  2dup ['] nan? either? if 2drop false exit then
  order swap order swap < ;

\ --- Whole numbers

\ Fit two cells into one, and count how far they moved.
: squeeze ( low high -- u e )
  dup 0= if exit then
  20 >r begin dup 0< 0= while 2dup d+ r> 1- >r repeat
  swap mark-lost r> ;
: d>r ( low high -- r ) dup r-sign >r dabs squeeze r> join ;

\ This leaves out any fraction. Numbers that need more than two cells give a wrong answer.
: u>d ( u e -- low high )
  dup -1f < if 2drop 0 0 exit then
  dup 0< if negate rshift 0 exit then
  0 swap 1f min 0 ?do 2dup d+ loop ;
: r>d ( r -- low high ) dup 0< >r split u>d r> if dnegate then ;

\ From 2^23, there are no bits for a fraction. So adding 2^23 rounds off a smaller number.
4b000000 constant 2^23
: whole? ( r -- flag ) rabs 2^23 1- > ;
: rtrunc ( r -- r ) dup whole? if exit then  dup r-sign swap r>d d>r or ;
: rround ( r -- r ) dup whole? if exit then  dup r-sign swap rabs 2^23 r+ 2^23 r- or ;
: rfloor ( r -- r ) dup rtrunc  swap over r< if 3f800000 r- then ;
decimal

\ --- The floating-point stack

32 constant most-floats
create float-stack most-floats cells allot
variable float-end                      \ the address after the top item
float-stack float-end !

: fdepth ( -- n ) float-end @ float-stack - 2 rshift ;

\ A word that EVERY runs may use this stack too, at any moment. So make space for a number
\ before storing it, and fetch it before giving back the space.
: >f ( r -- ) ( F: -- r )
  fdepth most-floats = abort" floating-point stack overflow"
  1 cells float-end +!  float-end @ 1 cells - ! ;
: f> ( F: r -- ) ( -- r )
  fdepth 0= abort" floating-point stack underflow"
  float-end @ 1 cells - @  -1 cells float-end +! ;
: 2f> ( F: r1 r2 -- ) ( -- r1 r2 ) f> f> swap ;

: fdrop ( F: r -- ) f> drop ;
: fdup ( F: r -- r r ) f> dup >f >f ;
: fswap ( F: r1 r2 -- r2 r1 ) 2f> >f >f ;
: fover ( F: r1 r2 -- r1 r2 r1 ) 2f> over >f >f >f ;
: frot ( F: r1 r2 r3 -- r2 r3 r1 ) f> 2f> swap >r >f >f r> >f ;

\ --- The standard's words

: f+ ( F: r1 r2 -- r3 ) 2f> r+ >f ;
: f- ( F: r1 r2 -- r3 ) 2f> r- >f ;
: f* ( F: r1 r2 -- r3 ) 2f> r* >f ;
: f/ ( F: r1 r2 -- r3 ) 2f> r/ >f ;
: fnegate ( F: r -- r ) f> rnegate >f ;
: fabs ( F: r -- r ) f> rabs >f ;

: f< ( F: r1 r2 -- ) ( -- flag ) 2f> r< ;
: f0< ( F: r -- ) ( -- flag ) f> 0 r< ;
: f0= ( F: r -- ) ( -- flag ) f> zero? ;
: fmax ( F: r1 r2 -- r3 ) 2f> 2dup r< if swap then drop >f ;
: fmin ( F: r1 r2 -- r3 ) 2f> 2dup r< 0= if swap then drop >f ;

\ F~ asks whether R1 and R2 are nearly the same. If R3 is positive, they must be closer
\ than R3. If it is negative, it is a fraction of their sizes. If it is 0, the numbers must
\ be exactly the same, so 0e and -0e are different.
: far-apart ( r1 r2 -- r ) r- rabs ;
: f~ ( F: r1 r2 r3 -- ) ( -- flag )
  f> 2f> rot                            ( r1 r2 r3 )
  dup zero? if drop = exit then
  dup 0< if rabs >r 2dup rabs swap rabs r+ r> r* then
  >r far-apart r> r< ;

: s>f ( n -- ) ( F: -- r ) s>d d>r >f ;
: d>f ( low high -- ) ( F: -- r ) d>r >f ;
: f>d ( F: r -- ) ( -- low high ) f> r>d ;
: f>s ( F: r -- ) ( -- n ) f>d drop ;
: floor ( F: r -- r ) f> rfloor >f ;
: fround ( F: r -- r ) f> rround >f ;
: ftrunc ( F: r -- r ) f> rtrunc >f ;

: floats ( n -- n ) cells ;
: float+ ( address -- address ) cell+ ;
: faligned ( address -- address ) aligned ;
: falign ( -- ) align ;
: f@ ( address -- ) ( F: -- r ) @ >f ;
: f! ( address -- ) ( F: r -- ) f> swap ! ;
: sfloats ( n -- n ) floats ;
: sfloat+ ( address -- address ) float+ ;
: sfaligned ( address -- address ) faligned ;
: sfalign ( -- ) falign ;
: sf@ ( address -- ) ( F: -- r ) f@ ;
: sf! ( address -- ) ( F: r -- ) f! ;

: fliteral ( F: r -- ) f> postpone literal postpone >f ; immediate
: fconstant ( "name" -- ) ( F: r -- ) create f> , does> f@ ;
: fvariable ( "name" -- ) create 0 , ;

\ --- Powers of ten

\ 80000000 times 2 to the power -31 is 1, and A0000000 times 2 to the power -28 is 10.
hex
: 10^ ( n -- u e )
  80000000 -1f rot 0 ?do 0a0000000 -1c x* normal loop ;
decimal

\ Multiply by 10 to the power N. Up to 13, powers of ten fit exactly, so use steps that are
\ no larger. Then the answer loses at most one bit in each step, out of 32.
: scale ( u e n -- u e )
  dup 13 > if 13 - >r 13 recurse r> recurse exit then
  dup -13 < if 13 + >r -13 recurse r> recurse exit then
  dup 0< if negate 10^ x/ else 10^ x* then normal ;

\ --- Reading a number

\ Collect the digits as a whole number of two cells, and count how many places the point
\ must move. So 3.14 becomes 314 and -2.
create digits 2 cells allot
variable places
variable digit-count
variable after-point?

\ There is space for 18 digits, or more. Leave out the rest, because they are too small to
\ matter, but remember that they were there.
hex
: keep-digit ( n -- )
  1 digit-count +!
  digits 2@ dup 7ffffff u< if           ( n low high )
    2dup 2dup d+ 2dup d+ d+ 2dup d+     \ 4 times, 5 times, and then 10 times
    rot 0 d+ digits 2!
    after-point? @ places +!            \ the flag is -1
  else
    2drop drop  after-point? @ 1+ places +!
  then ;
decimal

: skip-one ( address length -- address length ) 1- swap 1+ swap ;
: take-digits ( address length -- address length )
  begin dup if over c@ [char] 0 - dup 10 u< else 0 0 then
  while keep-digit skip-one repeat drop ;

\ If the text begins with a character, skip it. BL OR makes a capital into a small letter,
\ and does not change a sign or a point.
: take ( address length char -- address length flag )
  >r dup if over c@ bl or r@ = else 0 then r> drop
  dup if >r skip-one r> then ;
: take-sign ( address length -- address length minus? sign? )
  [char] - take dup if dup else drop [char] + take 0 swap then ;

\ The exponent begins with a letter, a sign, or both.
: take-exponent ( address length -- address length n flag )
  dup 0= if 0 true exit then
  [char] e take dup 0= if drop [char] d take then >r
  take-sign r> or 0= if false exit then
  >r 0 0 2swap >number                  ( low high address length )
  2swap drop r> if negate then true ;

: text>r ( address length -- r true | false )
  0 0 digits 2!  0 places !  0 digit-count !  0 after-point? !
  take-sign drop >r
  take-digits  [char] . take after-point? !  take-digits
  take-exponent                         ( address length n flag )
  digit-count @ 0<> and  swap >r        ( address length flag )
  swap 0= and swap drop                 \ there must be nothing left
  r> r> rot 0= if 2drop false exit then ( n minus? )
  >r places @ + -99 max 99 min
  digits 2@ squeeze normal rot scale
  r> minus and join true ;

\ Spaces, or nothing at all, count as zero.
: >float ( address length -- flag ) ( F: -- r | )
  begin dup if over c@ bl = else 0 then while skip-one repeat
  dup 0= if 2drop 0 >f true exit then
  base @ >r decimal text>r r> base !
  dup if swap >f then ;

\ Forth gives us each name that it does not know. In base 10, if it has an E in it and is a
\ number, put the number on the stack, or compile it. If not, do what was done before.
not-found @ constant when-not-float
: has-e? ( address length -- flag )
  0 rot rot 0 ?do dup i + c@ bl or [char] e = if swap drop true swap then loop drop ;
: maybe-float ( address length -- )
  2dup has-e? base @ 10 = and if
    2dup text>r if rot rot 2drop >f state @ if postpone fliteral then exit then
  then
  when-not-float execute ;
' maybe-float not-found !

\ --- Printing a number

\ Round U times 2^E to the nearest whole number. If it needs more than a cell, give the
\ largest number.
hex
: nearest ( u e -- n )
  dup 0> if 2drop -1 exit then
  negate ?dup 0= if exit then
  dup 1f > if 2drop 0 exit then
  2dup rshift >r  20 swap - lshift      ( fraction )
  r@ 1 and or 80000000 swap u<  r> swap - ;
decimal

\ The first LENGTH digits of R, as a whole number, if 10^PLACE is the next power of ten
\ above it.
: leading ( r place length -- n ) swap - >r split r> scale nearest ;
: largest ( length -- n ) 1 swap 0 ?do 10 * loop ;     \ 10 to the power LENGTH

\ Find that power. The power of 2 is E + 31, and there are 1233 powers of ten for every 4096
\ powers of 2. That can be one too small, and then there is a digit too many.
: 10s-place ( r -- place ) split swap drop 31 + 1233 m* 4096 fm/mod swap drop 1+ ;
: decimal-parts ( r length -- n place )
  over zero? if 2drop 0 1 exit then
  >r dup 10s-place                      ( r place )
  2dup r@ leading dup r@ largest u< 0= if drop 1+ 2dup r@ leading then
  r> drop rot drop swap ;

\ A single-precision number has no more than 9 useful digits, so any others are 0.
: represent ( address length -- place minus? ok? ) ( F: r -- )
  2dup [char] 0 fill
  9 min  f> dup 0< >r  dup special? 0= >r  rabs
  swap dup >r decimal-parts             ( address n place )
  r> swap >r swap                       ( address length n )
  0 <# rot 0 ?do # loop #>              ( address text length )
  rot swap move
  r> r> r> swap ;

\ PRECISION is how many digits to show.
variable digits-shown  7 digits-shown !
: precision ( -- n ) digits-shown @ ;
: set-precision ( n -- ) 1 max 9 min digits-shown ! ;

\ Get the digits ready in SHOWN. Leave out any zeros at the end.
create shown 9 allot
: get-digits ( r -- place length )
  rabs >f shown precision represent 2drop
  precision begin dup if dup 1- shown + c@ [char] 0 = else 0 then while 1- repeat ;

\ There may be zeros before the digits, as in 0.001, or after them, as in 1000.
: show-digit ( n length -- ) over > if shown + c@ else drop [char] 0 then emit ;
: show-fixed ( place length -- )
  over 1 < if
    ." 0." over negate 0 ?do [char] 0 emit loop
    shown swap type drop
  else
    over 0 ?do i over show-digit loop  [char] . emit
    swap 2dup > if shown over + rot rot - type else 2drop then
  then ;

: show-exponent ( n -- ) [char] E emit  dup abs 0 <# #s rot sign #> type ;
: show-scientific ( place length -- ) 1 swap show-fixed 1- show-exponent ;

\ Engineers like exponents that are multiples of 3, as in milli, kilo and mega.
: show-engineering ( place length -- )
  over 1- s>d 3 fm/mod swap drop 3 *    ( place length exponent )
  rot over - rot show-fixed show-exponent ;

: show ( r word -- )
  >r  dup nan? if r> 2drop ." nan " exit then
  dup 0< if [char] - emit then
  dup special? if r> 2drop ." inf " exit then
  get-digits r> execute space ;
: f. ( F: r -- ) f> ['] show-fixed show ;
: fs. ( F: r -- ) f> ['] show-scientific show ;
: fe. ( F: r -- ) f> ['] show-engineering show ;

\ --- Answers for ENVIRONMENT?

get-current environment set-current
true constant floating
most-floats constant floating-stack
hex : max-float ( F: -- r ) 7f7fffff >f ; decimal
set-current
