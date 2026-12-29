\ Talk to I2C devices, such as sensors, from a Pico 2 or a Pico Plus 2 W.
\ Connect a device's SDA to GP4, SCL to GP5, GND to GND, and its power to 3V3.
\ Load this, then type I2C-START-UP and HEX I2C-SCAN.
\ Section numbers refer to the RP2350 datasheet.
hex

\ The registers of the chip's first I2C controller, I2C0 (section 12.2.17).
40090000 constant i2c
i2c 00 + constant i2c-control
i2c 04 + constant i2c-device
i2c 10 + constant i2c-data
i2c 14 + constant i2c-high-time
i2c 18 + constant i2c-low-time
i2c 34 + constant i2c-events
i2c 54 + constant forget-no-answer
i2c 60 + constant forget-ended
i2c 6c + constant i2c-enable
i2c 70 + constant i2c-status
i2c 7c + constant i2c-hold-time

\ Starting up. Bit 4 of these registers is for I2C0 (section 7.5.3). Setting it at 2000
\ resets the controller, and at 3000 lets it go. The cell at 8 says when it is ready.
40020000 constant resets
: reset-i2c ( -- )
  10 resets 2000 + !  10 resets 3000 + !
  begin resets 8 + @ 10 and until ;

\ Function 3 of a pin is I2C. PIN-INPUT pulls the pin high, which I2C needs.
: connect-to-i2c ( pin -- ) dup pin-input  3 swap 2 * 1+ cells pin-functions + ! ;

\ Times are in ticks of the 150 MHz clock. Together, high and low take 1500 ticks, which
\ gives 100,000 bits a second. 63 is for that speed, and makes the Pico the controller.
\ Data stays for 300 nanoseconds after the clock falls.
decimal
: set-speed ( -- ) 650 i2c-high-time !  850 i2c-low-time !  45 i2c-hold-time ! ;
hex
: i2c-start-up ( -- )
  reset-i2c  0 i2c-enable !  63 i2c-control !  set-speed  1 i2c-enable !
  4 connect-to-i2c  5 connect-to-i2c ;

\ Test the wiring of a pin. A device with power pulls its pins high, so the answer is
\ true. 46 makes the chip pull the pin low, but more weakly. The pin starts low, because
\ some chips cannot pull it down from high (RP2350-E9 in the datasheet). Afterwards, use
\ I2C-START-UP again.
: pulled-high? ( pin -- flag )
  dup pin-low  dup pin-output  46 over set-pad  dup pin-bit make-input !
  1 ms pin-read ;

\ A loose wire, or a device with no power, could keep the Pico waiting for ever. So give
\ up after 50 milliseconds.
decimal
50 ticks-per-millisecond * constant patience
hex
: wait-for ( bits register -- )
  timer >r
  begin 2dup @ and 0= while
    timer r@ - patience u< 0= abort" I2C is stuck: check the wires"
  repeat
  2drop r> drop ;

\ A conversation with a device is a list of commands. Each is a byte to send, or READ.
\ Add LAST to the last one. The controller sends the device's address by itself.
100 constant read
200 constant last
: talk-to ( device -- ) 0 i2c-enable !  i2c-device !  1 i2c-enable ! ;
: i2c-command ( command -- ) 2 i2c-status wait-for  i2c-data ! ;

\ Wait for the end, and say whether the device answered. Reading a FORGET register
\ clears its event.
: answered? ( -- flag )
  200 i2c-events wait-for
  i2c-events @ 40 and 0=
  forget-no-answer @ drop  forget-ended @ drop ;
: must-answer ( -- ) answered? 0= abort" no device answered" ;

\ See which devices answer when we ask for a byte. Other addresses have special
\ meanings.
: i2c-answers? ( device -- flag )
  talk-to  read last + i2c-command  answered?  i2c-data @ drop ;
: i2c-scan ( -- ) 78 8 do i i2c-answers? if i . then loop ;

\ Most devices have numbered registers of their own, with a byte in each.
: i2c@ ( register device -- byte )
  talk-to  i2c-command  read last + i2c-command  must-answer  i2c-data @ ff and ;
: i2c! ( byte register device -- )
  talk-to  i2c-command  last + i2c-command  must-answer ;

\ Read or write several bytes in one conversation. The length must be at least 1. For a
\ device with registers, write the register's number first. Then read, and most devices
\ give the bytes from that register and the ones after it.
: if-last ( end here -- end here bits ) 2dup 1+ = last and ;

\ In the events, 4 says that a byte has arrived, and 40 that there was no answer.
: received ( -- byte )
  44 i2c-events wait-for  i2c-events @ 40 and if must-answer then
  i2c-data @ ff and ;
: i2c-read ( address length device -- )
  talk-to  over + swap
  begin 2dup > while if-last read + i2c-command  received over c!  1+ repeat
  2drop must-answer ;
: i2c-write ( address length device -- )
  talk-to  over + swap
  begin 2dup > while if-last over c@ + i2c-command  1+ repeat
  2drop must-answer ;
decimal
