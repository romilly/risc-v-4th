
\ Waiting. Each millisecond starts where the last one ended, not where Forth next looked at
\ the timer. So if an interrupt takes some of the time, the whole wait is still right.
\ TIMER goes back to 0 after its highest number, but subtracting still gives the right
\ number of ticks.
: one-millisecond ( start -- end )
  begin timer over - ticks-per-millisecond u< 0= until ticks-per-millisecond + ;
: ms ( u -- ) timer swap begin dup while swap one-millisecond swap 1- repeat 2drop ;
