
\ Blocks are kept in the flash, from 2 MB after its start up to 4 MB. A Pico 2 has 4 MB,
\ and Forth itself is near the start, so loading a new Forth does not change them. Leave
\ the last sector empty, because loading some other programs erases it (RP2350-E10).
\
\ Flash can only be erased in sectors of 4096 bytes. So each block has a sector of its
\ own, and if the power fails while a block is being written, the others are safe. After
\ the block comes a page of zeros, which is written last. If it is not there, the block
\ was never written, or not all of it was.
511 constant last-block
hex

\ Whether this Forth was loaded from flash, and so starts whenever the power comes on.
\ The cell is just after the marker in start_pico.fs.
: kept-in-flash? ( -- flag ) 2000003c @ ;

: block-place ( block -- address ) 1- 1000 * 10200000 + ;
create zeros-page 100 allot  zeros-page 100 erase
variable block-mark

: write-block ( address block -- )
  block-place
  dup 1000 flash-erase
  swap over 400 flash-write
  zeros-page swap 400 + 100 flash-write ;
: read-block ( address block -- )
  block-place
  dup 400 + block-mark 4 flash-read
  block-mark @ if drop 400 bl fill else swap 400 flash-read then ;
decimal
