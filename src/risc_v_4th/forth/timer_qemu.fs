
\ The timer of the computer that QEMU pretends to be. It counts up all the time, 10
\ million times a second.
hex
: timer ( -- n ) 0200bff8 @ ;
: timer-high ( -- n ) 0200bffc @ ;  \ how many times it has gone back to 0
02004000 constant wake-time         \ two cells: when to interrupt, low cell first
decimal
10000 constant ticks-per-millisecond
