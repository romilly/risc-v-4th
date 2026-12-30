\ Show text on the 3.5 inch display, with 20 lines of 40 characters, or 40 lines of 80.
\
\ Load screen-text.fs, then tft.fs, and then this. Then type TFT-ON, and the display
\ shows everything that Forth shows. TFT-OFF ends that. SMALL-LETTERS and LARGE-LETTERS
\ change the size, and clear the screen.
decimal
40 20 screen-size

\ A colour is a number from 0 to 7: 4 for red, 2 for green and 1 for blue, added up.
0 constant black  1 constant blue  2 constant green  4 constant red  7 constant white
variable ink  white ink !
variable paper  black paper !
: tft-colours ( ink paper -- ) paper ! ink ! all-changed ;

\ The letters are twice the size of their shapes, unless they are small.
: large? ( -- flag ) screen-columns @ 40 = ;

\ In this format, a byte is two pixels side by side, with 3 bits for each. Each letter
\ has 5 columns of pixels, and then a gap. A small letter takes 3 bytes of each row.
create tft-pixels 240 allot
variable next-pixels
variable shape-row                  \ which row of the shapes is being sent
: colour-of ( flag -- colour ) if ink else paper then @ ;
: put-pixels ( left-flag right-flag -- )
  colour-of swap colour-of 8 * + next-pixels @ c!  1 next-pixels +! ;
: shape-pixel ( shape column -- flag ) + c@ shape-row @ rshift 1 and ;
: put-large-letter ( shape -- )
  5 0 do dup i shape-pixel dup put-pixels loop drop  0 0 put-pixels ;
: put-small-letter ( shape -- )
  dup 0 shape-pixel over 1 shape-pixel put-pixels
  dup 2 shape-pixel over 3 shape-pixel put-pixels
  4 shape-pixel 0 put-pixels ;
: put-letter ( char -- )
  shape-of large? if put-large-letter else put-small-letter then ;

\ Send each row of large letters twice, because they are twice as tall too.
: send-shape-row ( address -- )
  tft-pixels next-pixels !
  screen-columns @ 0 do dup i + c@ put-letter loop drop
  tft-pixels 240 spi-write  large? if tft-pixels 240 spi-write then ;

hex
: tft-text-start ( -- )
  tft-start  3a tft-command 1 tft-data spi-end  screen-clear ;
: letter-height ( -- pixels ) large? if 10 else 8 then ;
: choose-line ( line -- )
  2a tft-command 0 tft-width 1- tft-range spi-end
  2b tft-command letter-height * dup letter-height + 1- tft-range spi-end ;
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

\ The timer must not draw or scroll when only some of this has changed.
: change-size ( columns lines -- ) screen-size screen-clear ;
: small-letters ( -- ) 80 40 ['] change-size critical ;
: large-letters ( -- ) 40 20 ['] change-size critical ;
