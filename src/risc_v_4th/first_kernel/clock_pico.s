# The Pico's clock.

        .equ    CLOCKS, 0x40010000
        .equ    SYSTEM_CLOCK_CONTROL, 0x3c
        .equ    SYSTEM_CLOCK_SELECTED, 0x44

        .equ    PLL_RESET, 0x4000       # bit 14

        .equ    CRYSTAL, 0x40048000
        .equ    CRYSTAL_STATUS, 0x04
        .equ    CRYSTAL_STARTUP, 0x0c

        .equ    PLL, 0x40050000
        .equ    PLL_POWER, 0x04
        .equ    PLL_MULTIPLIER, 0x08
        .equ    PLL_DIVIDERS, 0x0c

# set_up_clock: run at 150 MHz, instead of the slow and inexact clock that the
# chip starts with. The speed of the UART depends on this (sections 8.1 to 8.6).
set_up_clock:
        # Use the slow clock while changing the fast one.
        li      t0, CLOCKS
        sw      zero, SYSTEM_CLOCK_CONTROL(t0)
wait_for_slow_clock:
        lw      t1, SYSTEM_CLOCK_SELECTED(t0)
        andi    t1, t1, 1
        beqz    t1, wait_for_slow_clock

        # Start the 12 MHz crystal, allowing it 6 ms to settle.
        li      t0, CRYSTAL
        li      t1, 282                 # in units of 256 cycles
        sw      t1, CRYSTAL_STARTUP(t0)
        li      t1, 0xfabaa0            # enable, for a crystal of 1 to 15 MHz
        sw      t1, 0(t0)
wait_for_crystal:
        lw      t1, CRYSTAL_STATUS(t0)
        bgez    t1, wait_for_crystal    # the top bit means it is stable

        # The PLL multiplies the crystal by 125, to get 1500 MHz. Then it
        # divides that by 5 and by 2.
        li      t0, RESETS + SET
        li      t1, PLL_RESET
        sw      t1, 0(t0)
        mv      t2, ra
        li      a0, PLL_RESET
        call    end_reset
        mv      ra, t2
        li      t0, PLL
        li      t1, 125
        sw      t1, PLL_MULTIPLIER(t0)
        li      t1, 0x0c                # power on all but the dividers
        sw      t1, PLL_POWER(t0)
wait_for_pll:
        lw      t1, 0(t0)
        bgez    t1, wait_for_pll        # the top bit means it is steady
        li      t1, 0x52000             # 5 in bits 16 to 18, 2 in bits 12 to 14
        sw      t1, PLL_DIVIDERS(t0)
        li      t1, 0x04                # power on the dividers too
        sw      t1, PLL_POWER(t0)

        # Switch to the PLL.
        li      t0, CLOCKS
        li      t1, 1
        sw      t1, SYSTEM_CLOCK_CONTROL(t0)
wait_for_fast_clock:
        lw      t1, SYSTEM_CLOCK_SELECTED(t0)
        andi    t1, t1, 2
        beqz    t1, wait_for_fast_clock
        ret
