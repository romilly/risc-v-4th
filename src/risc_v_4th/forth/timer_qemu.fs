
\ The timer of the computer that QEMU pretends to be. It counts up all the time, 10
\ million times a second.
hex
: timer ( -- n ) 0200bff8 @ ;
decimal
10000 constant ticks-per-millisecond
