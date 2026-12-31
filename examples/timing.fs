\ Find out how long a word takes. For example:
\
\   ' lcd-test how-long
\   255 0 0 ' lcd-fill how-long
\
\ A Pico has 150 ticks in a microsecond. TIMER starts again after its highest number, so
\ do not measure more than 28 seconds. Interrupts take some time too, such as those for
\ USB, so the answer is a little different each time.

\ Run a word, and count the ticks. The start is on the return stack, so the word can use
\ the data stack as usual.
: ticks ( word -- n ) timer >r execute timer r> - ;

\ Measuring takes a few ticks itself. Find out how many, with a word that does nothing.
: nothing ( -- ) ;
: without-measuring ( ticks -- ticks )
  ['] nothing ticks  2dup u< if 2drop 0 else - then ;

: how-long ( word -- )
  ticks without-measuring
  dup u. ." ticks, "
  0 ticks-per-millisecond 1000 / um/mod u. drop ." microseconds " ;
