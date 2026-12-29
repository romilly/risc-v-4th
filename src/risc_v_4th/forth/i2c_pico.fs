\ Talking to I2C devices, such as sensors. A device's SDA goes to GP4, and its SCL to
\ GP5. Nothing here uses those pins until I2C-START-UP. Section numbers refer to the
\ RP2350 datasheet.
hex

\ The registers of the chip's first I2C controller, I2C0 (section 12.2.17).
40090000 constant i2c
i2c 00 + constant i2c-control
i2c 04 + constant i2c-device
i2c 10 + constant i2c-data
i2c 14 + constant i2c-high-time
i2c 18 + constant i2c-low-time
i2c 34 + constant i2c-events
i2c 54 + constant i2c-forget-no-answer
i2c 60 + constant i2c-forget-ended
i2c 6c + constant i2c-enable
i2c 70 + constant i2c-status
i2c 7c + constant i2c-hold-time

\ Function 3 of a pin is I2C. PIN-INPUT pulls the pin high, which I2C needs.
: connect-to-i2c ( pin -- ) dup pin-input  3 swap 2 * 1+ cells pin-functions + ! ;

\ Times are in ticks of the 150 MHz clock. Together, high and low take 1500 ticks, which
\ gives 100,000 bits a second. 63 is for that speed, and makes the Pico the controller.
\ Data stays for 300 nanoseconds after the clock falls.
decimal
: i2c-set-speed ( -- ) 650 i2c-high-time !  850 i2c-low-time !  45 i2c-hold-time ! ;
hex
\ Bit 4 restarts I2C0 (section 7.5.3). RESTART-PART is in usb_pico.fs. Connect the pins
\ before turning I2C on, and then wait a little, or the first message can be lost.
: i2c-start-up ( -- )
  10 restart-part  0 i2c-enable !  63 i2c-control !  i2c-set-speed
  4 connect-to-i2c  5 connect-to-i2c  1 i2c-enable !  1 ms ;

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
50 ticks-per-millisecond * constant i2c-patience
hex
: i2c-wait-for ( bits register -- )
  timer >r
  begin 2dup @ and 0= while
    timer r@ - i2c-patience u< 0= abort" I2C is stuck: check the wires"
  repeat
  2drop r> drop ;

\ A conversation with a device is a list of commands. Each is a byte to send, or
\ I2C-NEXT to ask for one. Add I2C-LAST to the last command. The controller sends the
\ device's address by itself.
100 constant i2c-next
200 constant i2c-last
: i2c-talk-to ( device -- ) 0 i2c-enable !  i2c-device !  1 i2c-enable ! ;
: i2c-command ( command -- ) 2 i2c-status i2c-wait-for  i2c-data ! ;

\ Wait for the end, and say whether the device answered. Reading a FORGET register
\ clears its event.
: i2c-answered? ( -- flag )
  200 i2c-events i2c-wait-for
  i2c-events @ 40 and 0=
  i2c-forget-no-answer @ drop  i2c-forget-ended @ drop ;
: i2c-must-answer ( -- ) i2c-answered? 0= abort" no device answered" ;

\ See which devices answer when we ask for a byte. Other addresses have special
\ meanings.
: i2c-answers? ( device -- flag )
  i2c-talk-to  i2c-next i2c-last + i2c-command  i2c-answered?  i2c-data @ drop ;
: i2c-scan ( -- ) 78 8 do i i2c-answers? if i . then loop ;

\ Most devices have numbered registers of their own, with a byte in each.
: i2c@ ( register device -- byte )
  i2c-talk-to  i2c-command  i2c-next i2c-last + i2c-command  i2c-must-answer
  i2c-data @ ff and ;
: i2c! ( byte register device -- )
  i2c-talk-to  i2c-command  i2c-last + i2c-command  i2c-must-answer ;

\ Read or write several bytes in one conversation. The length must be at least 1. For a
\ device with registers, write the register's number first. Then read, and most devices
\ give the bytes from that register and the ones after it.
: i2c-if-last ( end here -- end here bits ) 2dup 1+ = i2c-last and ;

\ In the events, 4 says that a byte has arrived, and 40 that there was no answer.
: i2c-received ( -- byte )
  44 i2c-events i2c-wait-for  i2c-events @ 40 and if i2c-must-answer then
  i2c-data @ ff and ;
: i2c-read ( address length device -- )
  i2c-talk-to  over + swap
  begin 2dup > while i2c-if-last i2c-next + i2c-command  i2c-received over c!  1+ repeat
  2drop i2c-must-answer ;
: i2c-write ( address length device -- )
  i2c-talk-to  over + swap
  begin 2dup > while i2c-if-last over c@ + i2c-command  1+ repeat
  2drop i2c-must-answer ;

\ A word that the timer runs can interrupt a program that is using I2C. So is I2C free?
\ It must be on, with nothing to send or to read (4 of these bits), and with no events
\ that the program has not seen: 200 is the end of a conversation, and 40 is no answer.
: i2c-free? ( -- flag )
  i2c-enable @ 1 =  i2c-status @ 2c and 4 =  and  i2c-events @ 240 and 0=  and ;
decimal
