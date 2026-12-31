
\ Everything has been compiled, so say that Forth is ready. The version must be the same
\ as in pyproject.toml.
: version ( -- address length ) s" risc-v-4th 0.2.24" ;
: .version ( -- ) version type space ;
version type cr

\ If the first line of block 1 begins with \ START-UP, load that block, as if someone
\ had typed 1 LOAD. So a mistake leads to the prompt, and Ctrl-C can stop it. FORTH.UF2
\ does not load it, so there is always a way to put a bad one right.
\
\ Capitals and small letters differ only in the bit for 32, which is BL. So set that bit
\ in both characters before comparing them.
: marked? ( -- flag )
  s" \ start-up" 0 do                   \ this is the address, and I counts
    dup i + c@ bl or  1 block i + c@ bl or <> if drop 0 unloop exit then
  loop drop -1 ;
: type-load ( -- )
  s" 1 load" input-buffer swap move  13 input-buffer 6 + c!  7 input-end ! ;
: start-up ( -- ) kept-in-flash? if marked? if type-load then then ;
start-up
