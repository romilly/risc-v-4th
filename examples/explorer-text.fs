\ Show text anywhere on the Pimoroni Explorer's display, in any size.
\
\ Load explorer-display.fs, then screen-text.fs, which has the shapes of the letters, and
\ then this. Then type LCD-START and TEXT-TEST.
decimal

\ In size 1, each letter is 6 pixels wide and 8 tall, with the gaps round it. In size 2 it
\ is twice as wide and twice as tall, and so on. LCD-COLOUR makes the colours.
variable lcd-size  2 lcd-size !
variable lcd-ink  255 255 255 lcd-colour lcd-ink !
variable lcd-paper  0 lcd-paper !
: letter-width ( -- pixels ) lcd-size @ 6 * ;
: letter-height ( -- pixels ) lcd-size @ 8 * ;

\ A shape is 5 bytes, one for each column, with the top row in the lowest bit. Column 5 is
\ the gap before the next letter.
: dot? ( shape row column -- flag )
  dup 5 = if 2drop drop 0 exit then
  rot + c@ swap rshift 1 and ;
: dot-colour ( flag -- colour ) if lcd-ink else lcd-paper then @ ;

\ Each dot in a shape becomes a square. So each row is sent several times, and has several
\ pixels for each dot.
: send-row ( shape row -- )
  6 0 do 2dup i dot? dot-colour  lcd-size @ lcd-pixels loop 2drop ;
: send-shape ( shape -- )
  8 0 do  lcd-size @ 0 do dup j send-row loop  loop drop ;
: lcd-letter ( char left top -- )
  letter-width letter-height lcd-start-area  shape-of send-shape  lcd-end ;

\ The text must fit on the screen. It does not start new lines.
: lcd-text ( address length left top -- )
  2swap over + swap ?do               \ I is the address of a letter
    2dup i c@ rot rot lcd-letter
    swap letter-width + swap          \ the next one is further to the right
  loop 2drop ;

\ An example: part of a game of tic-tac-toe. Each square is 80 pixels wide.
: draw-grid ( -- )
  255 255 255 lcd-colour
  dup 78 0 4 240 lcd-rectangle  dup 158 0 4 240 lcd-rectangle
  dup 0 78 240 4 lcd-rectangle      0 158 240 4 lcd-rectangle ;
: text-test ( -- )
  0 0 0 lcd-fill  draw-grid  0 lcd-paper !
  8 lcd-size !
  255 0 0 lcd-colour lcd-ink !  s" X" 20 12 lcd-text  s" X" 100 92 lcd-text
  0 255 0 lcd-colour lcd-ink !  s" O" 180 12 lcd-text
  255 255 255 lcd-colour lcd-ink !
  2 lcd-size !  s" O to" 248 8 lcd-text  s" play" 248 28 lcd-text
  1 lcd-size !  s" size 1" 248 60 lcd-text  2 lcd-size ! ;
