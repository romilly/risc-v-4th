
\ The assembler. It turns instructions into machine code, and adds them to the
\ dictionary. An instruction is a Forth word, so it comes after its registers and
\ numbers. They are in the same order as in the GNU assembler:
\   GNU     lw t0, 8(s2)      add t0, t1, t2
\   Forth   t0 8 s2 lw,       t0 t1 t2 add,
\ The comma is a reminder that the word adds something to the dictionary.

vocabulary assembler
also assembler definitions

\ A register is just its number.
 0 constant zero    1 constant ra     2 constant sp     3 constant gp
 4 constant tp      5 constant t0     6 constant t1     7 constant t2
 8 constant s0      9 constant s1    10 constant a0    11 constant a1
12 constant a2     13 constant a3    14 constant a4    15 constant a5
16 constant a6     17 constant a7    18 constant s2    19 constant s3
20 constant s4     21 constant s5    22 constant s6    23 constant s7
24 constant s8     25 constant s9    26 constant s10   27 constant s11
28 constant t3     29 constant t4    30 constant t5    31 constant t6

\ What Forth uses them for. See start.fs.
sp constant psp    s1 constant rsp    s2 constant ip
s3 constant tos    t0 constant w      t1 constant x

\ Every instruction is one cell. Each kind has fixed bits that say what it does, and
\ fields for registers and numbers. Below, each instruction is made by a word for its
\ format, which is given the fixed bits. When the instruction runs, it puts the other
\ fields in place. The RISC-V manual shows the formats in a chapter of tables.
: field ( bits value position -- bits ) lshift or ;
: to-register ( register bits -- bits ) swap 7 field ;
: from-register ( register bits -- bits ) swap 15 field ;

\ to from from name,     and also     to from number name,
\ The last field is at bit 20 in both. A number has 12 bits, and any more are lost.
: register-format ( bits "name" -- )
  create , does> @ swap 20 field from-register to-register , ;

hex
00000033 register-format add,       40000033 register-format sub,
00001033 register-format sll,       00002033 register-format slt,
00003033 register-format sltu,      00004033 register-format xor,
00005033 register-format srl,       40005033 register-format sra,
00006033 register-format or,        00007033 register-format and,

02000033 register-format mul,       02001033 register-format mulh,
02002033 register-format mulhsu,    02003033 register-format mulhu,
02004033 register-format div,       02005033 register-format divu,
02006033 register-format rem,       02007033 register-format remu,

00000013 register-format addi,      00002013 register-format slti,
00003013 register-format sltiu,     00004013 register-format xori,
00006013 register-format ori,       00007013 register-format andi,
00001013 register-format slli,      00005013 register-format srli,
40005013 register-format srai,

\ Some registers are only for controlling the processor, and have numbers of their own,
\ such as 304 in base 16 for MIE. These give the old value, and change some of the bits.
00002073 register-format csrrs,     \ to from register csrrs, sets the bits of FROM
00003073 register-format csrrc,     \ to from register csrrc, clears them
decimal

\ to offset base name,
: load-format ( bits "name" -- )
  create , does> @ from-register swap 20 field to-register , ;

hex
00000003 load-format lb,            00001003 load-format lh,
00002003 load-format lw,            00004003 load-format lbu,
00005003 load-format lhu,           00000067 load-format jalr,
decimal

\ from offset base name,
\ The offset is in two parts: its lowest 5 bits, and the other 7.
: store-offset ( offset -- bits ) dup 31 and 7 lshift swap -32 and 20 lshift or ;
: store-format ( bits "name" -- )
  create , does> @ from-register swap store-offset or swap 20 field , ;

hex
00000023 store-format sb,           00001023 store-format sh,
00002023 store-format sw,
decimal

\ Take some bits of a number, given by a mask, and move them left.
: move-bits ( number bits mask distance -- number bits )
  >r >r over r> and r> lshift or ;

\ from from address name,        The address must be less than 4096 bytes away.
\ The instruction holds the distance to the address, with its bits in a strange order.
\ This keeps most of them in the same places as in the other formats.
: check-distance ( distance limit -- distance )
  2dup negate < >r over > 0= r> or abort" this is too far away" ;
: branch-distance ( distance -- bits )
  4096 check-distance
  0
  30 7 move-bits                    \ bits 1 to 4
  2016 20 move-bits                 \ bits 5 to 10
  4096 19 move-bits                 \ bit 12, which is the sign
  swap 2048 and 4 rshift or ;       \ bit 11
: branch-format ( bits "name" -- )
  create , does> @ swap here - branch-distance or
  swap 20 field from-register , ;

hex
00000063 branch-format beq,         00001063 branch-format bne,
00004063 branch-format blt,         00005063 branch-format bge,
00006063 branch-format bltu,        00007063 branch-format bgeu,
decimal

\ Jump to an address, and put the address to return to in a register. The address
\ must be less than 1048576 bytes away.
: jump-distance ( distance -- bits )
  1048576 check-distance
  0
  2046 20 move-bits                 \ bits 1 to 10
  2048 9 move-bits                  \ bit 11
  1044480 0 move-bits               \ bits 12 to 19
  1048576 11 move-bits              \ bit 20, which is the sign
  swap drop ;
: jal, ( to address -- ) here - jump-distance 111 or to-register , ;

\ These set the upper 20 bits of a register. AUIPC, adds the address that it is at.
: lui, ( to number -- ) 12 lshift 55 or to-register , ;
: auipc, ( to number -- ) 12 lshift 23 or to-register , ;

\ Shorthands for common uses of the instructions above.
: mv, ( to from -- ) 0 addi, ;
: neg, ( to from -- ) zero swap sub, ;
: seqz, ( to from -- ) 1 sltiu, ;
: sltz, ( to from -- ) zero slt, ;
: j, ( address -- ) zero swap jal, ;
: jr, ( register -- ) zero 0 rot jalr, ;
: ret, ( -- ) ra jr, ;
: call, ( address -- ) ra swap jal, ;

\ Load an address, or the cell at an address. Each takes two instructions, because the
\ distance needs up to 32 bits. AUIPC, adds the upper 20 bits to its own address, and
\ the second instruction adds the other 12. As in LI, the second might subtract, and
\ adding 2048 allows for that.
: upper-bits ( distance -- bits ) 2048 + -4096 and ;
: lower-bits ( distance -- bits ) 20 lshift ;
: pair, ( to distance second-instruction -- )
  >r
  2dup upper-bits 23 or to-register ,
  lower-bits r> or over swap from-register to-register , ;
: la, ( to address -- ) here - 19 pair, ;           \ with ADDI,
: load, ( to address -- ) here - 8195 pair, ;       \ with LW,

\ Make sure that the processor sees instructions that have just been written.
: fence.i, ( -- ) 4111 , ;

: beqz, ( from address -- ) zero swap beq, ;
: bnez, ( from address -- ) zero swap bne, ;
: bgez, ( from address -- ) zero swap bge, ;
: bltz, ( from address -- ) zero swap blt, ;
: bgtu, ( from1 from2 address -- ) >r swap r> bltu, ;
: bleu, ( from1 from2 address -- ) >r swap r> bgeu, ;

\ Load any number. ADDI, can add from -2048 to 2047. A larger number needs LUI, first.
\ If ADDI, will then subtract, LUI, must load one more. Adding 2048 does that.
: small? ( number -- flag ) dup -2049 > swap 2048 < and ;
: li, ( to number -- )
  dup small? if zero swap addi, exit then
  2dup 2048 + 12 rshift lui,
  dup 4095 and if over swap addi, else 2drop then ;

\ Labels. LABEL AGAIN gives a name to the next address, and TO AGAIN gives the address.
\ TO also works before the label has been placed:
\   tos to done beqz,  ...  label done
\ In that case, the branch is compiled with no distance, and LABEL puts it right later.
\
\ A label is a word in a vocabulary of its own, but without a code field. It has two
\ cells: its address, or 0 if it has not been placed, and a list of the branches that
\ are waiting for it. Each item in the list is also two cells: the next item, and the
\ address of the branch. A cell that will hold the label's address can wait too.
\
\ None of this can be at HERE, because the instructions are going there. So the labels
\ have space of their own, and SWITCH-SPACE changes HERE from one to the other.
wordlist constant labels
create label-space 8192 allot
variable label-here
: switch-space ( -- ) here label-here @ here - allot label-here ! ;

\ Code that is being written for another kernel will run at another address, which is
\ called its target address. This is how far away it is. For a CODE word, it is 0.
variable image-offset
: >target ( address -- target ) image-offset @ + ;

: new-labels ( -- ) 0 labels ! label-space label-here ! 0 image-offset ! ;
new-labels

\ Making a header changes which word is the newest, but that must still be the one that
\ is being written in machine code.
: make-label ( address length vocabulary -- )
  newest @ >r get-current >r
  set-current switch-space
  make-header reveal 0 , 0 ,
  switch-space r> set-current r> newest ! ;

\ Find a label, or make it if this is the first time that it is used.
: label-in ( address length vocabulary -- label )
  >r
  2dup r@ search-wordlist 0=
  if 2dup r@ make-label 2dup r@ search-wordlist drop then
  r> drop >r 2drop r> ;
: find-label ( "name" -- label ) parse-name labels label-in ;

\ Add the next instruction or cell to the list of those that are waiting for a label.
: wait-for ( label -- )
  cell+ here swap switch-space      \ ( branch list )
  here over @ , swap ! ,
  switch-space ;

: to ( "name" -- address )
  find-label dup @ ?dup if swap drop else wait-for here then ;

\ Add a cell that holds the target address of a label.
: label-cell ( label -- )
  dup @ ?dup if swap drop >target , else wait-for 0 , then ;
: address-of ( "name" -- ) find-label label-cell ;

\ Finish something that was waiting for a label, which is now at HERE. A cell is still
\ 0, and gets the target address. Anything else is an instruction, and gets the
\ distance. Its lowest 7 bits say what kind it is: 111 is a jump, and 23 is the first
\ of a pair.
: add-bits ( bits address -- ) swap over @ or swap ! ;
: connect-pair ( distance address -- )
  2dup cell+ swap lower-bits swap add-bits
  swap upper-bits swap add-bits ;
: connect ( address -- )
  dup @ 0= if here >target swap ! exit then
  here over - swap                  \ ( distance address )
  dup @ 127 and 23 = if connect-pair exit then
  dup @ 127 and 111 =
  if swap jump-distance else swap branch-distance then
  swap add-bits ;

: place ( label -- )
  dup @ abort" this label has been used already"
  here 3 and abort" this is not at a multiple of 4"
  here over ! cell+ @
  begin dup while dup cell+ @ connect @ repeat drop ;
: label ( "name" -- ) find-label place ;

\ Report a label that was never placed. The headers in a vocabulary are a list, and the
\ layout of a header is in image.fs.
: label-name ( header -- address length ) 1+ count ;
: check-labels ( vocabulary -- )
  @
  begin dup while
    dup label-name 2dup + aligned @ 0= if type ."  ?" cr abort then
    2drop 1 cells - @
  repeat drop ;

\ The end of a word in machine code. Nothing can find the word until this has run.
: end-code ( -- ) labels check-labels next j, fence.i reveal previous ;

previous definitions also assembler

\ Start a word in machine code. Its code field points to the instructions, which come
\ just after it. Until END-CODE, the assembler's words can be used.
\   CODE DOUBLE  tos tos tos add,  END-CODE
: code ( "name" -- )
  parse-name make-header
  here cell+ ,
  new-labels also assembler ;

previous
