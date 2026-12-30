\ Type at Forth on an M5Stack CardKB, a small keyboard that uses I2C.
\
\ Load this, then type CARD-ON. What you type on the small keyboard then goes to Forth,
\ as if you had typed it on the PC, and the PC still works too. Its Esc key stops a
\ program, as Ctrl-C does. CARD-OFF turns it off.
\
\ This needs version 0.2.17 of Forth, or later. It uses EVERY, which can only
\ run one word. So your program cannot use EVERY too.
hex
5f constant card-keyboard          \ its address, which I2C-SCAN shows
create pressed 0 ,

\ The timer can interrupt a program that is using I2C, so first ask whether it is free.
\ The keyboard sends one byte: the character of the key, or 0 if no key was pressed. The
\ program may have chosen its device already, so choose that one again afterwards.
\ If the keyboard does not answer, no key was pressed. So it can be unplugged, or start
\ more slowly than the Pico.
: card-key? ( -- char | 0 )
  i2c-free? 0= if 0 exit then
  i2c-device @ >r
  pressed 1 card-keyboard i2c-try-read if pressed c@ else 0 then
  r> i2c-talk-to ;
decimal

\ Forth can use a character from 32 to 126, Backspace (8) and Enter (13). Some keys send
\ other numbers, such as Fn-1, which sends 129.
: useful? ( char -- flag )
  dup 8 =  over 13 = or  over 31 > rot 127 < and  or ;

\ Forth reads what is typed from a ring, which has room for 255 characters.
: room? ( -- flag ) input-start input-end how-many 255 < ;

\ Esc is 27. STOP-PROGRAM does not come back here, so start the timer again first.
: escape ( -- )
  input-start input-end make-empty  set-next-time allow-timer  stop-program ;

: type-key ( -- )
  card-key?
  dup 27 = if escape then
  dup useful? room? and if take-character else drop then ;

\ The keyboard may remember a key from before, so ignore the first one. This also says
\ so if there is no keyboard.
: card-on ( -- )
  timer-off  i2c-start-up  pressed 1 card-keyboard i2c-read  ['] type-key 20 every ;
: card-off ( -- ) timer-off ;
