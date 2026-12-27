# The console for a Pico 2 or a Pico Plus 2 W, which is a UART. See uart_pico.s.

        .equ    CANNOT_SEND, 0x20       # flag: the queue to send is full
        .equ    NOTHING_RECEIVED, 0x10  # flag: no character is waiting

# send_character: send the character code in a0. Uses t0 and t1.
send_character:
        li      t0, UART
wait_until_ready:
        lw      t1, UART_FLAGS(t0)
        andi    t1, t1, CANNOT_SEND
        bnez    t1, wait_until_ready
        sw      a0, UART_DATA(t0)
        ret

# receive_character: wait for a character, and return its code in a0. Uses t0.
receive_character:
        li      t0, UART
wait_for_character:
        lw      a0, UART_FLAGS(t0)
        andi    a0, a0, NOTHING_RECEIVED
        bnez    a0, wait_for_character
        lbu     a0, UART_DATA(t0)       # the other bits say what went wrong
        ret

# stop: do nothing until the board is reset. This does not return.
stop:
        j       stop
