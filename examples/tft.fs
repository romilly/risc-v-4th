\ Use a 3.5 inch SPI display with 480 by 320 pixels and an ILI9488 chip, such as the
\ MSP3520. It needs version 0.2.20 of Forth, or later.
\
\ Connect these pins of the display:
\   VCC and LED to 3V3     GND to GND            RESET to GP6     DC/RS to GP7
\   SDO(MISO) to GP8       CS to GP9             SCK to GP10      SDI(MOSI) to GP11
\
\ Load this, then type TFT-START and TFT-TEST.
6 constant tft-reset
7 constant tft-dc                   \ low for a command, and high for what follows it
9 constant tft-pin                  \ selects the display
480 constant tft-width
320 constant tft-height

\ Each conversation is a command, then perhaps some data, and then SPI-END. Select the
\ display first, so that nothing else uses it once the pin DC has changed.
: tft-command ( command -- )
  tft-pin spi-begin  tft-dc pin-low  spi-transfer drop  tft-dc pin-high ;
: tft-data ( byte -- ) spi-transfer drop ;
: tft-simple ( command -- ) tft-command spi-end ;

hex
\ Show which chip this is, in hexadecimal. The last two numbers should be 94 88. If
\ they are all FF, the display did not answer, but it may still show pictures. The chip
\ can be read at 6 MHz, and written at 20, which is 14 here.
: tft-id ( -- )
  6 spi-speed  d3 tft-command  base @ hex
  4 0 do 0 spi-transfer . loop
  base !  spi-end  14 spi-speed ;

: tft-start ( -- )
  spi-start-up  tft-pin spi-device  tft-dc pin-output  tft-reset pin-output
  tft-reset pin-low 1 ms tft-reset pin-high 78 ms
  14 spi-speed
  01 tft-simple 78 ms                   \ start again
  11 tft-simple 78 ms                   \ stop sleeping
  3a tft-command 66 tft-data spi-end    \ 3 bytes for each pixel
  36 tft-command 28 tft-data spi-end    \ wide, not tall, with blue sent last
  29 tft-simple ;                       \ show the picture

\ Choose part of the screen, then send its pixels from left to right and top to bottom.
: tft-range ( first last -- )
  swap dup 8 rshift tft-data ff and tft-data  dup 8 rshift tft-data ff and tft-data ;
: tft-whole-screen ( -- )
  2a tft-command 0 tft-width 1- tft-range spi-end
  2b tft-command 0 tft-height 1- tft-range spi-end ;
decimal

\ Each pixel has a byte for red, one for green and one for blue, from 0 to 255.
create tft-row tft-width 3 * allot
: tft-fill ( red green blue -- )
  tft-row tft-width 3 * + tft-row do
    2 pick i c!  over i 1+ c!  dup i 2 + c!
  3 +loop 2drop drop
  tft-whole-screen
  44 tft-command
  tft-height 0 do tft-row tft-width 3 * spi-write loop  spi-end ;

: tft-test ( -- )
  255 0 0 tft-fill 500 ms  0 255 0 tft-fill 500 ms  0 0 255 tft-fill 500 ms
  255 255 255 tft-fill ;
