\ Running a word when a pin changes. The chip can interrupt Forth when a pin falls from
\ high to low, or rises from low to high (section 9.5).

\ In these registers, each pin has 4 bits, so a cell is enough for 8 pins. The third of
\ the 4 is for falling, and the fourth is for rising. A change stays in CHANGES until 1
\ is written to its bit.
hex
pin-functions 230 + constant changes
pin-functions 248 + constant watched-changes        \ which ones interrupt Forth
pin-functions 278 + constant new-changes            \ those that are in both
4 constant falling
8 constant rising
decimal
: pin-cell ( pin registers -- address ) swap 3 rshift cells + ;
: change-bits ( pin bits -- bits ) swap 7 and 4 * lshift ;
: both-changes ( pin -- bits ) falling rising or change-bits ;

\ The word to run for each pin.
create pin-words 30 cells allot

\ Handlers can use these words too, so they must not be interrupted while they change a
\ register that other pins share. That is why they use CRITICAL.
: stop-watching ( pin -- )
  dup both-changes invert  swap watched-changes pin-cell
  dup @ rot and swap ! ;
: ignore-pin ( pin -- ) ['] stop-watching critical ;

: forget-changes ( pin -- ) dup both-changes swap changes pin-cell ! ;
: start-watching ( word pin bits -- )
  over stop-watching  over forget-changes
  over swap change-bits  over watched-changes pin-cell
  dup @ rot or swap !                       ( word pin )
  cells pin-words + ! ;
: when-pin-falls ( word pin -- ) falling ['] start-watching critical ;
: when-pin-rises ( word pin -- ) rising ['] start-watching critical ;

\ Forget the change before running the word. If the pin changes again meanwhile, that
\ makes another interrupt, so it is not missed.
: run-pin-word ( pin -- )
  dup new-changes pin-cell @  over both-changes and
  if dup forget-changes  cells pin-words + @ execute else drop then ;

\ This is what the interrupt runs. Other devices use the same interrupt, and USB does so
\ very often. Looking at every pin takes a while, so first see whether any has changed.
: pin-has-changed ( -- flag ) 0  4 0 do i cells new-changes + @ or loop ;
: run-pin-words ( -- )
  pin-has-changed if 30 0 do i run-pin-word loop then ;
' run-pin-words device-handler !
