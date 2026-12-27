
\ The Pico's timer. It is in a part of the chip called SIO, which is close to the
\ processors. Section numbers refer to the RP2350 datasheet.
hex
d0000000 constant sio

\ Turn the timer on, and make it count every tick of the processor's clock. That is 150
\ million times a second (section 3.1.8).
3 sio 1a4 + !
: timer ( -- n ) sio 1b0 + @ ;
: timer-high ( -- n ) sio 1b4 + @ ;         \ how many times it has gone back to 0
sio 1b8 + constant wake-time        \ two cells: when to interrupt, low cell first
decimal
150000 constant ticks-per-millisecond
