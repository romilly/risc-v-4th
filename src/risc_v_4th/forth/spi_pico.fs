
\ Talking to SPI devices, such as displays and memory cards. The clock is on GP10, what
\ the Pico sends is on GP11, and what it hears is on GP8. Nothing here uses those pins
\ until SPI-START-UP. Several devices can share them, and each has one more pin of its
\ own, which selects it. Section numbers refer to the RP2350 datasheet.
hex

\ The registers of the chip's second SPI controller, SPI1 (section 12.3.5).
40088000 constant spi
spi 04 + constant spi-control
spi 08 + constant spi-data
spi 0c + constant spi-status
spi 10 + constant spi-divider

\ Function 1 of a pin is SPI. The bits for pads are in pins_pico.fs.
: connect-to-spi ( pad-bits pin -- )
  swap over set-pad  1 swap 2 * 1+ cells pin-functions + ! ;

\ The clock is 150 MHz. The divider is 2, and the bits from 8 up divide it again, by
\ one more than their number. So 74 is right for 1 MHz. The 7 is for 8 bits at a time.
decimal
: spi-speed ( megahertz -- ) 74 swap / 8 lshift 7 + spi ! ;
hex
\ Bit 19 restarts SPI1 (section 7.5.3). The speed can be changed later.
: spi-start-up ( -- )
  80000 restart-part  2 spi-divider !  0a spi-speed  2 spi-control !
  5a 8 connect-to-spi  52 0a connect-to-spi  52 0b connect-to-spi ;

\ In SPI, a byte always comes back while one is being sent. In the status, 2 says that
\ there is room to send, and 4 that a byte has arrived. The Pico makes the clock, so
\ this never waits for the device. If there is no device, the byte means nothing.
: spi-wait-for ( bits -- ) begin dup spi-status @ and until drop ;
: spi-transfer ( byte -- byte )
  2 spi-wait-for spi-data !  4 spi-wait-for spi-data @ ff and ;
: spi-read ( address length -- ) over + swap ?do 0 spi-transfer i c! loop ;

\ This is in machine code, because a picture has hundreds of thousands of bytes. It does
\ not look at the bytes that come back. At the end, it waits until the chip is not busy,
\ and takes the 8 bytes that may be waiting, so that SPI-TRANSFER does not get them.
code spi-write ( address length -- )
  a0 0 psp lw,              \ a0 = the next byte, and tos = where to stop
  tos tos a0 add,
  t2 spi li,
label next-byte
  a0 tos to all-sent beq,
label wait-for-room
  t1 0c t2 lw,
  t1 t1 2 andi,
  t1 to wait-for-room beqz,
  t1 0 a0 lbu,
  t1 8 t2 sw,
  a0 a0 1 addi,
  to next-byte j,
label all-sent
  t1 0c t2 lw,
  t1 t1 10 andi,
  t1 to all-sent bnez,
  t0 8 li,
label take-next
  t1 8 t2 lw,
  t0 t0 -1 addi,
  t0 to take-next bnez,
  tos 4 psp lw,
  psp psp 8 addi,
end-code
decimal

\ Use SPI-DEVICE once for each device. It makes the pin that selects it an output, and
\ high. Then SPI-BEGIN selects the device, and SPI-END ends the conversation.
variable spi-selected
: spi-device ( pin -- ) dup pin-high pin-output ;
: spi-begin ( pin -- ) dup spi-selected ! pin-low ;
: spi-end ( -- ) spi-selected @ pin-high ;
