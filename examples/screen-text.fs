\ Shapes for letters, and the text that a screen should have. It draws nothing itself.
\ Load this before oled.fs or tft-text.fs, which do the drawing.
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

\ A character that has no shape is shown as a block, which is number 127.
: has-shape? ( char -- flag ) dup 31 > swap 127 < and ;
: shape-of ( char -- address ) dup has-shape? 0= if drop 127 then shape ;

\ --- The text on the screen

\ Drawing is slow, so Forth does not wait for it. This is the text that the screen
\ should have, and which of its lines have changed since they were drawn. There is room
\ for 800 characters, and for 31 lines.
create screen-text 800 allot
variable screen-columns
variable screen-lines
: screen-size ( columns lines -- ) screen-lines ! screen-columns ! ;

variable changed-lines              \ a bit for each line, with the top one lowest
variable screen-column
variable screen-row
: screen-line ( line -- address ) screen-columns @ * screen-text + ;
: has-changed ( line -- ) 1 swap lshift changed-lines @ or changed-lines ! ;
: all-changed ( -- ) 1 screen-lines @ lshift 1- changed-lines ! ;

: last-line ( -- line ) screen-lines @ 1- ;
: scroll ( -- )
  1 screen-line screen-text last-line screen-columns @ * move
  last-line screen-line screen-columns @ bl fill  all-changed ;
: next-row ( -- )
  0 screen-column !  screen-row @ last-line = if scroll else 1 screen-row +! then ;
: add-to-screen ( char -- )
  screen-column @ screen-columns @ = if next-row then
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
  screen-text screen-columns @ screen-lines @ * bl fill  all-changed
  0 screen-column ! 0 screen-row !  ignore-old-output ;

\ Give the highest line that has changed and -1, or 0 if there are none. The line no
\ longer counts as changed.
: lowest-line ( bits -- line )
  0 begin over 1 and 0= while 1+ swap 1 rshift swap repeat swap drop ;
: take-changed-line ( -- line -1 | 0 )
  changed-lines @ dup if
    lowest-line  1 over lshift invert changed-lines @ and changed-lines !  -1
  then ;
