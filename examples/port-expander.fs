\ Use an MCP23S17, which gives a Pico 16 more pins, over SPI. It needs version 0.2.20 of
\ Forth, or later.
\
\ With the notch at the top, pin 1 is at the top left. Connect these pins of the chip:
\   9 (VDD) and 18 (RESET)        to 3V3
\   10 (VSS), 15, 16 and 17       to GND
\   11 (CS) to GP12    12 (SCK) to GP10    13 (SI) to GP11    14 (SO) to GP8
\
\ Load this, then type EXPANDER-START and EXPANDER-TEST.
hex
0c constant expander-pin            \ GP12 selects it

\ The chip's registers have numbers. These are for its first 8 pins, GPA0 to GPA7. Add 1
\ for the other 8, GPB0 to GPB7. Each pin has a bit.
00 constant expander-inputs         \ 1 makes a pin an input, and 0 an output
0c constant expander-pull-ups       \ 1 pulls an input high
12 constant expander-pins           \ how the pins are, or how they should be

\ A message has three bytes: 40 to write or 41 to read, then the register, then its
\ contents.
: expander! ( byte register -- )
  expander-pin spi-begin
  40 spi-transfer drop  spi-transfer drop  spi-transfer drop  spi-end ;
: expander@ ( register -- byte )
  expander-pin spi-begin
  41 spi-transfer drop  spi-transfer drop  0 spi-transfer  spi-end ;
decimal

: expander-start ( -- ) spi-start-up expander-pin spi-device ;

\ Write every number to a register, and read it again. Nothing needs to be connected to
\ the chip's 16 pins. They become outputs for a moment, so nothing should drive them.
: comes-back? ( byte -- flag )
  dup expander-inputs expander!  expander-inputs expander@
  2dup = if 2drop -1 exit then
  ." Sent " swap . ." but " . ." came back. " 0 ;
: expander-test ( -- )
  256 0 do i comes-back? 0= if unloop exit then loop
  ." The expander works. " ;
