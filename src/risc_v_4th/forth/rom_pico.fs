
\ The chip has some useful functions in its ROM, which were compiled from C. ROM-CALL
\ gives one its four arguments, and returns its result. The function uses the data stack
\ for its own work, and expects its address to be a multiple of 16. It gives back every
\ register that Forth needs, and S4, which Forth does not use.
code rom-call ( n1 n2 n3 n4 function -- result )
  t0 tos mv,
  a0 12 psp lw,  a1 8 psp lw,  a2 4 psp lw,  a3 0 psp lw,
  s4 psp mv,
  psp psp -16 andi,
  ra 0 t0 jalr,
  psp s4 16 addi,
  tos a0 mv,
end-code

\ --- Finding the functions, and using the ones for flash

\ Each function has a code of two letters. The address of the function that finds the
\ others is in 2 bytes at 7DFA (section 5.4.1). The 1 asks for one for RISC-V.
hex
: rom-function ( char1 char2 -- function )
  8 lshift or  1 0 0  7df8 @ 10 rshift  rom-call
  dup 0= abort" not in the ROM" ;

\ Make the flash ready for commands (section 5.4.8.9). Forth itself runs from memory, so
\ it does not matter that the flash cannot be read in the usual way for a while.
: flash-ready ( -- )
  0 0 0 0 [char] I [char] F rom-function rom-call drop
  0 0 0 0 [char] E [char] X rom-function rom-call drop ;
: flash-op ( flags address length buffer -- )
  flash-ready  [char] F [char] O rom-function rom-call abort" flash error" ;

\ Flash begins at 10000000. The 100 in the flags is for a program with full rights.
\ Erase sectors of 1000 bytes, and write pages of 100. Do not let an interrupt, such as
\ Ctrl-C, stop these in the middle.
: flash-erase ( address length -- ) 100 rot rot 0 ['] flash-op critical ;
: flash-write ( from address length -- ) rot >r 10100 rot rot r> ['] flash-op critical ;
: flash-read ( address to length -- ) swap >r 20100 rot rot r> ['] flash-op critical ;
decimal
