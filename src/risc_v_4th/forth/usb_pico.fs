\ The Pico's own USB socket, as a serial port. It works at the same time as
\ the one on GP0 and GP1: Forth listens to both, and what it shows goes to both.
\
\ When a device is plugged in, the PC asks it questions, such as what it is. The chip
\ interrupts Forth when a question arrives. Section numbers refer to the RP2350
\ datasheet. The questions and answers are in the USB 2.0 specification, chapter 9, and
\ those for serial ports are in its class called CDC.
hex

\ --- The hardware

40010000 constant clocks
40020000 constant resets
40058000 constant usb-pll
40130000 constant chip-number       \ every chip has a different one (section 13.10)
50100000 constant usb-memory        \ shared by Forth and the USB controller
50110000 constant usb               \ the controller's registers (section 12.7.5)
usb 40 + constant usb-control
usb 4c + constant usb-connection
usb 50 + constant usb-status
usb 58 + constant finished-packets  \ a bit for each buffer
usb 68 + constant allow-refusing
usb 74 + constant usb-pins
usb 78 + constant usb-power
usb 8c + constant usb-events
usb 90 + constant watched-events

\ Events. Each has a bit in USB-EVENTS.
10 constant packet-finished
1000 constant pc-reset
4000 constant suspended             \ or no longer suspended
8000 constant resumed
10000 constant question-arrived

\ Reset some parts of the chip, then wait until they are ready (section 7.5).
: restart-part ( bits -- )
  dup resets 2000 + !  dup resets 3000 + !
  begin dup resets 8 + @ and over = until drop ;

\ USB needs a clock of 48 MHz. A PLL multiplies the 12 MHz crystal by 100, then divides
\ it by 5 twice. clock_pico.fs starts the other PLL in the same way.
: start-usb-clock ( -- )
  8000 restart-part
  64 usb-pll 8 + !  0c usb-pll 4 + !
  begin usb-pll @ 0< until
  55000 usb-pll 0c + !  4 usb-pll 4 + !
  800 clocks 60 + ! ;

\ --- What the device is

\ Put the bytes on the rest of the line into the dictionary.
: bytes ( "bytes" -- ) begin parse-name dup while evaluate c, repeat 2drop ;

\ Each description begins with its length and its kind. Numbers of two bytes have the
\ low byte first. In this one they are the version of USB, 2.0, then the maker, the
\ product and its version. Class 2 is for serial ports.
\
\ Warning: 1209 and 1 are an ID that anyone can use for testing, so other devices may
\ have it too. Do not use it in a product. We have asked pid.codes for an ID of our own.
create device-description
bytes 12 1  0 2  2 0 0  40  9 12  1 0  0 1  0 1 0  1

\ The device has two parts: one to control the serial port, and one for the characters.
\ The 43 is the length of all of this, and 32 asks for up to 100 milliamps.
create configuration-description
bytes 9 2  43 0  2 1 0  80 32
\ The control part has one endpoint, 81. Its notes say that it follows CDC version 1.1,
\ that the PC can set the speed, and that part 1 has the characters.
bytes 9 4  0 0 1  2 2 0 0
bytes 5 24 0  10 1
bytes 5 24 1  0 1
bytes 4 24 2  2
bytes 5 24 6  0 1
bytes 7 5  81 3  8 0  10
\ The characters go from the PC to endpoint 2, and come back from endpoint 82. A packet
\ has up to 64 of them.
bytes 9 4  1 0 2  a 0 0 0
bytes 7 5  2 2   40 0  0
bytes 7 5  82 2  40 0  0

\ Text has two bytes for each letter. First, the languages: only English.
create languages
bytes 4 3  9 4
: letters, ( address length -- ) 0 do dup i + c@ c, 0 c, loop drop ;

\ The name ends with 4 digits of the chip's number, such as risc-v-4th 3C4D, so that a PC
\ can tell two boards apart. The board compiles this each time it starts.
: chip-digits ( -- address length ) chip-number @ 0 <# # # # # #> ;
: product-letters, ( -- ) s" risc-v-4th " letters, chip-digits letters, ;
create product-name
bytes 20 3
product-letters,

\ The speed that the PC asked for: 115200, then 1 stop bit, no parity and 8 bits. USB
\ does not use it, but the PC can ask for it again.
create line-speed
bytes 0 c2 1 0  0 0 8
create chosen-configuration
bytes 0 0

\ --- Sending and receiving packets

\ Questions and answers use endpoint 0. The controller has a register for each
\ direction, and one buffer for both.
usb-memory 80 + constant sending
usb-memory 84 + constant receiving
usb-memory 100 + constant packet

\ These bits say that a packet is full, that the controller can use the buffer, and
\ whether this packet is odd or even. The odd ones have the bit.
8000 constant full
400 constant available
2000 constant odd
800 constant refused

variable rest                       \ what is left to send
variable rest-length
variable next-odd                   \ ODD or 0, for the next packet to send

\ The controller must see the length before it sees AVAILABLE (section 12.7.3.7.1).
: hand-over ( bits register -- ) 2dup ! >r available or r> ! ;

: send-packet ( -- )
  rest @ packet  rest-length @ 40 min  dup >r move
  r@ rest +!  r@ negate rest-length +!
  r> full or next-odd @ or sending hand-over
  next-odd @ odd xor next-odd ! ;
: expect-packet ( -- ) 40 odd or receiving hand-over ;

\ --- Characters

\ Endpoint 82 sends characters to the PC, and endpoint 2 receives them.
usb-memory 90 + constant sending-characters
usb-memory 94 + constant receiving-characters
usb-memory 1c0 + constant characters-in
usb-memory 200 + constant characters-out

\ The kernel keeps characters in two rings. Each has 256 places, and after the last one
\ comes the first. interrupts.fs has the ring for characters that arrive, whether from
\ USB or the UART. copy.fs has the one for characters to send.
: after ( place -- next ) 1+ ff and ;
: how-many ( start end -- n ) @ swap @ - ff and ;
: make-empty ( start end -- ) @ swap ! ;

variable next-out-odd               \ ODD or 0, for the next packet to the PC
variable next-in-odd                \ the same, for the next one from the PC
variable expecting                  \ true if a packet has not reached the ring yet
variable stopping                   \ true if Ctrl-C has arrived
variable port-is-open               \ true if a program on the PC is using the port

\ Ask for another packet, if there is room for a full one. Until then, the controller
\ makes the PC wait.
: expect-characters ( -- )
  expecting @ 0=  input-start input-end how-many c0 <  and if
    true expecting !  40 next-in-odd @ or receiving-characters hand-over
    next-in-odd @ odd xor next-in-odd !
  then ;

\ 3 is Ctrl-C. It also makes Forth forget what was typed before it.
: take-character ( character -- )
  dup 3 = if drop  input-start input-end make-empty  true stopping !  exit then
  input-end @ input-buffer + c!  input-end @ after input-end ! ;

: characters-arrived ( -- )
  receiving-characters @ 3ff and
  characters-in swap begin dup while over c@ take-character  1- swap 1+ swap repeat
  2drop  0 expecting ! ;

\ Send some of the ring, if the PC has taken the last packet. A packet could have 64
\ characters, but after a full one a PC may wait for more before it shows them. So send
\ up to 63, which is 3f.
: next-output ( -- character )
  output-start @ dup after output-start !  output-buffer + c@ ;
: send-characters ( -- )
  sending-characters @ available and if exit then
  output-start output-end how-many 3f min  dup 0= if drop exit then
  dup 0 do next-output characters-out i + c! loop
  full or next-out-odd @ or sending-characters hand-over
  next-out-odd @ odd xor next-out-odd ! ;

\ Copy output only if a program will take it, or Forth would wait for ever. The 10 is
\ there when the cable is unplugged, or the PC is asleep.
: copy-or-not ( -- )
  port-is-open @  usb-status @ 10 and 0=  and  dup copying-output !
  0= if output-start output-end make-empty then ;

\ Forget everything about the last PC, or the last time that it chose a configuration.
: start-characters ( -- )
  0 port-is-open !  copy-or-not  0 expecting !  0 next-out-odd !  0 next-in-odd !
  0 sending-characters !  0 receiving-characters ! ;

\ --- Answering questions

\ A question is 8 bytes. These are its parts.
: question ( -- n ) usb-memory @ ffff and ;
: details ( -- n ) usb-memory @ 10 rshift ;
: wanted ( -- length ) usb-memory 4 + @ 10 rshift ;

variable data-is-coming             \ true if the PC has more to say
variable new-address                \ 0, or the one that the PC has just given us

\ Send no more than the PC wants. It then sends an empty packet, to say that it is done.
: reply ( address length -- )
  wanted min rest-length ! rest !  odd next-odd !  send-packet expect-packet ;
: acknowledge ( -- ) 0 rest-length !  odd next-odd !  send-packet ;
: refuse ( -- ) 3 allow-refusing !  refused sending !  refused receiving ! ;

: describe ( -- )
  details
  dup 100 = if drop device-description 12 reply exit then
  dup 200 = if drop configuration-description 43 reply exit then
  dup 300 = if drop languages 4 reply exit then
  301 = if product-name 20 reply exit then
  refuse ;

\ Get the other endpoints ready. The numbers say what kind each is, that it interrupts,
\ and where its buffer is (section 12.7.3.7.3).
: configure ( -- )
  details chosen-configuration c!
  ac000180 usb-memory 8 + !         \ 81
  a8000200 usb-memory 10 + !        \ 82
  a80001c0 usb-memory 14 + !        \ 2
  start-characters ;

\ In a question, the low byte says what kind it is. If its top bit is set, the PC wants
\ an answer. If not, it is telling us something.
: answer-question ( -- )
  0 sending !  0 receiving !  0 data-is-coming !
  question
  dup 680 = if drop describe exit then
  dup 880 = if drop chosen-configuration 1 reply exit then
  dup 21a1 = if drop line-speed 7 reply exit then
  dup 80 and if drop refuse exit then
  dup 500 = if details new-address ! then
  dup 2221 = if details 1 and 0= 0= port-is-open ! copy-or-not then
  900 = if configure then
  wanted if true data-is-coming ! expect-packet else acknowledge then ;

\ --- Events

\ Use a new address only when the PC has our reply, because it expects that from the old
\ one.
: packet-was-sent ( -- )
  rest-length @ if send-packet exit then
  new-address @ if new-address @ usb !  0 new-address ! then ;

\ The only data that we expect here is the speed of the serial port.
: packet-was-received ( -- )
  data-is-coming @ if
    0 data-is-coming !  packet line-speed 7 move  acknowledge
  then ;

: deal-with-packets ( -- )
  finished-packets @  dup finished-packets !        \ this clears them
  dup 1 and if packet-was-sent then
  dup 2 and if packet-was-received then
  20 and if characters-arrived then ;

: forget-pc ( -- )
  80000 usb-status !  0 usb !  0 new-address !  0 data-is-coming !
  0 chosen-configuration c!  start-characters ;

\ If a word here makes a mistake, Forth returns to the prompt from there. So watch no
\ events until this has finished, or the mistake would be made again and again.
: watch-events ( -- )
  [ packet-finished pc-reset or suspended or resumed or question-arrived or ] literal
  watched-events ! ;
: run-usb ( -- )
  0 watched-events !
  usb-events @
  dup pc-reset and if forget-pc then
  dup packet-finished and if deal-with-packets then
  dup suspended and if 10 usb-status ! copy-or-not then
  dup resumed and if 800 usb-status ! copy-or-not then
  question-arrived and if 20000 usb-status ! answer-question then
  chosen-configuration c@ if expect-characters send-characters then
  watch-events
  stopping @ if 0 stopping ! stop-program then ;

\ --- Starting

\ The kernel also makes this interrupt, when it has more to send, or more room.
\
\ USB is number 14 of the interrupts from outside. be0 is MEIEA (section 3.8.6.1.1).
code allow-usb ( -- ) t0 40000000 li, zero t0 be0 csrrs, end-code
: run-devices ( -- ) run-usb run-pin-words ;
' run-devices device-handler !

\ The last line tells the PC that a device is here. The numbers before it connect the
\ controller to the socket, and say that there is power.
: usb-start-up ( -- )
  start-usb-clock  10000000 restart-part
  usb-memory 1000 0 fill
  9 usb-pins !  0c usb-power !  1 usb-control !
  watch-events allow-usb
  20010000 usb-connection ! ;
decimal
usb-start-up
