\ Read the buttons of Pimoroni's Qw/ST Pad, a small game controller that uses I2C. It
\ needs version 0.2.23 of Forth, or later.
\
\ Load this, then type I2C-START-UP. On a Pimoroni Explorer, type 20 I2C-PINS before that.
\ Then hold a button down, and type PAD-BUTTONS . to see its number.
hex
21 constant pad

\ Each button has a bit. Add these numbers up for several buttons.
0002 constant pad-up      0004 constant pad-left     0800 constant pad-plus
0010 constant pad-down    0008 constant pad-right    0020 constant pad-minus
4000 constant pad-a       1000 constant pad-b
8000 constant pad-x       2000 constant pad-y

: pad-here? ( -- flag ) pad i2c-answers? ;

\ The pad has a chip with 16 pins. Registers 0 and 1 say which of them are high. A button
\ makes its pin low, so change every bit over. F83E keeps the bits that are for buttons,
\ because the others are for the lights.
: pad-buttons ( -- buttons )
  0 pad i2c@  1 pad i2c@ 8 lshift or  invert f83e and ;
: pad-pressed? ( buttons -- flag ) pad-buttons and 0= 0= ;
decimal
