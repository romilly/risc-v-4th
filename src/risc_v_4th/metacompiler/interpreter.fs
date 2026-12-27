\ The text interpreter: read a line, and run each word in it. Only the primitives are
\ here. The metacompiler will make the other words, the messages and the variables.

\ PARSE-NAME ( -- address length ) take the next name from the line. Names are
\ separated by spaces, or by control characters such as tabs. At the end of the
\ line, the length is 0.
header PARSE-NAME
label parse_name
code-field
  a1 to source_address load,
  a2 to source_length load,
  a2 a2 a1 add,             \ a2 = the end of the line
  a3 to to_in_contents load,
  a3 a3 a1 add,             \ a3 = the next character
  t1 bl li,
label skip_next_space
  a3 a2 to name_starts bgeu,
  a0 0 a3 lbu,
  a0 t1 to name_starts bgtu,
  a3 a3 1 addi,
  to skip_next_space j,
label name_starts
  a4 a3 mv,                 \ a4 = the start of the name
label find_end_of_name
  a3 a2 to name_ends bgeu,
  a0 0 a3 lbu,
  a0 t1 to name_ends bleu,
  a3 a3 1 addi,
  to find_end_of_name j,
label name_ends
  psp psp -8 addi,
  tos 4 psp sw,
  a4 0 psp sw,
  tos a3 a4 sub,
  a3 a2 to save_position bgeu,
  a3 a3 1 addi,             \ the space after the name is used too
label save_position
  a3 a3 a1 sub,
  t0 to to_in_contents la,
  a3 0 t0 sw,
  to next j,

\ DEPTH ( -- n ) how many items were on the data stack. After an underflow, this
\ is negative.
header DEPTH
label depth
code-field
  t1 to data_stack_top la,
  t1 t1 psp sub,
  t1 t1 2 srai,             \ each item takes 4 bytes
  psp psp -4 addi,
  tos 0 psp sw,
  tos t1 mv,
  to next j,

\ QUIT ( -- ) forget what was running, and interpret lines for ever. If a
\ definition was not finished, it is abandoned.
header QUIT
label quit
code-field
label quit_code
  rsp to return_stack_top la,
  t0 to state_contents la,
  zero 0 t0 sw,
  ip to read_lines la,      \ a thread
  to next j,

\ ABORT ( -- ) empty the data stack as well, then act as QUIT.
header ABORT
label abort
code-field
  psp to data_stack_top la,
  to quit_code j,
