
\ The Pico's pins. Each is known by its GP number, from 0 to 29. GP0 and GP1 are the
\ serial port, so Forth stops answering if you change them.

\ In these registers, each pin has a bit. Writing 1 to it does what the name says, and
\ writing 0 does nothing, so the other pins are left alone (section 3.1.11).
hex
sio 04 + constant levels
sio 18 + constant set-high
sio 20 + constant set-low
sio 28 + constant change-level
sio 38 + constant make-output
sio 40 + constant make-input
: pin-bit ( pin -- bits ) 1 swap lshift ;

: pin-high ( pin -- ) pin-bit set-high ! ;
: pin-low ( pin -- ) pin-bit set-low ! ;
: pin-toggle ( pin -- ) pin-bit change-level ! ;
: pin-read ( pin -- flag ) pin-bit levels @ and 0= 0= ;

\ These registers choose which part of the chip uses a pin, and how. Each pin has two
\ cells in the first group and one in the second (sections 9.11.1 and 9.11.3).
40028000 constant pin-functions
40038000 constant pads
: connect-to-sio ( pin -- ) 5 swap 2 * 1+ cells pin-functions + ! ;
: set-pad ( bits pin -- ) 1+ cells pads + ! ;

\ The bits for a pad: 40 lets the chip read the pin, 10 is for medium strength, 8 pulls
\ the pin high, and 2 ignores electrical noise. An input is pulled high so that a button
\ only needs to connect it to ground.
: pin-output ( pin -- )
  dup connect-to-sio  dup pin-bit make-output !  52 swap set-pad ;
: pin-input ( pin -- )
  dup connect-to-sio  dup pin-bit make-input !  5a swap set-pad ;
decimal
