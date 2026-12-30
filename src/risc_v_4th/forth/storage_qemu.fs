
\ QEMU keeps its blocks in memory, so they are lost when it stops.
32 constant last-block
create stored-blocks last-block 1024 * allot
stored-blocks last-block 1024 * bl fill
: block-place ( block -- address ) 1- 1024 * stored-blocks + ;
: read-block ( address block -- ) block-place swap 1024 move ;
: write-block ( address block -- ) block-place 1024 move ;
: kept-in-flash? ( -- flag ) 0 ;
