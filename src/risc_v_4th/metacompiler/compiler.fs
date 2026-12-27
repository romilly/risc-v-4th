\ Adding to the dictionary. Only the machine code is here. The metacompiler will make
\ the other words, such as : and CREATE, and the variables.

\ created_code: what a word made by CREATE does.
label created_code
  psp psp -4 addi,
  tos 0 psp sw,
  tos w 8 addi,             \ skip the code field and the spare cell
  to next j,

\ DOES> ( -- ) give the newest word, which CREATE has just made, an action. The
\ action is the rest of the definition that DOES> is in. So this puts the address
\ of the rest in the new word's spare cell, and then returns, as EXIT does.
header DOES>
label does
code-field
  a0 to newest_header load,
  to find_code_field call,
  t1 to run_action la,
  t1 0 t0 sw,
  ip 4 t0 sw,               \ IP is the address of the rest
  to exit_code j,

\ run_action: what a word does after DOES> has changed it. Push the address of its
\ data, as created_code does, and then run its action as enter runs a thread.
label run_action
  psp psp -4 addi,
  tos 0 psp sw,
  tos w 8 addi,
  rsp rsp -4 addi,          \ remember where to carry on afterwards
  ip 0 rsp sw,
  ip 4 w lw,                \ the spare cell
  to next j,

\ newest_word ( -- word ) the address of the code field of the newest word. It has no
\ header, because only RECURSE uses it.
label newest_word
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  a0 to newest_header load,
  to find_code_field call,
  tos t0 mv,
  to next j,

\ IMMEDIATE ( -- ) make the newest word immediate, so that it is run even when
\ Forth is compiling.
header IMMEDIATE
label immediate
code-field
  t0 to newest_header load,
  t1 header-flags t0 lbu,
  t1 t1 immediate-flag ori,
  t1 header-flags t0 sb,
  to next j,

\ MAKE-HEADER ( address length -- ) add a header with this name to the
\ dictionary. See headers.s for its layout. The word cannot be found until
\ REVEAL has run.
header MAKE-HEADER
label make_header
code-field
  a1 0 psp lw,              \ a1 = the next character of the name
  a2 to here_contents load, \ a2 = the next free address, at a
  a2 a2 3 addi,             \ multiple of 4
  a2 a2 -4 andi,
  t0 to current_vocabulary load,    \ link to the newest word that is
  t0 0 t0 lw,                       \ already in the vocabulary
  t0 0 a2 sw,
  a2 a2 4 addi,             \ the header's address comes after it
  t0 to newest_header la,
  a2 0 t0 sw,
  zero header-flags a2 sb,
  tos header-length a2 sb,
  a2 a2 header-name addi,
  a3 a2 tos add,            \ a3 = where the name will end
label copy_next_character
  a2 a3 to fill_with_zeros beq,
  t0 0 a1 lbu,
  t0 0 a2 sb,
  a1 a1 1 addi,
  a2 a2 1 addi,
  to copy_next_character j,
label fill_with_zeros
  t0 a2 3 andi,             \ stop at a multiple of 4
  t0 to header_is_complete beqz,
  zero 0 a2 sb,
  a2 a2 1 addi,
  to fill_with_zeros j,
label header_is_complete
  t0 to here_contents la,
  a2 0 t0 sw,
  tos 4 psp lw,
  psp psp 8 addi,
  to next j,
