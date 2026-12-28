\ A demo for the web page, which plays it at a Pico 2. See docs/demos.md.

\ @say Forth is running on this Pico 2. Let's blink its LED
\ @pause 4

\ @say The LED is connected to pin 25. Give it a name
25 constant led
led pin-output

\ @say Turn it on...
led pin-high
\ @pause 2

\ @say ...and off
led pin-low
\ @pause 2

\ @say Make a new word that blinks once
: blink led pin-high 200 ms led pin-low 200 ms ;
blink
\ @pause 1

\ @say Use that word to make another
: blinks 0 do blink loop ;
10 blinks
\ @pause 1

\ @say This one never ends, so Ctrl-C stops it
: forever begin blink 0 until ;
\ @stop-after 4
forever
led pin-low

\ @say The timer can run a word while you carry on typing
: change-led led pin-toggle ;
' change-led 250 every
\ @pause 1
1 2 + .
see blink
\ @pause 3

timer-off
led pin-low
\ @say Two small words, and the Pico understands them both
\ @pause 4
\ @say
