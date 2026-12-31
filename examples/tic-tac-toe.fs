\ Tic-tac-toe, or noughts and crosses, for one or two people. It needs no display.
\
\ Load this, then type NEW-GAME. The squares have numbers from 1 to 9, so 5 PLAY puts a
\ mark in the middle. Type ONE-PLAYER first to play against the Pico, or TWO-PLAYERS to
\ go back to two people.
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

: opponent ( -- mark ) player @ cross = if nought else cross then ;

\ Use CAN-PLAY? first. Only the player who has just moved can have won.
: make-move ( square -- )
  player @ swap square c!  1 moves +!
  player-has-won? if player @ winner ! else opponent player ! then ;

\ --- The Pico's moves

\ The person is always X, and goes first.
variable pico-plays  0 pico-plays !
: one-player ( -- ) -1 pico-plays ! ;
: two-players ( -- ) 0 pico-plays ! ;
: pico-to-play? ( -- flag )
  pico-plays @  player @ nought = and  game-over? 0= and ;

\ Would this mark win in an empty square? Put it there, look, and take it away again.
: would-win? ( mark square -- flag )
  player @ >r
  swap player !  square  player @ over c!  player-has-won?  bl rot c!
  r> player ! ;
: winning-square ( mark -- square | 0 )
  10 1 do
    i can-play? if dup i would-win? if drop i unloop exit then then
  loop drop 0 ;

\ The middle square is in 4 lines, each corner is in 3, and the others are in 2.
create favourites 5 c,  1 c, 3 c, 7 c, 9 c,  2 c, 4 c, 6 c, 8 c,
: favourite-square ( -- square )
  0 9 0 do drop favourites i + c@ dup can-play? if leave then loop ;

\ Win if possible. If not, stop the other player from winning. If neither can win now,
\ take a favourite. This does not look any further ahead, so a person can beat it.
: best-square ( -- square )
  player @ winning-square ?dup if exit then
  opponent winning-square ?dup if exit then
  favourite-square ;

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
: pico-answers ( -- )
  pico-to-play? if best-square  cr ." The Pico plays " dup .  make-move then ;
: play ( square -- )
  dup can-play? if make-move pico-answers show-board
  else drop ." You cannot play there. " then
  show-result ;
