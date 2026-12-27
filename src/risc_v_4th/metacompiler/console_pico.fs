\ The console for a Pico 2 or a Pico Plus 2 W, which is a UART. See uart_pico.fs.

\ send_character: send the character code in a0. Uses t0 and t1.
label send_character
  t0 uart li,
label wait_until_ready
  t1 uart-flags t0 lw,
  t1 t1 cannot-send andi,
  t1 to wait_until_ready bnez,
  a0 uart-data t0 sw,
  ret,

\ receive_character: wait for a character, and return its code in a0. Uses t0.
label receive_character
  t0 uart li,
label wait_for_character
  a0 uart-flags t0 lw,
  a0 a0 nothing-received andi,
  a0 to wait_for_character bnez,
  a0 uart-data t0 lbu,      \ the other bits say what went wrong
  ret,

\ stop: do nothing until the board is reset. This does not return.
label stop
  to stop j,
