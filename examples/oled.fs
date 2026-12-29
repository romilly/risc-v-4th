\ Use Seeed's Grove OLED Display 1.12", version 2, which has 128 by 128 pixels.
\
\ Load this, then type OLED-START and OLED-TEST. Its chip is an SH1107G. The numbers of
\ its commands are from the chip's datasheet, and the settings are from the panel's.
hex
3c constant oled                    \ its address, which I2C-SCAN shows

\ The first byte of a message says what the others are: 0 for commands, 40 for pixels.
create oled-settings
  00 c,
  ae c,                             \ off, while it is being set up
  d5 c, 50 c,                       \ how fast it draws the screen
  20 c,                             \ write along a page
  81 c, 80 c,                       \ how bright it is
  a0 c, c0 c,                       \ which way up it is
  a4 c, a6 c,                       \ show the memory: 1 is a bright pixel
  ad c, 80 c,                       \ the board makes the voltage for the pixels
  d9 c, 1f c,  db c, 27 c,          \ times and voltages that suit the panel
  dc c, 00 c,                       \ begin with the first line
here oled-settings - constant oled-settings-length

\ The screen is 16 pages, one below another. A page has 128 bytes, and each byte is 8
\ pixels, one below another. So a place on the screen is a column and a page. The
\ chip takes the column in two parts, with 4 bits in the first.
create place-commands 4 allot
: oled-place ( column page -- )
  b0 + place-commands 1+ c!
  dup 0f and place-commands 2 + c!
  4 rshift 10 + place-commands 3 + c!
  0 place-commands c!  place-commands 4 oled i2c-write ;

\ Send the same byte many times, from here to the right.
create pixels 81 allot
: oled-repeat ( byte count -- )
  pixels over 1+ 3 pick fill
  40 pixels c!  pixels swap 1+ oled i2c-write  drop ;

: oled-clear ( -- ) 10 0 do 0 i oled-place  0 80 oled-repeat loop ;

create turn-on 00 c, af c,
: oled-start ( -- )
  i2c-start-up
  oled-settings oled-settings-length oled i2c-write
  oled-clear  turn-on 2 oled i2c-write ;

\ This bar should be at the top, from the left edge to the middle.
: oled-test ( -- ) 0 0 oled-place  ff 40 oled-repeat ;
decimal
