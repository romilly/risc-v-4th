\ The first code to run. It sets up Forth's registers and runs the first thread.
\
\   sp   PSP   the data stack, except for its top item
\   s1   RSP   the return stack
\   s2   IP    where to find the next word in the thread
\   s3   TOS   the top item of the data stack
\   t0   W     the word being run: the address of its code field
\   t1   X     a working register
label start
  t0 to trap la,
  mtvec t0 csrw,
  to set_up_console_interrupt call,
  t0 from-outside li,
  mie t0 csrw,                      \ QUIT turns interrupts on
  psp to data_stack_top la,         \ both stacks grow down
  rsp to return_stack_top la,
  ip to first_thread la,
  to next j,
