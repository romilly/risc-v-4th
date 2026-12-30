\ Edit blocks on the 3.5 inch display, with a CardKB keyboard.
\
\ Load the files for TFT-COMPUTER first, and then this. Type TFT-COMPUTER, and then 2
\ EDIT, for example, to edit block 2. The arrows move the cursor, and what you type
\ goes in front of it. Backspace rubs out, and Enter goes to the next line. Esc leaves.
\
\ The timer does not run meanwhile. The editor asks for keys and draws the screen
\ itself, so the arrows and Esc can have a meaning here that they do not have at the
\ prompt.
decimal

\ The text is a copy, so leaving without keeping the changes does nothing to the block.
create edit-text 1024 allot
variable edit-block                 \ its number
variable edit-line                  \ where the cursor is: from 0 to 15
variable edit-column                \ and from 0 to 63
variable edit-changed
: edit-address ( column line -- address ) 64 * + edit-text + ;
: edit-place ( -- address ) edit-column @ edit-line @ edit-address ;
: rest-of-line ( -- length ) 63 edit-column @ - ;    \ after the cursor

\ --- The screen: a title, the 16 lines of the block, and a message at the bottom

: put-row ( address length row -- )
  dup has-changed screen-line  dup screen-columns @ bl fill  swap move ;
: message ( address length -- ) 19 put-row ;
: show-help ( -- )
  s" Arrows move. Backspace rubs out. Esc leaves." message ;
: show-title ( -- )
  s" block" 0 put-row  edit-block @ 0 <# #s #>  6 0 screen-line + swap move ;
: show-line ( line -- ) dup 0 swap edit-address 64 rot 2 + put-row ;
: show-cursor ( -- )
  edit-line @ show-line
  edit-line @ 2 + screen-line edit-column @ +  dup c@ 128 or swap c! ;
: show-block ( -- ) show-title  16 0 do i show-line loop  show-cursor  show-help ;

\ --- What the keys do

: move-to ( column line -- )
  edit-line @ show-line             \ without the cursor
  0 max 15 min edit-line !  0 max 63 min edit-column !  show-cursor ;
: move-by ( columns lines -- ) edit-line @ + swap edit-column @ + swap move-to ;
: next-line ( -- ) 0 edit-line @ 1+ move-to ;

\ Keep the last column empty, because Forth would join a word there to the first one on
\ the next line.
: room-in-line? ( -- flag )
  62 edit-line @ edit-address  dup c@ bl =  swap 1+ c@ bl = and
  edit-column @ 63 < and ;
: insert-character ( char -- )
  room-in-line? 0= if drop  s" This line is full." message  exit then
  edit-place dup 1+ rest-of-line move  edit-place c!
  -1 edit-changed !  1 0 move-by ;
: delete-character ( -- )
  edit-column @ 0= if exit then
  -1 0 move-by  edit-place dup 1+ swap rest-of-line move
  bl 63 edit-line @ edit-address c!
  -1 edit-changed !  show-cursor ;

: edit-key ( char -- )
  show-help
  dup has-shape? if insert-character exit then
  case
    180 of -1 0 move-by endof       \ the arrows: left, up, down and right
    181 of 0 -1 move-by endof
    182 of 0 1 move-by endof
    183 of 1 0 move-by endof
    13 of next-line endof
    8 of delete-character endof
  endcase ;

\ --- Starting and leaving

: draw-changes ( -- ) begin take-changed-line while draw-line repeat ;
: wait-for-key ( -- char )
  begin draw-changes  card-key? dup 0= while drop 10 ms repeat ;

: keep-changes ( -- )
  edit-text edit-block @ buffer 1024 move  update flush ;
: leave? ( -- flag )
  edit-changed @ 0= if -1 exit then
  s" Keep the changes? Press y or n, or another key to carry on." message
  wait-for-key
  dup [char] y = if drop keep-changes -1 exit then
  [char] n = if -1 exit then
  show-help 0 ;

: get-block ( block -- )
  dup block edit-text 1024 move  edit-block !
  0 edit-line !  0 edit-column !  0 edit-changed ! ;
: change-block ( -- )
  show-block  begin wait-for-key dup 27 = if drop leave? else edit-key 0 then until ;

\ Medium letters are the largest that show a whole line of a block. Afterwards, go back
\ to the size that the letters were.
: edit ( block -- )
  timer-word @ ['] look-after-tft-computer <> abort" type tft-computer first"
  get-block  timer-off  screen-columns @ screen-lines @
  medium-letters change-block  change-size
  ['] look-after-tft-computer 10 every ;
