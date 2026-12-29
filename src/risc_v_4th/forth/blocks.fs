
\ Blocks. A block is 1024 characters of source text, which the board keeps when the
\ power goes off. It is shown as 16 lines of 64 characters. Blocks have numbers from 1
\ to LAST-BLOCK. The words that read and write them are in the board's storage file.

\ One block at a time is in memory, where a program can change it. After a change,
\ UPDATE says that it must be written before another block takes its place.
create block-buffer 1024 allot
variable buffer-holds               \ the number of the block, or 0
variable must-write                 \ the same number if it was updated, or 0

: update ( -- ) buffer-holds @ must-write ! ;
: save-buffers ( -- )
  must-write @ if block-buffer must-write @ write-block  0 must-write ! then ;
: empty-buffers ( -- ) 0 buffer-holds !  0 must-write ! ;
: flush ( -- ) save-buffers empty-buffers ;

\ BUFFER is for a block that will be completely replaced, so it does not read it.
: in-buffer? ( block -- flag )
  dup 1- last-block u< 0= abort" no such block"
  buffer-holds @ = ;
: buffer ( block -- address )
  dup in-buffer? 0= if flush dup buffer-holds ! then drop block-buffer ;
: block ( block -- address )
  dup in-buffer? 0= if
    flush block-buffer over read-block  dup buffer-holds !
  then drop block-buffer ;

variable scr                        \ the last block that was listed
: list ( block -- )
  dup scr !  dup block swap         ( address block )
  cr ." block " .
  16 0 do cr i 2 .r space  dup i 64 * + 64 type loop drop cr ;

\ Replace a line of the block that was listed with the rest of the typed line. For
\ example, 3 PUT 2 LOAD puts 2 LOAD in line 3. FLUSH keeps the changes.
: put ( line "text" -- )
  dup 16 u< 0= abort" lines have numbers from 0 to 15"
  64 * scr @ block +  10 parse      ( to from length )
  dup 64 > abort" a line has only 64 characters"
  rot dup 64 bl fill swap move update ;

\ Show the first line of each block that is not empty. This compares 4 characters at a
\ time, because there may be hundreds of blocks.
create four-spaces bl c, bl c, bl c, bl c,
: is-empty? ( block -- flag )
  block 1024 over + swap do
    i @ four-spaces @ <> if unloop 0 exit then
  4 +loop -1 ;
: index ( first last -- )
  1+ swap do i is-empty? 0= if cr i 4 .r space i block 64 type then loop cr ;

\ Interpret a copy of the block, because it may use other blocks. If a block loaded
\ this one, copy that one again afterwards, so that Forth can carry on with it.
\ Blocks that load each other for ever would fill the return stack. A line that was
\ typed starts to count again, because the last one may have ended with a mistake.
create loading 1024 allot
variable nesting
: get-source ( block -- ) block loading 1024 move ;
: load ( block -- )
  blk @ 0= if 0 nesting ! then
  nesting @ 16 = abort" too many blocks are loading each other"
  1 nesting +!  blk @ >r
  dup get-source  loading 1024 rot evaluate-block
  r> dup if get-source else drop then  -1 nesting +! ;
: thru ( first last -- ) 1+ swap do i load loop ;

\ In a block, a comment ends where its line of 64 characters does. If the \ is in the
\ last place, >IN is already 1 after the end of the line, so take that away first.
: \
  blk @ if >in @ 62 + -64 and else source swap drop then >in ! ; immediate
