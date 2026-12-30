\ Show text on the 3.5 inch display, with 20 lines of 40 characters. Medium letters give
\ 20 lines of 68, which is wide enough for a block. Small ones give 40 lines of 80.
\
\ Load screen-text.fs, then tft.fs, and then this. Then type TFT-ON, and the display
\ shows everything that Forth shows. TFT-OFF ends that. LARGE-LETTERS, MEDIUM-LETTERS
\ and SMALL-LETTERS change the size, and clear the screen.
decimal
40 20 screen-size

\ A colour is a number from 0 to 7: 4 for red, 2 for green and 1 for blue, added up.
0 constant black  1 constant blue  2 constant green  4 constant red  7 constant white
variable ink  white ink !
variable paper  black paper !
: tft-colours ( ink paper -- ) paper ! ink ! all-changed ;

\ Large letters are twice the size of their shapes, and small ones are the same size.
\ Medium ones are as wide as small ones, and nearly as tall as large ones.
: large? ( -- flag ) screen-columns @ 40 = ;
: medium? ( -- flag ) screen-columns @ 68 = ;
: small? ( -- flag ) screen-columns @ 80 = ;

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
: put-two ( shape column -- )
  2dup 1+ shape-pixel >r  shape-pixel r> put-pixels ;
: put-small-letter ( shape -- )
  dup 0 put-two  dup 2 put-two  4 shape-pixel 0 put-pixels ;

\ A medium letter has a gap of 2 pixels, so it is 7 wide, and two letters take 7 bytes.
\ The second letter begins in the middle of a byte, after the gap.
: put-medium-pair ( left-shape right-shape -- )
  swap put-small-letter
  0 over 0 shape-pixel put-pixels  dup 1 put-two  3 put-two  0 0 put-pixels ;

\ Adding 128 to a character on the screen puts a cursor on it. Then its pixels change
\ places with the ones round them.
create cursor-shape 5 allot
: with-cursor ( shape -- address )
  5 0 do dup i + c@ 255 xor  cursor-shape i + c! loop drop  cursor-shape ;
: shape-on-tft ( char -- address )
  dup 127 > if 127 and shape-of with-cursor else shape-of then ;

\ The letters leave 4 pixels of each row. Put those first, as a margin, because the edge
\ of the display makes letters that touch it hard to read.
: put-medium-letters ( address -- )
  0 0 put-pixels 0 0 put-pixels
  68 0 do
    dup i + dup c@ shape-on-tft  swap 1+ c@ shape-on-tft  put-medium-pair
  2 +loop drop ;
: put-letters ( address -- )
  medium? if put-medium-letters exit then
  screen-columns @ 0 do
    dup i + c@ shape-on-tft  large? if put-large-letter else put-small-letter then
  loop drop ;

\ How many times to send each row of the shapes. A medium letter would be 14 pixels tall
\ if every row were sent twice. So send its top and bottom rows once, which makes it 12,
\ and then send row 8, which is empty, to leave a gap between the lines.
: shape-rows ( -- n ) medium? if 9 else 8 then ;
: copies ( -- n )
  small? if 1 exit then
  medium? shape-row @ dup 0= swap 6 = or and if 1 else 2 then ;
: send-shape-row ( address -- )
  tft-pixels next-pixels !  put-letters
  copies 0 do tft-pixels 240 spi-write loop ;

hex
: tft-text-start ( -- )
  tft-start  3a tft-command 1 tft-data spi-end  screen-clear ;
: letter-height ( -- pixels ) small? if 8 else 10 then ;
: choose-line ( line -- )
  2a tft-command 0 tft-width 1- tft-range spi-end
  2b tft-command letter-height * dup letter-height + 1- tft-range spi-end ;
: draw-line ( line -- )
  dup choose-line  screen-line
  2c tft-command  shape-rows 0 do i shape-row ! dup send-shape-row loop drop  spi-end ;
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
: medium-letters ( -- ) 68 20 ['] change-size critical ;
: large-letters ( -- ) 40 20 ['] change-size critical ;
