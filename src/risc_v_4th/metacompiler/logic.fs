\ Logic and comparisons. A comparison leaves a flag: true is -1, which has every
\ bit set, and false is 0. So the words for bits also work on flags.

\ AND ( x y -- z )
header AND
label bit_and
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos and,
  to next j,

\ OR ( x y -- z )
header OR
label bit_or
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos or,
  to next j,

\ XOR ( x y -- z )
header XOR
label bit_xor
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos xor,
  to next j,

\ = ( x y -- flag )
header =
label equals
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos xor,            \ zero if they are the same
  tos tos seqz,
  tos tos neg,              \ turn 1 into -1
  to next j,

\ < ( n1 n2 -- flag ) is n1 less than n2, as signed numbers?
header <
label less_than
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos slt,
  tos tos neg,              \ turn 1 into -1
  to next j,

\ U< ( u1 u2 -- flag ) is u1 less than u2, as unsigned numbers?
header U<
label u_less_than
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos sltu,
  tos tos neg,              \ turn 1 into -1
  to next j,

\ 0= ( x -- flag )
header 0=
label zero_equals
code-field
  tos tos seqz,
  tos tos neg,              \ turn 1 into -1
  to next j,

\ 0< ( n -- flag )
header 0<
label zero_less_than
code-field
  tos tos sltz,
  tos tos neg,              \ turn 1 into -1
  to next j,
