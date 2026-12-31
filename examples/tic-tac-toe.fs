\ Tic-tac-toe, or noughts and crosses, for two people. It needs no display.
\
\ Load this, then type NEW-GAME. The squares have numbers from 1 to 9, so 5 PLAY puts a
\ mark in the middle.
decimal

\ --- The rules. Nothing here shows anything, so a display can use these words too.

\ Each square is a byte: an X, an O, or a space if it is empty.
create squares 9 allot
: square ( number -- address ) 1- squares + ;

char X constant cross
char O constant nought
variable player                     \ whose turn it is: CROSS or NOUGHT
variable winner                     \ who has won, or 0
variable moves                      \ how many there have been

: clear-game ( -- )
  squares 9 bl fill  cross player !  0 winner !  0 moves ! ;

\ The squares in each line that wins: across, then down, then from corner to corner.
create lines
1 c, 2 c, 3 c,  4 c, 5 c, 6 c,  7 c, 8 c, 9 c,
1 c, 4 c, 7 c,  2 c, 5 c, 8 c,  3 c, 6 c, 9 c,
1 c, 5 c, 9 c,  3 c, 5 c, 7 c,

: player-has? ( square -- flag ) square c@ player @ = ;
: whole-line? ( line -- flag )      \ LINE is from 0 to 7
  3 * lines +
  dup c@ player-has?  over 1+ c@ player-has? and  swap 2 + c@ player-has? and ;
: player-has-won? ( -- flag )
  8 0 do i whole-line? if -1 unloop exit then loop 0 ;

: game-over? ( -- flag ) winner @ 0= 0=  moves @ 9 =  or ;
: can-play? ( square -- flag )
  dup 1 <  over 9 > or  game-over? or if drop 0 exit then
  square c@ bl = ;

: next-player ( -- ) player @ cross = if nought else cross then player ! ;

\ Use CAN-PLAY? first. Only the player who has just moved can have won.
: make-move ( square -- )
  player @ swap square c!  1 moves +!
  player-has-won? if player @ winner ! else next-player then ;

\ --- Playing at the prompt

\ An empty square shows its number.
: show-square ( square -- )
  space  dup square c@  dup bl = if drop [char] 0 + else swap drop then emit ;
: show-row ( first-square -- )
  cr  dup show-square ."  |"  dup 1+ show-square ."  |"  2 + show-square ;
: show-board ( -- ) 1 show-row 4 show-row 7 show-row cr ;

: show-result ( -- )
  winner @ if winner @ emit ."  wins " exit then
  game-over? if ." Nobody wins " exit then
  player @ emit ."  to play " ;

: new-game ( -- ) clear-game show-board show-result ;
: play ( square -- )
  dup can-play? if make-move show-board else drop ." You cannot play there. " then
  show-result ;
