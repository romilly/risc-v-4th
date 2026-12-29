\ A copy of everything that Forth sends, for a second console. On a Pico that is USB.
\
\ The copy waits in a ring, like the characters that arrive in interrupts.fs. An
\ interrupt takes characters from OUTPUT-START, and copy_output adds them at OUTPUT-END.
header OUTPUT-BUFFER
address-of variable_code
label output_buffer
  256 zeros
header OUTPUT-START
address-of variable_code
label output_start          \ the place of the oldest character
  0 ,
header OUTPUT-END
address-of variable_code
label output_end            \ the place for the next one
  0 ,

\ COPYING-OUTPUT ( -- address ) true if there is someone to read the copy.
header COPYING-OUTPUT
address-of variable_code
label copying_output
  0 ,

\ copy_output: add the character in a0 to the ring. If nobody is reading the copy, move
\ OUTPUT-START as well, so that nothing waits. The ring still holds the last characters
\ sent, which a program can use to show them on a screen. A word that an interrupt runs
\ may send characters too, so turn interrupts off while the ring is changing. Uses t0,
\ t1 and t2.
label copy_output
  t0 interrupts-on li,
  t2 t0 mstatus csrrc,      \ t2 = how it was before
  t2 t2 interrupts-on andi,
  t0 to copying_output load,
  t0 to add_character beqz,         \ then the ring cannot be full
  t1 to output_end load,
  t1 t1 1 addi,
  t1 t1 255 andi,           \ t1 = the place after it
  t0 to output_start load,
  t0 t1 to ring_is_full beq,
label add_character
  t1 to output_buffer la,
  t0 to output_end load,
  t1 t1 t0 add,
  a0 0 t1 sb,
  t0 t0 1 addi,
  t0 t0 255 andi,
  t1 to output_end la,
  t0 0 t1 sw,
  t1 to copying_output load,
  t1 to end_copy bnez,
  t1 to output_start la,
  t0 0 t1 sw,
  zero t2 mstatus csrrs,
  ret,
label end_copy
  zero t2 mstatus csrrs,
  to announce_change j,     \ this depends on the board, and returns for us

\ Let an interrupt take some characters, then try again. If interrupts were off already,
\ that would never happen, so leave this character out of the copy.
label ring_is_full
  t2 to no_copy beqz,
  zero t2 mstatus csrrs,
  to copy_output j,
label no_copy
  ret,
