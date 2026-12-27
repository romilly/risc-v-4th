
\ Waiting. TIMER goes back to 0 after its highest number, but subtracting still gives
\ the right number of ticks.
: one-millisecond ( -- )
  timer begin timer over - ticks-per-millisecond u< 0= until drop ;
: ms ( u -- ) begin dup while one-millisecond 1- repeat drop ;
