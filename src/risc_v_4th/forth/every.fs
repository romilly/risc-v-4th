\ Running a word at regular intervals. The processor interrupts whatever Forth is doing
\ when the timer reaches WAKE-TIME. Times are double numbers here, because one cell
\ would only be enough for a few seconds.

\ The time now. If the high cell changes while this reads the low one, try again.
: time-now ( -- low high )
  begin timer-high timer over timer-high = 0= while 2drop repeat swap ;

: before? ( low1 high1 low2 high2 -- flag )
  rot 2dup = if 2drop u< else swap u< >r 2drop r> then ;

\ Set the time of the next interrupt. While this changes one cell and then the other,
\ the time must not be too early, so make the low cell as high as possible first.
: wake-at ( low high -- )
  -1 wake-time !  wake-time cell+ !  wake-time ! ;

\ Allow the timer's interrupt, or do not. It has bit 7 of MIE, which is register 304.
hex
code allow-timer ( -- ) t0 80 li, zero t0 304 csrrs, end-code
code hold-timer ( -- ) t0 80 li, zero t0 304 csrrc, end-code
decimal

variable timer-word                 \ the word to run, or 0 to stop
create interval 2 cells allot       \ in ticks of the timer
create next-time 2 cells allot

\ Count from when the word should have run, so that small delays do not add up. If that
\ time has gone already, the word is slow. Then count from now, so that the program gets
\ some time too.
: set-next-time ( -- )
  next-time 2@ interval 2@ d+
  2dup time-now before? if 2drop time-now interval 2@ d+ then
  2dup next-time 2! wake-at ;

: timer-off ( -- ) hold-timer 0 timer-word ! ;

\ This is what the interrupt runs. If the word makes a mistake, Forth returns to the
\ prompt from there. So hold the timer until the word has finished, or the mistake would
\ be made again and again. The word can use TIMER-OFF to stop itself.
: run-timer-word ( -- )
  hold-timer timer-word @ execute
  timer-word @ if set-next-time allow-timer then ;
' run-timer-word timer-handler !

\ Run a word every so many milliseconds, and at least 1. The word must leave the stack
\ as it found it.
: every ( word milliseconds -- )
  timer-off
  dup 0= -                          \ change 0 to 1
  ticks-per-millisecond um* interval 2!
  timer-word !
  time-now next-time 2! set-next-time allow-timer ;
