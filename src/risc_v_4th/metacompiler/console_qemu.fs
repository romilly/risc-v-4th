\ The console for QEMU's generic RISC-V board.

\ send_character: send the character code in a0. Uses t0 and t1.
label send_character
  t0 uart li,
label wait_until_ready
  t1 uart-status t0 lbu,
  t1 t1 ready-to-send andi,
  t1 to wait_until_ready beqz,
  a0 0 t0 sb,
  ret,

\ receive_character: wait for a character, and return its code in a0. Uses t0.
label receive_character
  t0 uart li,
label wait_for_character
  a0 uart-status t0 lbu,
  a0 a0 has-received andi,
  a0 to wait_for_character beqz,
  a0 0 t0 lbu,
  ret,

\ stop: end the emulation. This does not return.
label stop
  t0 test-device li,
  t1 power-off li,
  t1 0 t0 sw,
label wait_for_power_off
  to wait_for_power_off j,
