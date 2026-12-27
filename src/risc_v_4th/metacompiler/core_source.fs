\ The part of Forth that is written in Forth is compiled when Forth starts. Only the
\ machine code for that is here. The metacompiler will make load_core, and add the text.

\ split_line ( address length -- address1 length1 address2 length2 ) divide some
\ text into its first line, and the rest. The end of the line is in neither.
label split_line
code-field
  a1 0 psp lw,              \ a1 = where the text starts
  a2 a1 tos add,            \ a2 = where it ends
  a3 a1 mv,                 \ a3 = the next character
  t0 new-line li,
label find_end_of_line
  a3 a2 to text_has_ended beq,      \ the last line may have no end
  t1 0 a3 lbu,
  a3 a3 1 addi,
  t1 t0 to find_end_of_line bne,
  t1 a3 -1 addi,            \ leave out the new line itself
  to push_both_parts j,
label text_has_ended
  t1 a3 mv,
label push_both_parts
  t1 t1 a1 sub,
  psp psp -8 addi,
  t1 4 psp sw,              \ the length of the first line
  a3 0 psp sw,
  tos a2 a3 sub,
  to next j,
