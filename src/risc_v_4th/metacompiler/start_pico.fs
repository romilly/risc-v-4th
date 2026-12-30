\ The first code to run on a Pico 2 or a Pico Plus 2 W. It sets up the board, then
\ starts Forth in the same way as on any other board.
\
\ The chip looks for the marker after the code, which says that this is a RISC-V program
\ for the RP2350. It then switches from Arm to RISC-V if it needs to, and starts the
\ program (section 5.9.5).
\
\ The marker also has a load map, for a kernel that is stored in flash. It tells the
\ chip to copy the whole kernel into memory first (section 5.10.3). If the kernel is
\ there already, the chip copies nothing. The entry point makes the chip run the copy in
\ memory. Otherwise it would run the one in flash, where Forth cannot change anything.
label start_board
  to set_up_clock call,
  to set_up_uart call,
  to start j,
  hex
  ffffded3 ,                \ the marker starts here
  11010142 ,                \ a program, for RISC-V, on an RP2350
  00000344 ,                \ an entry point (section 5.9.3.4)
  memory-start ,            \ where to start
  memory-end ,              \ a stack pointer, which Forth soon replaces
  01000406 ,                \ a load map, with one part to copy
  -20 ,                     \ how far the kernel's start is from the load map
  memory-start ,            \ where to copy it
  image-length              \ how much to copy
  000008ff ,                \ there is nothing more to say, after 8 cells
  0 ,                       \ and there are no more markers
  ab123579 ,                \ the marker ends here
  0 ,                       \ this is 1 in the file for flash (see pico_kernel.py)
  decimal

\ end_reset: most of the chip is held in reset until it is needed. Release the
\ parts whose bits are in a0, and wait until they are ready. Uses t0 and t1.
label end_reset
  t0 resets clear-bits + li,
  a0 0 t0 sw,
  t0 resets li,
label wait_for_reset
  t1 reset-done t0 lw,
  t1 t1 a0 and,
  t1 a0 to wait_for_reset bne,
  ret,
