\ Make a small computer from a Pico, a CardKB keyboard and the 3.5 inch display.
\
\ Load tft.fs, screen-text.fs, tft-text.fs, cardkb.fs, and then this. Then type
\ TFT-COMPUTER. What you type on the small keyboard goes to Forth, and the display shows
\ everything that Forth shows. TFT-OFF ends it.
\
\ EVERY can only run one word, so this one looks after both.
: look-after-tft-computer ( -- ) type-key look-after-tft ;
: tft-computer ( -- )
  timer-off  i2c-start-up  tft-text-start  card-key? drop
  ['] look-after-tft-computer 10 every ;
