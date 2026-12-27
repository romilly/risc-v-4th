\ Traps. The processor comes here when there is an interrupt, and also when it cannot
\ carry out an instruction. After a mistake like that, the program cannot carry on, so
\ say what was wrong and return to the prompt.

\ trap: find out which it is. The cause of an interrupt is negative. A program that is
\ interrupted must not notice, so keep what was in t0.
label trap
  mscratch t0 csrw,
  t0 mcause csrr,
  t0 to interrupt bltz,             \ this is in interrupts.fs
  ip to trap_thread la,

\ start_again: forget what was running, and start the thread that IP points to, with the
\ cause on the stack. A mistake may have spoilt the stacks, so make them empty.
label start_again
  psp to data_stack_top la,
  rsp to return_stack_top la,
  tos mcause csrr,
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
