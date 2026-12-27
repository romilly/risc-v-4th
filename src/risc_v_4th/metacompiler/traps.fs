\ Traps. When the processor cannot carry out an instruction, it goes to this code instead.
\ The program cannot carry on, so say what was wrong and return to the prompt.

\ trap: run the word report-trap, with the cause on the stack. The mistake may have
\ spoilt the stacks, so make them empty first.
label trap
  psp to data_stack_top la,
  rsp to return_stack_top la,
  tos mcause csrr,
  ip to trap_thread la,
  t0 to next la,
  mepc t0 csrw,
  mret,

label trap_thread
word-cell report-trap

\ report-trap ( cause -- ) The causes are numbered in the RISC-V manual. 2 is an
\ instruction that does not exist. 4 and 6 are for fetching and storing a cell at an
\ address that is not a multiple of 4, which QEMU allows. The others are for an address
\ with nothing there, or that cannot be changed.
:internal report-trap
  dup 2 = if s" bad instruction"
  else dup 4 = over 6 = or if s" address is not a multiple of 4"
  else s" bad address" then then
  type cr abort ;
