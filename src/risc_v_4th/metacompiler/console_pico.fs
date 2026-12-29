\ The console for a Pico 2 or a Pico Plus 2 W, which is a UART. See uart_pico.fs.
\ USB is a second console, which copy.fs and usb_pico.fs look after.

\ send_character: send the character code in a0. Uses t0, t1 and t2.
label send_character
  t0 uart li,
label wait_until_ready
  t1 uart-flags t0 lw,
  t1 t1 cannot-send andi,
  t1 to wait_until_ready bnez,
  a0 uart-data t0 sw,
  to copy_output j,         \ that code returns for us

\ announce_change: there is something to send by USB, or room for more characters from
\ it. Interrupt Forth, so that RUN-USB in usb_pico.fs can deal with it. Uses t0.
label announce_change
  t0 make-usb-interrupt li,
  zero t0 meifa csrrs,
  ret,

\ outside_interrupt: find out whether it is from the console, or from a pin. The number
\ of the interrupt is already multiplied by 4. Uses t0.
label outside_interrupt
  t0 meinext csrr,
  t0 t0 uart-interrupt-number negate addi,
  t0 to is_from_console beqz,
  to run_handler j,         \ this is too far away for a branch
label is_from_console
  to console_interrupt j,

\ read_character: return the code of the character that is waiting in a0, or -1 if there
\ is none. Uses t0.
label read_character
  t0 uart li,
  a0 uart-flags t0 lw,
  a0 a0 nothing-received andi,
  a0 to nothing_is_waiting bnez,
  a0 uart-data t0 lbu,      \ the other bits say what went wrong
  ret,
label nothing_is_waiting
  a0 -1 li,
  ret,

\ set_up_console_interrupt: tell the processor to accept interrupts from the UART and
\ the pins, and the UART to make them. The UART goes first if both are waiting, so that
\ Ctrl-C works even if a pin never stops changing. Uses t0 and t1.
label set_up_console_interrupt
  t0 put-uart-first li,
  zero t0 meipra csrrw,
  t0 allow-pin-interrupts li,
  zero t0 meiea csrrw,
  t0 allow-uart-interrupt li,
  zero t0 meiea csrrw,

\ listen_to_console: make interrupts when characters arrive. Uses t0 and t1.
label listen_to_console
  t0 uart li,
  t1 when-received li,
  t1 uart-interrupts t0 sw,
  to announce_change j,

\ ignore_console: make no interrupts, but keep the characters. Uses t0.
label ignore_console
  t0 uart li,
  zero uart-interrupts t0 sw,
  ret,

\ accept_interrupt: there is nothing to do. The UART's interrupt ends when all of its
\ characters have been read.
label accept_interrupt
  ret,

\ stop: do nothing until the board is reset. This does not return.
label stop
  to stop j,
