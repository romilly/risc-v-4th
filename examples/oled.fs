\ Use Seeed's Grove OLED Display 1.12", version 2, which has 128 by 128 pixels.
\
\ Load this, then type OLED-START and OLED-TEST. It needs version 0.2.16 of Forth, or
\ later. The display's chip is an SH1107G. The numbers of its commands are from the
\ chip's datasheet, and the settings are from the panel's.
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

: clear-line ( line -- ) 0 swap oled-place  0 80 oled-repeat ;

\ Where the next character will go. There are 21 columns and 16 lines.
variable text-column
variable text-line
: oled-at ( column line -- ) text-line ! text-column ! ;
: oled-clear ( -- ) 10 0 do i clear-line loop  0 0 oled-at ;

create turn-on 00 c, af c,
: oled-start ( -- )
  i2c-start-up
  oled-settings oled-settings-length oled i2c-write
  oled-clear  turn-on 2 oled i2c-write ;

decimal

\ --- The shapes of the characters

\ A shape is 5 bytes, one for each column. The lowest bit is the pixel at the top.
create shapes 96 5 * allot  shapes 96 5 * erase
: shape ( char -- address ) 32 - 5 * shapes + ;

\ The shapes are drawn below, 12 on each row, with a space after each one. LETTERS says
\ which character is first. Each | reads one row of pixels, from the top down.
variable first-letter
variable row
: letters ( char -- ) first-letter ! 0 row ! ;
: add-pixel ( place -- )
  6 /mod first-letter @ + shape +         \ the column, in the shape of its character
  dup c@  1 row @ lshift  or swap c! ;
: | ( "row" -- )
  13 parse 0 ?do dup i + c@ [char] # = if i add-pixel then loop drop
  1 row +! ;

32 letters
|         #    # #   # #    #   ##  #  ##     #      #   #
|         #    # #   # #   #### ##  # #  #    #     #     #     #     #
|         #    # #  ##### # #      #  # #     #    #       #  # # #   #
|         #          # #   ###    #    #           #       #   ###  #####
|         #         #####   # #  #    # # #        #       #  # # #   #
|                    # #  ####  #  ## #  #          #     #     #     #
|         #          # #    #   #  ##  ## #          #   #
|
44 letters
|                       #  ###    #    ###   ###     #  #####   ##  #####
|                       # #   #  ##   #   # #   #   ##  #      #        #
|                      #  #  ##   #       #     #  # #  ####  #        #
|       #####         #   # # #   #      #    ##  #  #      # ####    #
|   ##               #    ##  #   #     #       # #####     # #   #  #
|   ##         ##   #     #   #   #    #    #   #    #  #   # #   #  #
|   #          ##   #      ###   ###  #####  ###     #   ###   ###   #
|  #
56 letters
|  ###   ###                 #         #     ###   ###   ###  ####   ###
| #   # #   #  ##    ##     #           #   #   # #   # #   # #   # #   #
| #   # #   #  ##    ##    #    #####    #      # # ### #   # #   # #
|  ###   ####             #               #    #  # # # ##### ####  #
| #   #     #  ##    ##    #    #####    #    #   # ### #   # #   # #
| #   #    #   ##    ##     #           #         #     #   # #   # #   #
|  ###   ##           #      #         #      #    ###  #   # ####   ###
|                    #
68 letters
| ###   ##### #####  ###  #   #  ###    ### #   # #     #   # #   #  ###
| #  #  #     #     #   # #   #   #      #  #  #  #     ## ## #   # #   #
| #   # #     #     #     #   #   #      #  # #   #     # # # ##  # #   #
| #   # ####  ####  # ### #####   #      #  ##    #     # # # # # # #   #
| #   # #     #     #   # #   #   #      #  # #   #     #   # #  ## #   #
| #  #  #     #     #   # #   #   #   #  #  #  #  #     #   # #   # #   #
| ###   ##### #      #### #   #  ###   ##   #   # ##### #   # #   #  ###
|
80 letters
| ####   ###  ####   #### ##### #   # #   # #   # #   # #   # #####  ###
| #   # #   # #   # #       #   #   # #   # #   # #   # #   #     #  #
| #   # #   # #   # #       #   #   # #   # #   #  # #   # #     #   #
| ####  #   # ####   ###    #   #   # #   # # # #   #     #     #    #
| #     # # # # #       #   #   #   # #   # # # #  # #    #    #     #
| #     #  #  #  #      #   #   #   #  # #  ## ## #   #   #   #      #
| #      ## # #   # ####    #    ###    #   #   # #   #   #   #####  ###
|
92 letters
| #      ###    #          #          #               #         ##
| #        #   # #          #         #               #        #
|  #       #  #   #              ###  ####   ###   ####  ###  ####   ####
|   #      #                        # #   # #     #   # #   #  #    #   #
|    #     #                     #### #   # #     #   # #####  #    #   #
|     #    #                    #   # #   # #     #   # #      #     ####
|     #  ###        #####        #### ####   ###   ####  ###   #        #
|                                                                    ###
104 letters
| #       #      #  #      ##
| #                 #       #
| ####   ##     ##  #  #    #   ## #  ####   ###  ####   #### # ##   ####
| #   #   #      #  # #     #   # # # #   # #   # #   # #   # ##  # #
| #   #   #      #  ##      #   # # # #   # #   # #   # #   # #      ###
| #   #   #      #  # #     #   # # # #   # #   # ####   #### #         #
| #   #  ###  #  #  #  #   ###  # # # #   #  ###  #         # #     ####
|              ##                                 #         #
116 letters
|  #                                           ##   #   ##          #####
|  #                                          #     #     #         #####
| ####  #   # #   # #   # #   # #   # #####   #     #     #    #  # #####
|  #    #   # #   # # # #  # #  #   #    #   #      #      #  # # # #####
|  #    #   # #   # # # #   #   #   #   #     #     #     #   #  #  #####
|  #    #   #  # #  # # #  # #   ####  #      #     #     #         #####
|   ##   ####   #    # #  #   #     # #####    ##   #   ##          #####
|                                ###

\ --- Text

\ A character that has no shape is shown as a block, which is number 127.
: has-shape? ( char -- flag ) dup 31 > swap 127 < and ;
create letter-message 64 c, 6 allot       \ 64 is for pixels, then 5 and a gap
: draw-letter ( char -- )
  dup has-shape? 0= if drop 127 then
  shape letter-message 1+ 5 move  0 letter-message 6 + c!
  text-column @ 6 * text-line @ oled-place
  letter-message 7 oled i2c-write ;

\ After the last line, begin again at the top. Clear each line before writing on it.
: oled-cr ( -- )
  0  text-line @ 1+ 15 and  oled-at  text-line @ clear-line ;
: oled-emit ( char -- )
  text-column @ 21 = if oled-cr then  draw-letter  1 text-column +! ;
: oled-type ( address length -- ) 0 ?do dup i + c@ oled-emit loop drop ;

\ Show every character.
: oled-test ( -- ) oled-clear 127 32 do i oled-emit loop ;

\ --- Showing everything that Forth shows

\ Drawing is slow, so Forth does not wait for it. This is the text that the screen
\ should have, with 21 characters for each line. The timer draws the lines that have
\ changed.
create screen-text 16 21 * allot
variable changed-lines              \ a bit for each line, with the top one lowest
variable screen-column
variable screen-row
: screen-line ( line -- address ) 21 * screen-text + ;
: has-changed ( line -- ) 1 swap lshift changed-lines @ or changed-lines ! ;
: all-changed ( -- ) 65535 changed-lines ! ;

: scroll ( -- )
  1 screen-line screen-text 15 21 * move  15 screen-line 21 bl fill  all-changed ;
: next-row ( -- )
  0 screen-column !  screen-row @ 15 = if scroll else 1 screen-row +! then ;
: add-to-screen ( char -- )
  screen-column @ 21 = if next-row then
  screen-row @ screen-line screen-column @ + c!
  screen-row @ has-changed  1 screen-column +! ;

\ 10 begins a new line, and 8 is Backspace. Other control characters have no effect.
: type-on-screen ( char -- )
  dup 10 = if drop next-row exit then
  dup 8 = if drop screen-column @ 1- 0 max screen-column ! exit then
  dup 31 > if add-to-screen else drop then ;

\ Forth keeps the last 255 characters that it has shown in a ring. Take the new ones.
variable next-output-place
: ignore-old-output ( -- ) output-end @ next-output-place ! ;
: take-output ( -- )
  begin next-output-place @ output-end @ <> while
    next-output-place @ output-buffer + c@ type-on-screen
    next-output-place @ 1+ 255 and next-output-place !
  repeat ;

: screen-clear ( -- )
  screen-text 16 21 * bl fill  all-changed
  0 screen-column ! 0 screen-row !  ignore-old-output ;

\ A line is 126 columns of pixels, and then 2 dark ones.
create line-message 64 c, 128 allot  line-message 1+ 128 erase
: add-shape ( char place -- )
  6 * line-message 1+ +  swap dup has-shape? 0= if drop 127 then
  shape swap 5 move ;
: draw-line ( line -- )
  dup screen-line 21 0 do dup i + c@ i add-shape loop drop
  0 swap oled-place  line-message 129 oled i2c-write ;

: lowest-line ( bits -- line )
  0 begin over 1 and 0= while 1+ swap 1 rshift swap repeat swap drop ;
: draw-changed-line ( -- )
  changed-lines @ dup if
    lowest-line  1 over lshift invert changed-lines @ and changed-lines !
    draw-line
  else drop then ;

\ The program may have chosen its device already, so choose that one again afterwards.
: draw-if-free ( -- )
  i2c-free? if i2c-device @ >r draw-changed-line r> i2c-talk-to then ;

\ OLED-ON shows everything that Forth shows, from now on. It uses EVERY.
: look-after-screen ( -- ) take-output draw-if-free ;
: oled-on ( -- )
  timer-off oled-start screen-clear  ['] look-after-screen 20 every ;
: oled-off ( -- ) timer-off ;
