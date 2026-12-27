\ Numbers for QEMU's generic RISC-V board, called virt. The addresses come from the
\ device tree that QEMU prints with -machine virt,dumpdtb=FILE.

also assembler definitions
hex

80000000 constant memory-start      \ QEMU starts running here

10000000 constant uart              \ a 16550 UART
5 constant uart-status              \ offset of its line status register
20 constant ready-to-send           \ status bit: the transmitter is empty
01 constant has-received            \ status bit: a character is waiting

01 constant uart-interrupts         \ offset of its interrupt enable register

\ The interrupt controller is a PLIC, which the RISC-V PLIC manual describes. The UART
\ has number 10.
0c000028 constant uart-priority     \ there is a cell for each number
0c002000 constant interrupts-enabled        \ there is a bit for each number
400 constant uart-interrupt         \ bit 10
0c200004 constant interrupt-claim

100000 constant test-device         \ controls the emulator itself
5555 constant power-off

decimal
previous definitions
