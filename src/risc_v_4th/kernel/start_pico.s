# The first code to run on a Pico 2 or a Pico Plus 2 W. It sets up the board, then starts
# Forth in the same way as on any other board. Section numbers in the Pico's
# files refer to the RP2350 datasheet.

# Writing to a register's address plus this clears only the bits that are 1 in
# the word written, and plus the other sets them (section 2.1.3).
        .equ    SET, 0x2000
        .equ    CLEAR, 0x3000

# Each part of the chip has a bit in these registers.
        .equ    RESETS, 0x40020000
        .equ    RESET_DONE, 0x08

        .globl  start_board             # the linker needs to find this
start_board:
        call    set_up_clock
        call    set_up_uart
        j       start

# The chip looks for this marker, which says that this is a RISC-V program for
# the RP2350. It then switches from Arm to RISC-V if it needs to, and runs the
# program from its first address (section 5.9.5).
        .balign 4
        .word   0xffffded3              # the marker starts here
        .word   0x11010142              # a program, for RISC-V, on an RP2350
        .word   0x000001ff              # there is nothing more to say
        .word   0                       # and there are no more markers
        .word   0xab123579              # the marker ends here

# end_reset: most of the chip is held in reset until it is needed. Release the
# parts whose bits are in a0, and wait until they are ready. Uses t0 and t1.
end_reset:
        li      t0, RESETS + CLEAR
        sw      a0, 0(t0)
        li      t0, RESETS
wait_for_reset:
        lw      t1, RESET_DONE(t0)
        and     t1, t1, a0
        bne     t1, a0, wait_for_reset
        ret
