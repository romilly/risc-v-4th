# Connects UART1 to two pins: GP4 sends, and GP5 receives. On a Pico 2 these are pins 6
# and 7, and on a Pico Plus 2 W they are also in the Qw/ST socket.

        .equ    PERIPHERAL_CLOCK_CONTROL, 0x48  # in CLOCKS
        .equ    CLOCK_ENABLE, 0x800             # bit 11

        .equ    UART1_RESET, 0x08000000         # bit 27
        .equ    PADS_RESET, 0x200               # bit 9
        .equ    PINS_RESET, 0x40                # bit 6

        .equ    PINS, 0x40028000                # what each pin is connected to
        .equ    PIN_4_FUNCTION, 0x24
        .equ    PIN_5_FUNCTION, 0x2c
        .equ    UART_FUNCTION, 2

        .equ    PADS, 0x40038000                # the electrics of each pin
        .equ    PAD_4, 0x14
        .equ    PAD_5, 0x18

        .equ    UART, 0x40078000                # UART1 (section 12.1)
        .equ    UART_DATA, 0x00
        .equ    UART_FLAGS, 0x18
        .equ    UART_DIVISOR, 0x24
        .equ    UART_DIVISOR_FRACTION, 0x28
        .equ    UART_FORMAT, 0x2c
        .equ    UART_CONTROL, 0x30

# set_up_uart: 115200 bits per second, with 8 bits to a character, no parity
# and one stop bit.
set_up_uart:
        # The UART needs a clock before it can come out of reset. Choosing no
        # other source gives it the system clock, at 150 MHz.
        li      t0, CLOCKS
        li      t1, CLOCK_ENABLE
        sw      t1, PERIPHERAL_CLOCK_CONTROL(t0)
        mv      t2, ra
        li      a0, UART1_RESET + PADS_RESET + PINS_RESET
        call    end_reset
        mv      ra, t2

        # The UART needs 16 clock cycles for each bit, and 150 MHz divided by
        # 16 times 115200 is 81 and 24/64.
        li      t0, UART
        li      t1, 81
        sw      t1, UART_DIVISOR(t0)
        li      t1, 24
        sw      t1, UART_DIVISOR_FRACTION(t0)
        li      t1, 0x70                # 8 bits, and queues for 32 characters
        sw      t1, UART_FORMAT(t0)
        li      t1, 0x301               # turn on receiving, sending and the UART
        sw      t1, UART_CONTROL(t0)

        li      t0, PINS
        li      t1, UART_FUNCTION
        sw      t1, PIN_4_FUNCTION(t0)
        sw      t1, PIN_5_FUNCTION(t0)
        # Pins are cut off from the chip until bit 8 is cleared. Bit 6 lets the
        # chip read the pin, bit 4 is for medium strength, and bit 1 ignores
        # electrical noise. Bit 3 pulls the receiving pin high, so that it is
        # quiet when no cable is connected.
        li      t0, PADS
        li      t1, 0x52
        sw      t1, PAD_4(t0)
        li      t1, 0x5a
        sw      t1, PAD_5(t0)
        ret
