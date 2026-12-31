\ Use the display on the Pimoroni Explorer. It has 320 by 240 pixels and an ST7789 chip,
\ and takes a byte at a time from 8 pins. Nothing needs to be connected.
\
\ Load this, then type LCD-START and LCD-TEST.
26 constant lcd-light
27 constant lcd-pin                 \ low to select the display
28 constant lcd-dc                  \ low for a command, and high for what follows it
30 constant lcd-write               \ the display takes a byte when this goes high
31 constant lcd-read                \ always high, because we never read the display
320 constant lcd-width
240 constant lcd-height

\ The data pins are GP32 to GP39. PIN-HIGH and PIN-LOW stop at 31, because later pins
\ have their own registers (RP2350 datasheet, section 3.1.11). GP32 is the lowest bit
\ there, so a byte can go to all 8 pins at once.
hex
sio 1c + constant data-high
sio 24 + constant data-low
sio 3c + constant data-output

: lcd-output ( pin -- ) dup pin-high pin-output ;
: lcd-start-pins ( -- )
  lcd-pin lcd-output  lcd-dc lcd-output  lcd-write lcd-output  lcd-read lcd-output
  lcd-light pin-low  lcd-light pin-output
  ff data-output !
  28 20 do i connect-to-sio  52 i set-pad loop ;   \ GP32 to GP39, as PIN-OUTPUT does

\ Each conversation is a command, then perhaps some data, and then LCD-END.
: lcd-data ( byte -- )
  lcd-write pin-low  ff data-low !  data-high !  lcd-write pin-high ;
: lcd-command ( command -- )
  lcd-pin pin-low  lcd-dc pin-low  lcd-data  lcd-dc pin-high ;
: lcd-end ( -- ) lcd-pin pin-high ;
: lcd-simple ( command -- ) lcd-command lcd-end ;

\ Choose part of the screen, then send its pixels from left to right and top to bottom.
\ Then use LCD-END. LEFT and TOP are the first column and row. They count from 0, at the
\ top left of the screen.
: lcd-cell ( n -- ) dup 8 rshift lcd-data  ff and lcd-data ;
: lcd-range ( first how-many command -- )
  lcd-command  over lcd-cell  + 1- lcd-cell  lcd-end ;
: lcd-start-area ( left top width height -- )
  >r swap >r  2a lcd-range  r> r> 2b lcd-range  2c lcd-command ;

\ Each pixel has 5 bits of red, 6 of green and 5 of blue, in two bytes. The numbers here
\ are from 0 to 255, so the lowest bits of each are lost.
: lcd-colour ( red green blue -- colour )
  3 rshift  swap fc and 3 lshift or  swap f8 and 8 lshift or ;
: lcd-whole-screen ( -- left top width height ) 0 0 lcd-width lcd-height ;

\ There are two ways to send the pixels. This one is easier to read.
: lcd-pixels-slowly ( colour how-many -- ) 0 do dup lcd-cell loop drop ;
: lcd-fill-slowly ( red green blue -- )
  lcd-colour  lcd-whole-screen lcd-start-area
  lcd-width lcd-height * lcd-pixels-slowly  lcd-end ;

\ This one is in machine code. It does the same as LCD-DATA for each byte: the write pin
\ goes low, the data pins change, and the write pin goes high. There must be at least one
\ pixel.
\
\ The display needs 66 nanoseconds for each byte, which is 10 ticks of the processor's
\ clock. An instruction takes at least one tick, so the loop needs 10 or more of them. It
\ would have 9, so two do nothing.
code lcd-pixels ( colour how-many -- )
  a2 0 psp lw,
  a1 a2 8 srli,                       \ a1 = the next byte, which is the high one
  a2 a2 ff andi,                      \ a2 = the one after that
  tos tos 1 slli,                     \ tos = how many bytes are left
  t2 sio li,
  t1 1 lcd-write lshift li,           \ the write pin's bit
  t0 ff li,                           \ the data pins' bits
label next-byte
  t1 20 t2 sw,                        \ the write pin goes low
  t0 24 t2 sw,                        \ every data pin goes low
  a1 1c t2 sw,                        \ and those with a 1 go high
  a3 a1 mv,                           \ change over a1 and a2
  a1 a2 mv,
  a2 a3 mv,
  t1 18 t2 sw,                        \ the write pin goes high, so the display takes it
  zero zero 0 addi,                   \ do nothing, twice
  zero zero 0 addi,
  tos tos -1 addi,
  tos to next-byte bnez,
  tos 4 psp lw,
  psp psp 8 addi,
end-code

\ Fill a rectangle, which must fit on the screen. LCD-COLOUR makes the colour. If the
\ width or height is 0, there is nothing to draw.
: lcd-rectangle ( colour left top width height -- )
  2dup min 1 < if 2drop 2drop drop exit then
  2dup * >r  lcd-start-area  r> lcd-pixels  lcd-end ;
: lcd-fill ( red green blue -- ) lcd-colour lcd-whole-screen lcd-rectangle ;

\ The 78s are 120 milliseconds. The display's chip needs that long to wake up.
: lcd-start ( -- )
  lcd-start-pins
  01 lcd-simple 78 ms                 \ start again
  11 lcd-simple 78 ms                 \ stop sleeping
  3a lcd-command 5 lcd-data lcd-end   \ 2 bytes for each pixel
  36 lcd-command 70 lcd-data lcd-end  \ wide, not tall
  21 lcd-simple                       \ without this, black would be white
  29 lcd-simple                       \ show the picture
  0 0 0 lcd-fill  lcd-light pin-high ;
decimal

: lcd-test ( -- )
  255 0 0 lcd-fill 500 ms  0 255 0 lcd-fill 500 ms  0 0 255 lcd-fill 500 ms
  255 255 255 lcd-fill ;
