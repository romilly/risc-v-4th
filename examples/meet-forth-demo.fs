\ Meet Forth: a demo for the web page, for people who have never seen Forth.
\ It needs no pins, so it plays at any board. See docs/demos.md.

\ @say This is Forth, running on a Raspberry Pi Pico 2. There is no operating system
\ @pause 5

\ @say Type some numbers. Forth puts them on a pile, called the stack
\ @pause 3
2 3
\ @pause 1
\ @say .s shows what is on the stack
\ @pause 1
.s
\ @pause 3

\ @say + takes two numbers off the stack, and puts their sum back
\ @pause 3
+
.s
\ @pause 3

\ @say A dot takes the top number off, and prints it
\ @pause 2
.
\ @pause 2

\ @say You can do all of that on one line
\ @pause 1
2 3 + .
\ @pause 3

\ @say Things happen in the order you write them, so there are no brackets
\ @pause 3
2 3 + 4 * .
\ @pause 3

\ @say Everything in Forth is a word. dup is a word that copies the top number
\ @pause 3
7 dup * .
\ @pause 3

\ @say Now make a word of your own. A colon starts it, and a semicolon ends it
\ @pause 3
: squared dup * ;
\ @pause 2
\ @say Forth knows a new word, and you use it like any other
\ @pause 2
7 squared .
12 squared .
\ @pause 3

\ @say Use your words to make more words
\ @pause 2
: cubed dup squared * ;
3 cubed .
\ @pause 3

\ @say Words can do more than sums. 42 is the code for a star
\ @pause 2
: star 42 emit ;
star star star space
\ @pause 2

\ @say This one takes a number from the stack, and prints that many stars
\ @pause 3
: stars 0 do star loop space ;
10 stars
\ @pause 3

\ @say Can you guess what this will do?
\ @pause 1
: triangle 1+ 1 do cr i stars loop ;
\ @pause 3
5 triangle
\ @pause 4

\ @say If Forth does not know a word, it says so. Nothing breaks
\ @pause 2
\ @mistake
square
\ @pause 3

\ @say Small words, made from smaller ones. That is how you write programs in Forth
\ @pause 6
\ @say Try it in your browser: romilly.github.io/risc-v-4th
\ @pause 6
