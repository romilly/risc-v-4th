\ The console for QEMU's generic RISC-V board.

\ send_character: send the character code in a0. Uses t0, t1 and t2.
label send_character
  t0 uart li,
label wait_until_ready
  t1 uart-status t0 lbu,
  t1 t1 ready-to-send andi,
  t1 to wait_until_ready beqz,
  a0 0 t0 sb,
  to copy_output j,         \ that code returns for us

\ announce_change: there is no second console here to tell.
label announce_change
  ret,

\ outside_interrupt: only the console makes interrupts here.
label outside_interrupt
  to console_interrupt j,

\ read_character: return the code of the character that is waiting in a0, or -1 if there
\ is none. Uses t0.
label read_character
  t0 uart li,
  a0 uart-status t0 lbu,
  a0 a0 has-received andi,
  a0 to nothing_is_waiting beqz,
  a0 0 t0 lbu,
  ret,
label nothing_is_waiting
  a0 -1 li,
  ret,

\ set_up_console_interrupt: tell the interrupt controller to pass on the UART's
\ interrupts, and the UART to make them. Uses t0 and t1.
label set_up_console_interrupt
  t1 1 li,
  t0 uart-priority li,
  t1 0 t0 sw,               \ 0 would mean never
  t0 interrupts-enabled li,
  t1 uart-interrupt li,
  t1 0 t0 sw,

\ listen_to_console: make an interrupt for each character that arrives. Uses t0 and t1.
label listen_to_console
  t0 uart li,
  t1 1 li,
  t1 uart-interrupts t0 sb,
  ret,

\ ignore_console: make no interrupts, but keep the characters. Uses t0.
label ignore_console
  t0 uart li,
  zero uart-interrupts t0 sb,
  ret,

\ accept_interrupt: tell the interrupt controller that this interrupt has been dealt
\ with. Do this before reading the UART, so that a character which arrives meanwhile
\ makes another one. Uses t0 and t1.
label accept_interrupt
  t0 interrupt-claim li,
  t1 0 t0 lw,               \ which interrupt it is
  t1 0 t0 sw,
  ret,

\ stop: end the emulation. This does not return.
label stop
  t0 test-device li,
  t1 power-off li,
  t1 0 t0 sw,
label wait_for_power_off
  to wait_for_power_off j,
