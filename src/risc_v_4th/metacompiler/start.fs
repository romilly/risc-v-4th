\ The first code to run. It sets up Forth's registers and runs the first thread. The
\ registers are listed in start.s.
label start
  psp to data_stack_top la,         \ both stacks grow down
  rsp to return_stack_top la,
  ip to first_thread la,
  to next j,
