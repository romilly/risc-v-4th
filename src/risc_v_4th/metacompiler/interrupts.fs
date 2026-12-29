\ Interrupts. There are three kinds: a character has arrived, the timer has reached the
\ time that it was set to, or another device needs something, such as a pin that has
\ changed. The processor does not allow another interrupt before MRET,.

\ interrupt: find out which kind it is. TRAP has put the cause in t0, and has kept what
\ was there before.
label interrupt
  t0 t0 is-from-outside andi,
  t0 to run_handler beqz,
  to outside_interrupt j,   \ this depends on the board

\ When a character arrives, the processor stops what it is doing, and comes
\ here to put the character in a buffer. Then it carries on. Ctrl-C is not put there: it
\ stops the program that was running, whatever it was doing.
\
\ The buffer is a ring: after its last place comes its first. Only the interrupt changes
\ INPUT_END, except that Ctrl-C empties the buffer, and only receive_character changes
\ INPUT_START. So neither can spoil what the other is doing.
\
\ These have names so that usb_pico.fs can use them too.
header INPUT-BUFFER
address-of variable_code
label input_buffer
  256 zeros
header INPUT-START
address-of variable_code
label input_start           \ the place of the oldest character
  0 ,
header INPUT-END
address-of variable_code
label input_end             \ the place for the next one to arrive
  0 ,

\ console_interrupt: take every character that is waiting. This must put back every
\ register that it uses.
label console_interrupt
  t0 to saved_registers la,
  t1 0 t0 sw,
  t2 4 t0 sw,
  a0 8 t0 sw,
  ra 12 t0 sw,
  to accept_interrupt call,
label take_next_character
  t1 to input_end load,
  t2 t1 1 addi,             \ t2 = the place after it
  t2 t2 255 andi,
  a0 to input_start load,
  t2 a0 to buffer_is_full beq,
  to read_character call,
  a0 to interrupt_is_over bltz,
  t0 ctrl-c li,
  a0 t0 to stop_program beq,
  t0 to input_buffer la,
  t0 t0 t1 add,
  a0 0 t0 sb,
  t0 to input_end la,
  t2 0 t0 sw,
  to take_next_character j,

\ Leave the other characters where they are until there is room for them.
label buffer_is_full
  to ignore_console call,
label interrupt_is_over
  t0 to saved_registers la,
  t1 0 t0 lw,
  t2 4 t0 lw,
  a0 8 t0 lw,
  ra 12 t0 lw,
  t0 mscratch csrr,
  mret,

\ stop_program: forget the characters that are waiting, and return to the prompt.
label stop_program
  t0 to input_start la,
  t1 0 t0 sw,
label stop_and_report
  ip to stopped_thread la,
  to start_again j,

\ STOP-PROGRAM ( -- ) stop the program that was running, as Ctrl-C does. It is for words
\ that interrupts run.
header STOP-PROGRAM
address-of stop_and_report

label saved_registers
  20 cells zeros

label stopped_thread
word-cell report-stopped

\ report-stopped ( cause -- ) The program may have been in the middle of a line.
:internal report-stopped cr s" stopped" type cr abort ;

\ receive_character: wait for a character, and return its code in a0. Uses t0 and t1.
label receive_character
  t0 to input_start load,
label wait_for_character
  t1 to input_end load,
  t0 t1 to wait_for_character beq,
  a0 to input_buffer la,
  a0 a0 t0 add,
  a0 0 a0 lbu,
  t0 t0 1 addi,
  t0 t0 255 andi,
  t1 to input_start la,
  t0 0 t1 sw,
  to listen_to_console j,   \ there is room now, and that code returns for us

\ run_handler: run the word whose address is in TIMER-HANDLER or DEVICE-HANDLER. It has
\ stacks of its own, so it does not matter what the program was doing with its stacks.
\ It can change any register that Forth uses, so save them all.
label run_handler
  t0 to saved_registers la,
  t1 0 t0 sw,
  t2 4 t0 sw,
  a0 8 t0 sw,
  ra 12 t0 sw,
  a1 16 t0 sw,
  a2 20 t0 sw,
  a3 24 t0 sw,
  a4 28 t0 sw,
  a5 32 t0 sw,
  a6 36 t0 sw,
  a7 40 t0 sw,
  t3 44 t0 sw,
  t4 48 t0 sw,
  t5 52 t0 sw,
  t6 56 t0 sw,
  psp 60 t0 sw,
  rsp 64 t0 sw,
  ip 68 t0 sw,
  tos 72 t0 sw,
  psp to handler_data_stack_top la,
  rsp to handler_return_stack_top la,
  ip to handler_thread la,
  to next j,

label handler_thread
word-cell run-right-handler
word-cell end-handler

:internal run-right-handler
  interrupt-is-from-outside if device-handler else timer-handler then @ execute ;

\ interrupt-is-from-outside ( -- flag ) The processor remembers the cause.
internal interrupt-is-from-outside
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  tos mcause csrr,
  tos tos is-from-outside andi,
  to next j,

\ TIMER-HANDLER ( -- address ) the cell that says which word to run.
header TIMER-HANDLER
address-of variable_code
  0 ,

\ DEVICE-HANDLER ( -- address ) the same, for devices other than the timer and the
\ console. That word must deal with whatever the device needs, or the interrupt will
\ happen again at once.
header DEVICE-HANDLER
address-of variable_code
  0 ,

\ end-handler ( -- ) go back to the program that was interrupted.
internal end-handler
code-field
  t0 to saved_registers la,
  a1 16 t0 lw,
  a2 20 t0 lw,
  a3 24 t0 lw,
  a4 28 t0 lw,
  a5 32 t0 lw,
  a6 36 t0 lw,
  a7 40 t0 lw,
  t3 44 t0 lw,
  t4 48 t0 lw,
  t5 52 t0 lw,
  t6 56 t0 lw,
  psp 60 t0 lw,
  rsp 64 t0 lw,
  ip 68 t0 lw,
  tos 72 t0 lw,
  to interrupt_is_over j,   \ that code puts back the others

\ CRITICAL ( word -- ) run a word without interrupts. They wait until it has finished.
\ Use this for a word that changes data which an interrupt uses too. A critical word can
\ run another one, because this only turns interrupts on again if they were on before.
: CRITICAL hold-interrupts >r execute r> allow-interrupts ;

\ hold-interrupts ( -- before ) turn interrupts off. BEFORE is not 0 if they were on.
internal hold-interrupts
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  t0 interrupts-on li,
  tos t0 mstatus csrrc,     \ this gives the old value too
  tos tos interrupts-on andi,
  to next j,

\ allow-interrupts ( before -- ) turn them on again, if they were on.
internal allow-interrupts
code-field
  zero tos mstatus csrrs,
  tos 0 psp lw,
  psp psp 4 addi,
  to next j,
