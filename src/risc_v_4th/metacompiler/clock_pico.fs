\ The Pico's clock.

\ set_up_clock: run at 150 MHz, instead of the slow and inexact clock that the
\ chip starts with. The speed of the UART depends on this (sections 8.1 to 8.6).
label set_up_clock
  \ Use the slow clock while changing the fast one.
  t0 clocks li,
  zero system-clock-control t0 sw,
label wait_for_slow_clock
  t1 system-clock-selected t0 lw,
  t1 t1 1 andi,
  t1 to wait_for_slow_clock beqz,
  \ Start the 12 MHz crystal, allowing it 6 ms to settle.
  t0 crystal li,
  t1 282 li,                \ in units of 256 cycles
  t1 crystal-startup t0 sw,
  t1 enable-crystal li,
  t1 0 t0 sw,
label wait_for_crystal
  t1 crystal-status t0 lw,
  t1 to wait_for_crystal bgez,      \ the top bit means it is stable
  \ The PLL multiplies the crystal by 125, to get 1500 MHz. Then it divides that by 5
  \ and by 2.
  t0 resets set-bits + li,
  t1 pll-reset li,
  t1 0 t0 sw,
  t2 ra mv,
  a0 pll-reset li,
  to end_reset call,
  ra t2 mv,
  t0 pll li,
  t1 125 li,
  t1 pll-multiplier t0 sw,
  t1 all-but-dividers li,
  t1 pll-power t0 sw,
label wait_for_pll
  t1 0 t0 lw,
  t1 to wait_for_pll bgez,          \ the top bit means it is steady
  t1 divide-by-10 li,
  t1 pll-dividers t0 sw,
  t1 everything li,
  t1 pll-power t0 sw,
  \ Switch to the PLL.
  t0 clocks li,
  t1 1 li,
  t1 system-clock-control t0 sw,
label wait_for_fast_clock
  t1 system-clock-selected t0 lw,
  t1 t1 2 andi,
  t1 to wait_for_fast_clock beqz,
  ret,
