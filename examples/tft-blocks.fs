\ Keep the words for the 3.5 inch display in blocks, so that a board can use the display
\ whenever the power comes on. It needs version 0.2.21 of Forth, or later.
\
\ Load this once. To use other blocks, change the 10 first. Then type 10 LOAD TFT-ON. Or
\ make these the first two lines of block 1:
\   \ start-up: use the display
\   10 load tft-on
\ If you have a CardKB keyboard too, use TFT-COMPUTER instead of TFT-ON.
\
\ The words come from tft.fs, screen-text.fs, tft-text.fs, cardkb.fs, tft-computer.fs, tft-editor.fs.
\ Those files explain them. Do not change this file: block_file.py makes it.
decimal
10 constant first-block
28 constant block-count

\ Do not replace a block that is used for something else. These all begin with \ TFT, so
\ compare the first 4 characters.
create our-mark  char \ c,  bl c,  char t c,  char f c,
variable may-write  0 may-write !
: ours? ( block -- flag ) dup is-empty? swap block @ our-mark @ =  or ;
: check-blocks ( -- )
  first-block block-count + first-block do
    i ours? 0= if ." Block " i . -1 abort" is in use. Nothing was changed." then
  loop  -1 may-write ! ;

variable next-block  first-block next-block !
variable next-line                  \ where it goes in memory
: new-block ( -- )
  may-write @ if
    next-block @ buffer dup 1024 bl fill next-line !  update  1 next-block +!
  then ;
: | ( "text" -- )
  10 parse  may-write @ if next-line @ swap move  64 next-line +! else 2drop then ;
: finish ( -- )
  may-write @ if
    flush  ." The words are in blocks " first-block .  ." to " next-block @ 1- .
  then ;

check-blocks

new-block
| \ tft 1 of 28: load this one
| \ Words for the 3.5 inch display. Load this block, then type
| \ TFT-ON, or TFT-COMPUTER if there is a CardKB keyboard too.
| \ The titles of the other blocks say which files they are from.
| \ Those are in the examples of risc-v-4th, with explanations.
| decimal
| blk @ 1+  blk @ 27 +  thru

new-block
| \ tft 2 of 28: tft.fs
| 6 constant tft-reset
| 7 constant tft-dc
| 9 constant tft-pin
| 480 constant tft-width
| 320 constant tft-height
| : tft-command ( command -- )
|   tft-pin spi-begin  tft-dc pin-low  spi-transfer drop  tft-dc
|     pin-high ;
| : tft-data ( byte -- ) spi-transfer drop ;
| : tft-simple ( command -- ) tft-command spi-end ;
| hex
| : tft-id ( -- )
|   6 spi-speed  d3 tft-command  base @ hex
|   4 0 do 0 spi-transfer . loop
|   base !  spi-end  14 spi-speed ;

new-block
| \ tft 3 of 28: tft.fs
| : tft-start ( -- )
|   spi-start-up  tft-pin spi-device  tft-dc pin-output
|     tft-reset pin-output
|   tft-reset pin-low 1 ms tft-reset pin-high 78 ms
|   14 spi-speed
|   01 tft-simple 78 ms
|   11 tft-simple 78 ms
|   3a tft-command 66 tft-data spi-end
|   36 tft-command 28 tft-data spi-end
|   29 tft-simple ;
| : tft-range ( first last -- )
|   swap dup 8 rshift tft-data ff and tft-data  dup 8 rshift
|     tft-data ff and tft-data ;

new-block
| \ tft 4 of 28: tft.fs
| : tft-whole-screen ( -- )
|   2a tft-command 0 tft-width 1- tft-range spi-end
|   2b tft-command 0 tft-height 1- tft-range spi-end ;
| decimal
| create tft-row tft-width 3 * allot
| : tft-fill ( red green blue -- )
|   tft-row tft-width 3 * + tft-row do
|     2 pick i c!  over i 1+ c!  dup i 2 + c!
|   3 +loop 2drop drop
|   tft-whole-screen
|   44 tft-command
|   tft-height 0 do tft-row tft-width 3 * spi-write loop  spi-end
|     ;

new-block
| \ tft 5 of 28: tft.fs
| : tft-test ( -- )
|   255 0 0 tft-fill 500 ms  0 255 0 tft-fill 500 ms  0 0 255
|     tft-fill 500 ms
|   255 255 255 tft-fill ;

new-block
| \ tft 6 of 28: screen-text.fs
| decimal
| create shapes
| hex
| 00000000 , 5f000000 , 07000000 , 14000700 , 147f147f ,
| 2a7f2a24 , 08136312 , 49366364 , 00502255 , 00000700 ,
| 41221c00 , 22410000 , 0814001c , 0814083e , 08083e08 ,
| 30708000 , 08080800 , 60000808 , 60000060 , 03040810 ,
| 4549513e , 7f42003e , 61420040 , 22464951 , 36494941 ,
| 7f121418 , 45452710 , 4a3c3945 , 01304949 , 03050971 ,
| 49494936 , 49490636 , 36001e29 , 00000036 , 000076b6 ,
| 41221408 , 14141400 , 41001414 , 02081422 , 06095101 ,
| 555d413e , 09097e1e , 497f7e09 , 3e364949 , 22414141 ,
| 2241417f , 49497f1c , 097f4149 , 3e010909 , 7a494941 ,
| 0808087f , 7f41007f , 40200041 , 7f013f41 , 41221408 ,
| 4040407f , 0c027f40 , 047f7f02 , 3e7f1008 , 3e414141 ,

new-block
| \ tft 7 of 28: screen-text.fs
| 0909097f , 51413e06 , 097f5e21 , 46462919 , 31494949 ,
| 017f0101 , 40403f01 , 201f3f40 , 7f1f2040 , 7f201820 ,
| 14081463 , 78040363 , 51610304 , 00434549 , 0041417f ,
| 10080403 , 41410060 , 0204007f , 40040201 , 40404040 ,
| 00020100 , 54542000 , 447f7854 , 38384444 , 00444444 ,
| 44444438 , 5454387f , 7e041854 , 18000505 , 7ca4a4a4 ,
| 0404047f , 7d440078 , 80400040 , 7f007d84 , 00442810 ,
| 407f4100 , 78047c00 , 047c7804 , 38780404 , 38444444 ,
| 242424fc , 24241818 , 087cfc24 , 48080404 , 24545454 ,
| 44443f04 , 40403c00 , 201c7c40 , 3c1c2040 , 3c403840 ,
| 28102844 , a0a01c44 , 64447ca0 , 00444c54 , 41413608 ,
| 007f0000 , 36414100 , 04180008 , 7f0c1008 , 7f7f7f7f ,
| decimal
| : shape ( char -- address ) 32 - 5 * shapes + ;
| : has-shape? ( char -- flag ) dup 31 > swap 127 < and ;

new-block
| \ tft 8 of 28: screen-text.fs
| : shape-of ( char -- address ) dup has-shape? 0= if drop 127
|   then shape ;
| create screen-text 3200 allot
| create changed-lines 40 allot
| variable screen-columns
| variable screen-lines
| : screen-size ( columns lines -- ) screen-lines !
|   screen-columns ! ;
| variable screen-column
| variable screen-row
| : screen-line ( line -- address ) screen-columns @ *
|   screen-text + ;
| : has-changed ( line -- ) changed-lines + 1 swap c! ;
| : all-changed ( -- ) changed-lines screen-lines @ 1 fill ;
| : last-line ( -- line ) screen-lines @ 1- ;

new-block
| \ tft 9 of 28: screen-text.fs
| : scroll ( -- )
|   1 screen-line screen-text last-line screen-columns @ * move
|   last-line screen-line screen-columns @ bl fill  all-changed ;
| : next-row ( -- )
|   0 screen-column !  screen-row @ last-line = if scroll else 1
|     screen-row +! then ;
| : word-part ( -- length )
|   0 screen-row @ 1+ screen-line
|   screen-columns @ 0 do 1- dup c@ bl = if leave then swap 1+
|     swap loop drop ;
| : move-word ( length -- )
|   next-row  dup screen-columns @ = if drop exit then
|   dup screen-column !  screen-row @ 1- has-changed
|   screen-row @ screen-line  2dup swap -
|   dup rot 3 pick move  swap bl fill ;

new-block
| \ tft 10 of 28: screen-text.fs
| : add-to-screen ( char -- )
|   screen-column @ screen-columns @ < 0= if
|     dup bl = if drop  screen-columns @ 1+ screen-column !  exit
|       then
|     screen-column @ screen-columns @ = if word-part move-word
|       else next-row then
|   then
|   screen-row @ screen-line screen-column @ + c!
|   screen-row @ has-changed  1 screen-column +! ;
| : type-on-screen ( char -- )
|   dup 10 = if drop next-row exit then
|   dup 8 = if drop screen-column @ 1- 0 max screen-column ! exit
|     then
|   dup 31 > if 127 min add-to-screen else drop then ;
| variable next-output-place

new-block
| \ tft 11 of 28: screen-text.fs
| : ignore-old-output ( -- ) output-end @ next-output-place ! ;
| : take-output ( -- )
|   begin next-output-place @ output-end @ <> while
|     next-output-place @ output-buffer + c@ type-on-screen
|     next-output-place @ 1+ 255 and next-output-place !
|   repeat ;
| : screen-clear ( -- )
|   screen-text screen-columns @ screen-lines @ * bl fill
|     all-changed
|   0 screen-column ! 0 screen-row !  ignore-old-output ;
| : take-changed-line ( -- line -1 | 0 )
|   screen-lines @ 0 do
|     changed-lines i + c@ if  0 changed-lines i + c!  i -1
|       unloop exit  then
|   loop 0 ;

new-block
| \ tft 12 of 28: tft-text.fs
| decimal
| 40 20 screen-size
| 0 constant black  1 constant blue  2 constant green  4 constant
|   red  7 constant white
| variable ink  white ink !
| variable paper  black paper !
| : tft-colours ( ink paper -- ) paper ! ink ! all-changed ;
| : large? ( -- flag ) screen-columns @ 40 = ;
| : medium? ( -- flag ) screen-columns @ 68 = ;
| : small? ( -- flag ) screen-columns @ 80 = ;
| create tft-pixels 240 allot
| variable next-pixels
| variable shape-row
| : colour-of ( flag -- colour ) if ink else paper then @ ;

new-block
| \ tft 13 of 28: tft-text.fs
| : put-pixels ( left-flag right-flag -- )
|   colour-of swap colour-of 8 * + next-pixels @ c!  1
|     next-pixels +! ;
| : shape-pixel ( shape column -- flag ) + c@ shape-row @ rshift
|   1 and ;
| : put-large-letter ( shape -- )
|   5 0 do dup i shape-pixel dup put-pixels loop drop  0 0
|     put-pixels ;
| : put-two ( shape column -- )
|   2dup 1+ shape-pixel >r  shape-pixel r> put-pixels ;
| : put-small-letter ( shape -- )
|   dup 0 put-two  dup 2 put-two  4 shape-pixel 0 put-pixels ;

new-block
| \ tft 14 of 28: tft-text.fs
| : put-medium-pair ( left-shape right-shape -- )
|   swap put-small-letter
|   0 over 0 shape-pixel put-pixels  dup 1 put-two  3 put-two  0
|     0 put-pixels ;
| create cursor-shape 5 allot
| : with-cursor ( shape -- address )
|   5 0 do dup i + c@ 255 xor  cursor-shape i + c! loop drop
|     cursor-shape ;
| : shape-on-tft ( char -- address )
|   dup 127 > if 127 and shape-of with-cursor else shape-of then
|     ;

new-block
| \ tft 15 of 28: tft-text.fs
| : put-medium-letters ( address -- )
|   0 0 put-pixels 0 0 put-pixels
|   68 0 do
|     dup i + dup c@ shape-on-tft  swap 1+ c@ shape-on-tft
|       put-medium-pair
|   2 +loop drop ;
| : put-letters ( address -- )
|   medium? if put-medium-letters exit then
|   screen-columns @ 0 do
|     dup i + c@ shape-on-tft  large? if put-large-letter else
|       put-small-letter then
|   loop drop ;
| : shape-rows ( -- n ) medium? if 9 else 8 then ;

new-block
| \ tft 16 of 28: tft-text.fs
| : copies ( -- n )
|   small? if 1 exit then
|   medium? shape-row @ dup 0= swap 6 = or and if 1 else 2 then ;
| : send-shape-row ( address -- )
|   tft-pixels next-pixels !  put-letters
|   copies 0 do tft-pixels 240 spi-write loop ;
| hex
| : tft-text-start ( -- )
|   tft-start  3a tft-command 1 tft-data spi-end  screen-clear ;
| : letter-height ( -- pixels ) small? if 8 else 10 then ;
| : choose-line ( line -- )
|   2a tft-command 0 tft-width 1- tft-range spi-end
|   2b tft-command letter-height * dup letter-height + 1-
|     tft-range spi-end ;

new-block
| \ tft 17 of 28: tft-text.fs
| : draw-line ( line -- )
|   dup choose-line  screen-line
|   2c tft-command  shape-rows 0 do i shape-row ! dup
|     send-shape-row loop drop  spi-end ;
| : draw-changed-line ( -- ) take-changed-line if draw-line then
|   ;
| : spi-free? ( -- flag ) sio 10 + @ spi-selected @ pin-bit and
|   0= 0= ;
| decimal
| : draw-if-spi-free ( -- )
|   spi-free? if spi-selected @ draw-changed-line spi-selected !
|     then ;
| : look-after-tft ( -- ) take-output draw-if-spi-free ;
| : tft-on ( -- ) timer-off tft-text-start  ['] look-after-tft 10
|   every ;

new-block
| \ tft 18 of 28: tft-text.fs
| : tft-off ( -- ) timer-off ;
| : change-size ( columns lines -- ) screen-size screen-clear ;
| : small-letters ( -- ) 80 40 ['] change-size critical ;
| : medium-letters ( -- ) 68 20 ['] change-size critical ;
| : large-letters ( -- ) 40 20 ['] change-size critical ;

new-block
| \ tft 19 of 28: cardkb.fs
| hex
| 5f constant card-keyboard
| create pressed 0 ,
| : card-key? ( -- char | 0 )
|   i2c-free? 0= if 0 exit then
|   i2c-device @ >r
|   pressed 1 card-keyboard i2c-try-read if pressed c@ else 0
|     then
|   r> i2c-talk-to ;
| decimal
| : useful? ( char -- flag )
|   dup 8 =  over 13 = or  over 31 > rot 127 < and  or ;
| : room? ( -- flag ) input-start input-end how-many 255 < ;

new-block
| \ tft 20 of 28: cardkb.fs
| : escape ( -- )
|   input-start input-end make-empty  set-next-time allow-timer
|     stop-program ;
| : type-key ( -- )
|   card-key?
|   dup 27 = if escape then
|   dup useful? room? and if take-character else drop then ;
| : card-on ( -- )
|   timer-off  i2c-start-up  pressed 1 card-keyboard i2c-read
|     ['] type-key 20 every ;
| : card-off ( -- ) timer-off ;

new-block
| \ tft 21 of 28: tft-computer.fs
| : look-after-tft-computer ( -- ) type-key look-after-tft ;
| : tft-computer ( -- )
|   timer-off  i2c-start-up  tft-text-start  card-key? drop
|   ['] look-after-tft-computer 10 every ;

new-block
| \ tft 22 of 28: tft-editor.fs
| decimal
| create edit-text 1024 allot
| variable edit-block
| variable edit-line
| variable edit-column
| variable edit-changed
| : edit-address ( column line -- address ) 64 * + edit-text + ;
| : edit-place ( -- address ) edit-column @ edit-line @
|   edit-address ;
| : rest-of-line ( -- length ) 63 edit-column @ - ;
| : put-row ( address length row -- )
|   dup has-changed screen-line  dup screen-columns @ bl fill
|     swap move ;
| : message ( address length -- ) 19 put-row ;

new-block
| \ tft 23 of 28: tft-editor.fs
| : show-help ( -- )
|   s" Arrows move. Backspace rubs out. Esc leaves." message ;
| : show-title ( -- )
|   s" block" 0 put-row  edit-block @ 0 <# #s #>  6 0 screen-line
|     + swap move ;
| : show-line ( line -- ) dup 0 swap edit-address 64 rot 2 +
|   put-row ;
| : show-cursor ( -- )
|   edit-line @ show-line
|   edit-line @ 2 + screen-line edit-column @ +  dup c@ 128 or
|     swap c! ;
| : show-block ( -- ) show-title  16 0 do i show-line loop
|   show-cursor  show-help ;

new-block
| \ tft 24 of 28: tft-editor.fs
| : move-to ( column line -- )
|   edit-line @ show-line
|   0 max 15 min edit-line !  0 max 63 min edit-column !
|     show-cursor ;
| : move-by ( columns lines -- ) edit-line @ + swap edit-column @
|   + swap move-to ;
| : next-line ( -- ) 0 edit-line @ 1+ move-to ;
| : room-in-line? ( -- flag )
|   62 edit-line @ edit-address  dup c@ bl =  swap 1+ c@ bl = and
|   edit-column @ 63 < and ;
| : insert-character ( char -- )
|   room-in-line? 0= if drop  s" This line is full." message
|     exit then
|   edit-place dup 1+ rest-of-line move  edit-place c!
|   -1 edit-changed !  1 0 move-by ;

new-block
| \ tft 25 of 28: tft-editor.fs
| : delete-character ( -- )
|   edit-column @ 0= if exit then
|   -1 0 move-by  edit-place dup 1+ swap rest-of-line move
|   bl 63 edit-line @ edit-address c!
|   -1 edit-changed !  show-cursor ;

new-block
| \ tft 26 of 28: tft-editor.fs
| : edit-key ( char -- )
|   show-help
|   dup has-shape? if insert-character exit then
|   case
|     180 of -1 0 move-by endof
|     181 of 0 -1 move-by endof
|     182 of 0 1 move-by endof
|     183 of 1 0 move-by endof
|     13 of next-line endof
|     8 of delete-character endof
|   endcase ;
| : draw-changes ( -- ) begin take-changed-line while draw-line
|   repeat ;

new-block
| \ tft 27 of 28: tft-editor.fs
| : wait-for-key ( -- char )
|   begin draw-changes  card-key? dup 0= while drop 10 ms repeat
|     ;
| : keep-changes ( -- )
|   edit-text edit-block @ buffer 1024 move  update flush ;
| : leave? ( -- flag )
|   edit-changed @ 0= if -1 exit then
|   s" Keep the changes? Press y or n, or another key to carry
|     on." message
|   wait-for-key
|   dup [char] y = if drop keep-changes -1 exit then
|   [char] n = if -1 exit then
|   show-help 0 ;

new-block
| \ tft 28 of 28: tft-editor.fs
| : get-block ( block -- )
|   dup block edit-text 1024 move  edit-block !
|   0 edit-line !  0 edit-column !  0 edit-changed ! ;
| : change-block ( -- )
|   show-block  begin wait-for-key dup 27 = if drop leave? else
|     edit-key 0 then until ;
| : edit ( block -- )
|   timer-word @ ['] look-after-tft-computer <> abort" type
|     tft-computer first"
|   get-block  timer-off  screen-columns @ screen-lines @
|   medium-letters change-block  change-size
|   ['] look-after-tft-computer 10 every ;

finish
