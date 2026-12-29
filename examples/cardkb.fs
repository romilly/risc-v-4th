\ Read an M5Stack CardKB, a small keyboard that uses I2C.
\
\ Load this, then type I2C-START-UP and CARD-FORTH. Then type Forth on the small
\ keyboard. An empty line ends it.
decimal
95 constant card-keyboard           \ its address, which I2C-SCAN shows as 5F
create pressed 0 ,

\ The keyboard sends one byte: the character of the key, or 0 if no key was pressed.
: card-key? ( -- char | 0 ) pressed 1 card-keyboard i2c-read  pressed c@ ;
: card-key ( -- char ) begin card-key? ?dup 0= while 10 ms repeat ;

\ Some keys have no character to show, such as Esc, which is 27, and Fn-1, which is 129.
: has-character? ( char -- flag ) dup 31 >  swap 127 <  and ;

\ The line that is being typed.
variable line-start  variable line-room  variable line-length
: keep-character ( char -- )
  line-length @ line-room @ < if
    dup emit  line-start @ line-length @ + c!  1 line-length +!
  else drop then ;
: rub-out ( -- ) line-length @ if -1 line-length +!  8 emit space 8 emit then ;

\ CARD-ACCEPT is like ACCEPT, but reads the small keyboard. 8 is Backspace, and 13 is
\ Enter.
: card-accept ( address room -- length )
  line-room !  line-start !  0 line-length !
  begin card-key dup 13 = 0= while
    dup 8 = if rub-out then
    dup has-character? if keep-character else drop then
  repeat drop  line-length @ ;

\ Do what is typed on the small keyboard.
create card-line 80 allot
: card-forth ( -- )
  begin cr ." > "  card-line 80 card-accept ?dup while
    space  card-line swap evaluate
  repeat ;
