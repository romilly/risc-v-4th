\ The primitives: the words that are written in assembly language.
\
\ A thread is a list of words, each given as the address of its code field. The
\ code field holds the address of the machine code to run. For a primitive,
\ that code comes straight after the code field.

\ next: run the next word in the thread. Every primitive ends by jumping here.
label next
  w 0 ip lw,                \ W = the address of the code field
  ip ip 4 addi,             \ move IP on to the following word
  x 0 w lw,                 \ X = the address of the machine code
  x jr,

\ enter: start a word that is itself a thread. Its code field holds the address
\ of this code, and its thread comes straight after the code field.
label enter
  rsp rsp -4 addi,          \ remember where to carry on afterwards
  ip 0 rsp sw,
  ip w 4 addi,              \ W is the address of the code field
  to next j,

\ EXIT ( -- ) go back to the thread that called this one.
header EXIT compile-only
label exit
code-field
label exit_code
  ip 0 rsp lw,
  rsp rsp 4 addi,
  to next j,

\ EXECUTE ( word -- ) run a word, given the address of its code field.
header EXECUTE
label execute
code-field
  w tos mv,                 \ W must point to the word, as in next
  tos 0 psp lw,
  psp psp 4 addi,
  x 0 w lw,
  x jr,

\ BRANCH ( -- ) carry on from the address that comes next in the thread.
header BRANCH
label branch
code-field
label branch_code
  ip 0 ip lw,
  to next j,

\ 0BRANCH ( flag -- ) branch if the flag is false. Otherwise, skip the
\ address and carry on.
header 0BRANCH
label zero_branch
code-field
  x tos mv,
  tos 0 psp lw,
  psp psp 4 addi,
  x to branch_code beqz,
  ip ip 4 addi,
  to next j,

\ LIT ( -- x ) push the number that comes next in the thread.
header LIT
label literal
code-field
  psp psp -4 addi,          \ make room for the old top item
  tos 0 psp sw,
  tos 0 ip lw,
  ip ip 4 addi,             \ do not run the number as a word
  to next j,

\ EMIT ( character -- ) write a character to the console.
header EMIT
label emit
code-field
  a0 tos mv,
  tos 0 psp lw,             \ the item below is now on top
  psp psp 4 addi,
  to send_character call,
  to next j,

\ KEY ( -- character ) wait for a character from the console.
header KEY
label key
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  to receive_character call,
  tos a0 mv,
  to next j,

\ BYE ( -- ) leave Forth.
header BYE
label bye
address-of stop

\ DUP ( x -- x x )
header DUP
label dup
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  to next j,

\ DROP ( x -- )
header DROP
label drop
code-field
  tos 0 psp lw,
  psp psp 4 addi,
  to next j,

\ SWAP ( x y -- y x )
header SWAP
label swap
code-field
  x tos mv,
  tos 0 psp lw,
  x 0 psp sw,
  to next j,

\ OVER ( x y -- x y x )
header OVER
label over
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  tos 4 psp lw,
  to next j,

\ ROT ( x y z -- y z x )
header ROT
label rot
code-field
  t0 0 psp lw,              \ y
  t1 4 psp lw,              \ x
  t0 4 psp sw,
  tos 0 psp sw,
  tos t1 mv,
  to next j,

\ >R ( x -- ) move the top item to the return stack.
header >R compile-only
label to_r
code-field
  rsp rsp -4 addi,
  tos 0 rsp sw,
  tos 0 psp lw,
  psp psp 4 addi,
  to next j,

\ R> ( -- x ) move the top item back from the return stack.
header R> compile-only
label r_from
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  tos 0 rsp lw,
  rsp rsp 4 addi,
  to next j,

\ R@ ( -- x ) copy the top item of the return stack.
header R@ compile-only
label r_fetch
code-field
label r_fetch_code
  psp psp -4 addi,
  tos 0 psp sw,
  tos 0 rsp lw,
  to next j,

\ The layout of a DO loop on the return stack is in image.fs.

\ (DO) ( limit index -- ) start a loop. The address of its end comes next in the
\ thread. DO compiles this.
header (DO)
label start_loop
code-field
  t0 0 ip lw,               \ the address of the end
  ip ip 4 addi,
  t1 0 psp lw,              \ the limit
  rsp rsp loop-size negate addi,
  t0 loop-end rsp sw,
  t1 loop-limit rsp sw,
  tos loop-index rsp sw,
  tos 4 psp lw,
  psp psp 8 addi,
  to next j,

\ LEAVE ( -- ) end the loop now.
header LEAVE compile-only
label leave
code-field
  ip loop-end rsp lw,
  \ Carry on into unloop_code, which forgets the loop.

\ UNLOOP ( -- ) forget the loop, but do not jump to its end. Use this before EXIT.
label unloop_code
  rsp rsp loop-size addi,
  to next j,

header UNLOOP compile-only
label unloop
address-of unloop_code

\ I ( -- index )
header I compile-only
label loop_index
address-of r_fetch_code     \ the index is on top of the return stack

\ J ( -- index ) the index of the loop that this loop is inside.
header J compile-only
label outer_loop_index
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  tos loop-size loop-index + rsp lw,
  to next j,

\ NEXT ( -- address ) where next is, at the start of this file. A word in machine
\ code must end by jumping there. This one is a thread.
header NEXT
label next_address
address-of enter  address-of literal  address-of next  address-of exit

\ FENCE.I ( -- ) make sure that the processor sees instructions that have just been
\ written to memory. Without this, it might run what was there before.
header FENCE.I
label synchronise
code-field
  fence.i,
  to next j,
