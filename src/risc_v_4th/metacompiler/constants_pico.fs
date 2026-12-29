\ Numbers for a Pico 2 or a Pico Plus 2 W. Section numbers refer to the RP2350
\ datasheet.

also assembler definitions
hex

20000000 constant memory-start      \ the RP2350's own memory
20082000 constant memory-end

\ Writing to a register's address plus CLEAR-BITS clears only the bits that are 1 in the
\ word written, and plus SET-BITS sets them (section 2.1.3).
2000 constant set-bits
3000 constant clear-bits

\ Each part of the chip has a bit in these registers.
40020000 constant resets
08 constant reset-done
4000 constant pll-reset             \ bit 14
04000000 constant uart0-reset       \ bit 26
200 constant pads-reset             \ bit 9
40 constant pins-reset              \ bit 6

40010000 constant clocks
3c constant system-clock-control
44 constant system-clock-selected
48 constant peripheral-clock-control
800 constant clock-enable           \ bit 11

40048000 constant crystal
04 constant crystal-status
0c constant crystal-startup
fabaa0 constant enable-crystal      \ for a crystal of 1 to 15 MHz

\ The PLL makes a fast clock from the crystal.
40050000 constant pll
04 constant pll-power
08 constant pll-multiplier
0c constant pll-dividers
0c constant all-but-dividers        \ what to power on first
04 constant everything              \ and then
52000 constant divide-by-10         \ 5 in bits 16 to 18, 2 in bits 12 to 14

40028000 constant pins              \ what each pin is connected to
04 constant pin-0-function
0c constant pin-1-function
2 constant uart-function

\ The electrics of each pin. Pins are cut off from the chip until bit 8 is cleared.
\ Bit 6 lets the chip read the pin, bit 4 is for medium strength, and bit 1 ignores
\ electrical noise. Bit 3 pulls the receiving pin high, so that it is quiet when no
\ cable is connected.
40038000 constant pads
04 constant pad-0
08 constant pad-1
52 constant sending-pad
5a constant receiving-pad

40070000 constant uart              \ UART0 (section 12.1)
00 constant uart-data
18 constant uart-flags
24 constant uart-divisor
28 constant uart-divisor-fraction
2c constant uart-format
30 constant uart-control
70 constant 8-bits-and-queues       \ 8 bits, and queues for 32 characters
301 constant uart-on                \ turn on receiving, sending and the UART
20 constant cannot-send             \ flag: the queue to send is full
10 constant nothing-received        \ flag: no character is waiting
38 constant uart-interrupts
50 constant when-received           \ the queue is filling, or has waited for a time

\ Interrupts that come from outside the processor have numbers. The pins have 21 and
\ UART0 has 33 (section 3.2). MEIEA allows them, in groups of 16. The low bits choose
\ the group, and the high bits have one for each number in it (section 3.8.6.1.1).
be0 constant meiea
00200001 constant allow-pin-interrupts      \ group 1, number 5
00020002 constant allow-uart-interrupt      \ group 2, number 1

\ MEIPRA says which go first, in groups of 4 with 4 bits for each. The others have 0.
be2 constant meifa                  \ writing to it makes an interrupt happen
40000000 constant make-usb-interrupt        \ group 0, number 14

be3 constant meipra
00100008 constant put-uart-first            \ group 8, number 1

be4 constant meinext                \ 4 times the number of the interrupt to deal with
84 constant uart-interrupt-number   \ 4 times 33

decimal
previous definitions
