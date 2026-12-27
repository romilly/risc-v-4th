\ Reading and writing text.

\ TYPE ( address length -- ) write some characters.
header TYPE
label type
code-field
  a1 0 psp lw,
  a2 a1 tos add,            \ where the text ends
  tos 4 psp lw,
  psp psp 8 addi,
label type_next_character
  a1 a2 to next beq,
  a0 0 a1 lbu,
  to send_character call,
  a1 a1 1 addi,
  to type_next_character j,

\ CR ( -- ) start a new line. A terminal needs both characters: 13 goes back to the
\ start of the line, and 10 moves down.
: CR 13 emit 10 emit ;

\ SPACE ( -- )
: SPACE 32 emit ;

\ ACCEPT ( address size -- length ) read a line, and show it as it is typed.
\ Backspace rubs out the last character. If the line is too long for the space,
\ the rest is ignored.
header ACCEPT
label accept
code-field
  a1 0 psp lw,              \ a1 = where the line starts
  psp psp 4 addi,
  a2 a1 tos add,            \ a2 = the end of the space for it
  a3 a1 mv,                 \ a3 = where to put the next character
label accept_next_character
  to receive_character call,
  t0 end-of-input li,
  a0 t0 to more_input bne,
  to stop j,                \ this is too far away for a branch
label more_input
  t0 new-line li,
  a0 t0 to line_is_complete beq,
  t0 return-key li,
  a0 t0 to line_is_complete beq,
  t0 backspace-key li,
  a0 t0 to rub_out beq,
  t0 delete-key li,
  a0 t0 to rub_out beq,
  a3 a2 to accept_next_character beq,
  a0 0 a3 sb,
  a3 a3 1 addi,
  to send_character call,
  to accept_next_character j,
label rub_out
  a3 a1 to accept_next_character beq,
  a3 a3 -1 addi,
  a0 backspace-key li,      \ go back, write a space over the
  to send_character call,   \ character, and go back again
  a0 bl li,
  to send_character call,
  a0 backspace-key li,
  to send_character call,
  to accept_next_character j,
label line_is_complete
  tos a3 a1 sub,
  to next j,
