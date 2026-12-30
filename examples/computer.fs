\ Make a small computer from a Pico, a CardKB keyboard and a Grove OLED display.
\
\ Load cardkb.fs, screen-text.fs, oled.fs, and then this. Then type COMPUTER. What you
\ type on the small keyboard goes to Forth, and everything that Forth shows is on the
\ display. COMPUTER-OFF ends it.
\
\ EVERY can only run one word, so this one looks after both.
: look-after-computer ( -- ) type-key look-after-screen ;
: computer ( -- )
  timer-off  oled-start  card-key? drop  screen-clear
  ['] look-after-computer 20 every ;
: computer-off ( -- ) timer-off ;
