\ Show text on the 3.5 inch display, with 20 lines of 40 characters.
\
\ Load screen-text.fs, then tft.fs, and then this. Then type TFT-ON, and the display
\ shows everything that Forth shows. TFT-OFF ends that.
decimal
40 20 screen-size

\ A colour is a number from 0 to 7: 4 for red, 2 for green and 1 for blue, added up.
0 constant black  1 constant blue  2 constant green  4 constant red  7 constant white
variable ink  white ink !
variable paper  black paper !
: tft-colours ( ink paper -- ) paper ! ink ! all-changed ;

\ In this format, a byte is two pixels side by side, with 3 bits for each. The letters
\ are twice the size of their shapes, so one byte is one pixel of a shape. A row of
\ the display is 40 letters, and each has 5 bytes and a gap.
create tft-pixels 240 allot
variable next-pixel
variable shape-row                  \ which row of the shapes is being sent
: put-pixel ( flag -- )
  if ink else paper then @ 9 * next-pixel @ c!  1 next-pixel +! ;
: put-letter ( char -- )
  shape-of 5 0 do dup i + c@ shape-row @ rshift 1 and put-pixel loop drop
  0 put-pixel ;

\ Send each row twice, because the letters are twice as tall too.
: send-shape-row ( address -- )
  tft-pixels next-pixel !  40 0 do dup i + c@ put-letter loop drop
  tft-pixels 240 spi-write  tft-pixels 240 spi-write ;

hex
: tft-text-start ( -- )
  tft-start  3a tft-command 1 tft-data spi-end  screen-clear ;
: choose-line ( line -- )
  2a tft-command 0 tft-width 1- tft-range spi-end
  2b tft-command 10 * dup 0f + tft-range spi-end ;
: draw-line ( line -- )
  dup choose-line  screen-line
  2c tft-command  8 0 do i shape-row ! dup send-shape-row loop drop  spi-end ;
: draw-changed-line ( -- ) take-changed-line if draw-line then ;

\ The timer must not draw while the program is talking to an SPI device. The pin that
\ selects the device is low then. Register 10 of the pins says which are high.
: spi-free? ( -- flag ) sio 10 + @ spi-selected @ pin-bit and 0= 0= ;
decimal
: draw-if-spi-free ( -- )
  spi-free? if spi-selected @ draw-changed-line spi-selected ! then ;

\ Show everything that Forth shows, from now on. This uses EVERY.
: look-after-tft ( -- ) take-output draw-if-spi-free ;
: tft-on ( -- ) timer-off tft-text-start  ['] look-after-tft 10 every ;
: tft-off ( -- ) timer-off ;
