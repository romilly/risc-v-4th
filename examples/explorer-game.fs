\ Tic-tac-toe on the Pimoroni Explorer, for two people, or for one against the Pico.
\
\ This needs five other files. Load explorer-display.fs, screen-text.fs, explorer-text.fs,
\ tic-tac-toe.fs, qwst-pad.fs and then this, or include explorer-all.fs with the FORTH
\ command. Then type TWO-PLAYERS or ONE-PLAYER, and EXPLORER-GAME. Ctrl-C stops it.
\
\ You can also play with a Qw/ST Pad, if it is connected before you start the game.
decimal

16 constant button-a                \ left
15 constant button-b                \ right
14 constant button-c                \ play in the chosen square
17 constant button-x                \ up
18 constant button-y                \ down
19 constant button-z                \ start a new game

0 constant black
255 255 255 lcd-colour constant white
0 0 128 lcd-colour constant dark-blue
96 96 96 lcd-colour constant grey
255 0 0 lcd-colour constant red
0 255 0 lcd-colour constant green

\ --- Drawing the squares

variable chosen                     \ the number of the square that would be played next

\ Squares are 80 pixels wide and tall, and the lines of the grid are at their edges.
: corner ( square -- left top ) 1- 3 /mod 80 * swap 80 * swap ;
: inside ( square distance -- left top )  \ move right and down from the corner
  >r corner r@ + swap r> + swap ;

: draw-mark ( square -- )
  8 lcd-size !
  dup square c@ cross = if red else green then lcd-ink !
  dup square c@  swap corner 12 + swap 20 + swap  lcd-letter ;
: empty? ( square -- flag ) square c@ bl = ;

\ The chosen square is blue if it is empty, or grey if it is taken.
: background ( square -- colour )
  dup chosen @ = 0= if drop black exit then
  empty? if dark-blue else grey then ;
: draw-square ( square -- )
  dup background lcd-paper !
  lcd-paper @ over 4 inside 72 72 lcd-rectangle
  dup empty? if drop else draw-mark then ;

\ --- The message on the right

: draw-result ( -- )
  black 240 0 80 48 lcd-rectangle
  2 lcd-size !  white lcd-ink !  black lcd-paper !
  winner @ if winner @ 244 8 lcd-letter  s" wins" 244 28 lcd-text exit then
  game-over? if s" Nobody" 244 8 lcd-text  s" wins" 244 28 lcd-text exit then
  player @ 244 8 lcd-letter  s"  to" 256 8 lcd-text  s" play" 244 28 lcd-text ;

variable has-pad  0 has-pad !
: draw-pad-help ( -- )
  s" On the pad:" 244 96 lcd-text   s" arrows move" 244 108 lcd-text
  s" A plays" 244 120 lcd-text      s" + new game" 244 132 lcd-text ;
: draw-help ( -- )
  1 lcd-size !  white lcd-ink !  black lcd-paper !
  has-pad @ if draw-pad-help then
  s" A left" 244 168 lcd-text   s" B right" 244 180 lcd-text
  s" C play" 244 192 lcd-text   s" X up" 244 204 lcd-text
  s" Y down" 244 216 lcd-text   s" Z new game" 244 228 lcd-text ;

: draw-game ( -- )
  0 0 0 lcd-fill  draw-grid
  10 1 do i draw-square loop  draw-result draw-help ;

\ --- What the buttons do

: new-explorer-game ( -- ) clear-game  5 chosen !  draw-game ;
: choose ( square -- ) chosen @ swap chosen !  draw-square  chosen @ draw-square ;

\ Going past an edge comes back at the opposite one. So 2 to the right is 1 to the left,
\ and going down 6 squares, or two rows, is going up one.
: move-right ( columns -- )
  chosen @ 1- 3 /mod  rot rot +  3 mod  swap 3 * +  1+ choose ;
: move-down ( squares -- ) chosen @ 1- +  9 mod  1+ choose ;

: play-in ( square -- ) dup make-move  draw-square  draw-result ;
\ The Pico answers after half a second, so that people see one move at a time.
: play-chosen ( -- )
  chosen @ can-play? if
    chosen @ play-in
    pico-to-play? if 500 ms best-square play-in then
  then ;

: press ( button -- )
  dup button-a = if 2 move-right then
  dup button-b = if 1 move-right then
  dup button-c = if play-chosen then
  dup button-x = if 6 move-down then
  dup button-y = if 3 move-down then
  button-z = if new-explorer-game then ;

\ --- Waiting for the buttons

\ The buttons are on GP14 to GP19. A pin is low while its button is down.
: start-buttons ( -- ) 20 14 do i pin-input loop ;

\ The pad's buttons do the same as the Explorer's.
: start-pad ( -- ) 20 i2c-pins i2c-start-up  pad-here? has-pad ! ;
: pad-button ( -- button | 0 )
  pad-buttons
  dup pad-left and if drop button-a exit then
  dup pad-right and if drop button-b exit then
  dup pad-a and if drop button-c exit then
  dup pad-up and if drop button-x exit then
  dup pad-down and if drop button-y exit then
  pad-plus and if button-z else 0 then ;

: pressed-button ( -- button | 0 )
  20 14 do i pin-read 0= if i unloop exit then loop
  has-pad @ if pad-button else 0 then ;
: wait-for-press ( -- button ) begin pressed-button ?dup until ;

\ Contacts bounce when they meet, and again when they part. So wait before looking, and
\ again after the button is up.
: wait-for-release ( -- ) begin 20 ms pressed-button 0= until  20 ms ;

: explorer-game ( -- )
  lcd-start start-buttons start-pad new-explorer-game
  begin wait-for-press press wait-for-release again ;
