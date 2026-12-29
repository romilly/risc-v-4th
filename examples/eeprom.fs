\ Try an I2C EEPROM, which is a chip that keeps bytes when the power is off. Its name is
\ usually something like 24C02 or 24C256.
\
\ Load i2c.fs first. Then type I2C-START-UP, EEPROM-START and EEPROM-TEST.
hex
50 constant eeprom                  \ its address, which I2C-SCAN shows

\ To choose a place in the chip, write its number. Small chips, up to a 24C16, take one
\ byte for that. Larger ones take two, with the high byte first.
variable place-length
create message 0a allot             \ a place, and then up to 8 bytes to store

: put-place ( place -- )
  place-length @ 2 = if dup 8 rshift message c!  message 1+ c!
  else message c! then ;

\ After a chip has been given something to store, it does not answer for a few
\ milliseconds.
: wait-until-stored ( -- )
  20 0 do eeprom i2c-answers? if unloop exit then 1 ms loop
  1 abort" the EEPROM does not answer" ;

: eeprom-read ( address length place -- )
  put-place  message place-length @ eeprom i2c-write  eeprom i2c-read ;

\ Chips store bytes in groups, called pages. The smallest page has 8 bytes. So store up
\ to 8, and begin at a place that is a multiple of 8.
: eeprom-write ( address length place -- )
  put-place  dup >r  message place-length @ + swap move
  message place-length @ r> + eeprom i2c-write  wait-until-stored ;

\ Find out which kind of chip it is, without changing what it holds. Read its first
\ byte. Then write place 0 and the same byte. A small chip stores the byte again, and is
\ busy for a time. A large one takes both bytes as a place, and answers at once.
: eeprom-start ( -- )
  0 message c!  message 1 eeprom i2c-write  message 1+ 1 eeprom i2c-read
  message 2 eeprom i2c-write
  eeprom i2c-answers? if 2 ." a large EEPROM " else 1 ." a small EEPROM " then
  place-length !  wait-until-stored ;

\ Change the first 8 bytes, see whether they changed, and put the old ones back.
create old 8 allot
create new 8 allot
create found 8 allot
: show-bytes ( address -- ) 8 0 do dup i + c@ . loop drop ;
: same? ( address1 address2 -- flag )
  8 0 do
    over i + c@  over i + c@  = 0= if 2drop false unloop exit then
  loop 2drop true ;
: choose-new ( -- ) 8 0 do old i + c@ ff xor new i + c! loop ;
: store-and-read ( address -- )
  8 0 eeprom-write  found 8 0 eeprom-read ;
: eeprom-test ( -- )
  old 8 0 eeprom-read  cr ." It holds " old show-bytes
  choose-new  new store-and-read  cr ." It changed to " found show-bytes
  found new same?
  old store-and-read  cr
  found old same? 0= if drop ." The old bytes are NOT back. " exit then
  if ." Writing works, and the old bytes are back. "
  else ." It did not change as it should. The old bytes are still there. " then ;
decimal
