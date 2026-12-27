\ Connects UART1 to two pins: GP4 sends, and GP5 receives. On a Pico 2 these are pins 6
\ and 7, and on a Pico Plus 2 W they are also in the Qw/ST socket.

\ set_up_uart: 115200 bits per second, with 8 bits to a character, no parity
\ and one stop bit.
label set_up_uart
  \ The UART needs a clock before it can come out of reset. Choosing no other source
  \ gives it the system clock, at 150 MHz.
  t0 clocks li,
  t1 clock-enable li,
  t1 peripheral-clock-control t0 sw,
  t2 ra mv,
  a0 uart1-reset pads-reset + pins-reset + li,
  to end_reset call,
  ra t2 mv,
  \ The UART needs 16 clock cycles for each bit, and 150 MHz divided by 16 times
  \ 115200 is 81 and 24/64.
  t0 uart li,
  t1 81 li,
  t1 uart-divisor t0 sw,
  t1 24 li,
  t1 uart-divisor-fraction t0 sw,
  t1 8-bits-and-queues li,
  t1 uart-format t0 sw,
  t1 uart-on li,
  t1 uart-control t0 sw,
  \ Connect the pins. The numbers for their electrics are explained in
  \ constants_pico.fs.
  t0 pins li,
  t1 uart-function li,
  t1 pin-4-function t0 sw,
  t1 pin-5-function t0 sw,
  t0 pads li,
  t1 sending-pad li,
  t1 pad-4 t0 sw,
  t1 receiving-pad li,
  t1 pad-5 t0 sw,
  ret,
