# The console for QEMU's generic RISC-V board, called virt. The addresses
# come from the device tree that QEMU prints with -machine virt,dumpdtb=FILE.

        .equ    UART, 0x10000000        # a 16550 UART
        .equ    UART_STATUS, 5          # offset of its line status register
        .equ    READY_TO_SEND, 0x20     # status bit: the transmitter is empty
        .equ    HAS_RECEIVED, 0x01      # status bit: a character is waiting

        .equ    TEST_DEVICE, 0x100000   # controls the emulator itself
        .equ    POWER_OFF, 0x5555

# send_character: send the character code in a0. Uses t0 and t1.
send_character:
        li      t0, UART
wait_until_ready:
        lbu     t1, UART_STATUS(t0)
        andi    t1, t1, READY_TO_SEND
        beqz    t1, wait_until_ready
        sb      a0, 0(t0)
        ret

# receive_character: wait for a character, and return its code in a0. Uses t0.
receive_character:
        li      t0, UART
wait_for_character:
        lbu     a0, UART_STATUS(t0)
        andi    a0, a0, HAS_RECEIVED
        beqz    a0, wait_for_character
        lbu     a0, 0(t0)
        ret

# stop: end the emulation. This does not return.
stop:
        li      t0, TEST_DEVICE
        li      t1, POWER_OFF
        sw      t1, 0(t0)
wait_for_power_off:
        j       wait_for_power_off
