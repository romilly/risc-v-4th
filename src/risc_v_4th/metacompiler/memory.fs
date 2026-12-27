\ Reading and writing memory. The address of a cell must be a multiple of 4.

\ @ ( address -- x ) read a cell.
header @
label fetch
code-field
  tos 0 tos lw,
  to next j,

\ ! ( x address -- ) write a cell.
header !
label store
code-field
  x 0 psp lw,
  x 0 tos sw,
  tos 4 psp lw,
  psp psp 8 addi,
  to next j,

\ C@ ( address -- character ) read one byte.
header C@
label c_fetch
code-field
  tos 0 tos lbu,
  to next j,

\ C! ( character address -- ) write one byte.
header C!
label c_store
code-field
  x 0 psp lw,
  x 0 tos sb,
  tos 4 psp lw,
  psp psp 8 addi,
  to next j,

\ variable_code: push the address of the data that comes just after the word's
\ code field. Built-in variables use this.
label variable_code
  psp psp -4 addi,
  tos 0 psp sw,
  tos w 4 addi,             \ W is the address of the code field
  to next j,
