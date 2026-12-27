\ Blink the LED on a Pico 2. Load this, then type 20 BLINKS.
25 constant led
led pin-output

: blink ( -- ) led pin-high 200 ms led pin-low 200 ms ;
: blinks ( n -- ) 0 do blink loop ;
