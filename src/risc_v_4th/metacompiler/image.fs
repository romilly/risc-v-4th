\ Building a new kernel. This Forth puts the new kernel, or a part of it, in its own
\ dictionary. That part is called the image. It is only data here, so it does not
\ change the words that are running.
\
\ The new kernel will run at another address. Branches and jumps do not mind, because
\ they hold distances. But an address in a cell must be the one that will be right when
\ the new kernel runs, which is called its target address.

also assembler definitions

\ The Forth words of the new kernel. Each is like a label, and gives the address of the
\ word's code field. They have a vocabulary of their own, because a label can have the
\ same name as a word but another address, as NEXT does.
wordlist constant image-words
: image-word ( address length -- label ) image-words label-in ;

\ The new kernel holds the text of core.fs and the files that follow it, and compiles it
\ each time that it starts. RECEIVE-TEXT stores that text, and must be used before the
\ image is started. It takes the lines that are typed after it, without running them,
\ until it has this many characters. It answers ok to each line, so that a program can
\ tell when to send more.
variable new-text
variable new-text-length
: new-source ( -- address length ) new-text @ new-text-length @ ;
: receive-text ( length -- )
  dup new-text-length !
  here new-text !
  here +                            \ where the text will end
  begin here over < while
    ."  ok" cr
    refill drop source text, 10 c,  \ 10 is the end of a line
  repeat drop
  source >in ! drop                 \ do not interpret the last line
  align ;

\ A whole kernel has too many labels for the space that the assembler has for them, so
\ use a bigger one. Nothing checks that they fit.
create image-label-space 16384 allot

\ Start an image that will run at this target address. See IMAGE-OFFSET in assembler.fs.
variable image-start
variable image-end
: image ( target -- )
  new-labels 0 image-words !  image-label-space label-here !
  here - image-offset !
  here image-start ! ;

\ Add a cell for the length of the image, which is only known at the end. END-IMAGE
\ fills it in.
variable length-cell 0 length-cell !
: image-length ( -- ) here length-cell ! 0 , ;
: fill-in-length ( -- )
  length-cell @ ?dup if image-end @ image-start @ - swap ! then ;

\ Give an address to a label or a word that is outside the image.
: known-label ( target "name" -- ) image-offset @ - find-label ! ;
: known-word ( target "name" -- ) image-offset @ - parse-name image-word ! ;

\ Make the header of a word, which comes just before its code field. It holds
\
\   a cell    the link: the address of the header before it in this vocabulary
\   a byte    flags
\   a byte    the length of the name
\   the name  and enough zeros to reach a multiple of 4
\
\ The address of a header is that of its flags, so the link is just before it. In the
\ oldest word of a vocabulary, the link is 0.
variable last-header 0 last-header !
: zeros-to-align ( -- ) begin here 3 and while 0 c, repeat ;
: header ( "name" -- )
  last-header @ ,
  here >target last-header !
  0 c,
  parse-name 2dup dup c, text,
  zeros-to-align
  image-word place ;

\ Some words have no header, because only the kernel uses them.
: internal ( "name" -- ) parse-name image-word place ;

\ Add a cell that holds the address of a word.
: word-cell ( "name" -- ) parse-name image-word label-cell ;

\ Make space for data. What was in the memory before must not end up in the image.
: zeros ( n -- ) 0 do 0 c, loop ;

\ The code field of a primitive, which points to the machine code just after it.
: code-field ( -- ) here cell+ >target , ;

\ Finish the image. The stacks come after it, and then the space for new words. These
\ are not part of the image, but it needs their addresses. Both stacks grow down from
\ their tops.
4096 constant stack-size
1024 constant handler-stack-size    \ for words that interrupts run
: place-label ( address length -- ) labels label-in place ;
: end-image ( -- )
  here image-end !
  fill-in-length
  begin here >target 15 and while 1 allot repeat    \ go to a multiple of 16
  stack-size allot s" data_stack_top" place-label
  stack-size allot s" return_stack_top" place-label
  handler-stack-size allot s" handler_data_stack_top" place-label
  handler-stack-size allot s" handler_return_stack_top" place-label
  s" dictionary_space" place-label
  labels check-labels image-words check-labels ;

\ Print the image as hexadecimal numbers, with 32 bytes on each line.
: show-byte ( byte -- ) 0 <# # # #> type ;
: show-image ( -- )
  hex
  image-end @ image-start @ do
    i image-start @ - 31 and 0= if cr then
    i c@ show-byte
  loop
  space decimal ;

\ Numbers that the parts of the kernel use. They must be defined before the image is
\ started, because CONSTANT adds a word to the dictionary.

\ DO loops keep three cells on the return stack while they run. The top one is the
\ index, then the limit, and then the address to go to when the loop ends.
0 constant loop-index
4 constant loop-limit
8 constant loop-end
12 constant loop-size

\ Some registers are only for controlling the processor. They have instructions of their
\ own, which are not in the assembler of the first kernel.
hex
00001073 register-format csrrw,     \ to from register csrrw, writes it
00002073 register-format csrrs,     \ with ZERO as from, this only reads it
00003073 register-format csrrc,     \ clears the bits that are 1 in from
: csrr, ( to register -- ) zero swap csrrs, ;
: csrw, ( register from -- ) swap zero rot rot csrrw, ;
: mret, ( -- ) 30200073 , ;         \ leave a trap
300 constant mstatus
8 constant interrupts-on            \ a bit in MSTATUS
304 constant mie                    \ which kinds of interrupt to allow
800 constant from-outside           \ a bit in MIE, for the UART and other devices
8 constant is-from-outside          \ a bit in MCAUSE that is 0 for the timer
305 constant mtvec                  \ where to go when there is a trap
340 constant mscratch               \ not used by the processor
341 constant mepc                   \ where MRET, goes
342 constant mcause                 \ what caused the trap
decimal

\ Characters that ACCEPT deals with.
3 constant ctrl-c                   \ this never reaches ACCEPT
4 constant end-of-input             \ tests send this when there is no more
8 constant backspace-key
10 constant new-line
13 constant return-key
127 constant delete-key

\ Where each part is in a header. HEADER explains the layout. Then the flags: one for a
\ word that runs even when Forth is compiling, and one for a word that only works inside
\ a definition.
-4 constant header-link
0 constant header-flags
1 constant header-length
2 constant header-name
1 constant immediate-flag
2 constant compile-only-flag

\ Set a flag in the header of the newest word.
: set-flag ( flag -- ) last-header @ image-offset @ - dup c@ rot or swap c! ;
: compile-only ( -- ) compile-only-flag set-flag ;

\ The compiler for the new kernel. It turns a definition into a list of addresses, as
\ Forth's own compiler does, but they are the addresses of words in the new kernel. It
\ also works before those words have been made.
\
\ Some words must be run instead, such as IF, and ; at the end. They are in this
\ vocabulary.
vocabulary image-compiler

: compile-word ( address length -- ) image-word label-cell ;
: compile-number ( n -- ) s" LIT" compile-word , ;
: compile-name ( address length -- )
  2dup ['] image-compiler >body search-wordlist
  if >r 2drop r> execute exit then
  number? if compile-number else compile-word then ;

\ Compile text in the same way as S" does in core.fs: a branch over the text, and then
\ its address and length.
: compile-text ( "text" -- )
  s" BRANCH" compile-word here 0 ,
  [char] " parse dup >r
  here >target >r text, zeros-to-align
  here >target swap !
  r> compile-number r> compile-number ;

\ Compile names until ; says that the definition is complete. It can have many lines.
variable compiling
: compile-body ( -- )
  s" enter" labels label-in label-cell
  true compiling !
  begin compiling @ while
    parse-name dup
    if compile-name
    else 2drop cr refill 0= abort" this definition has no end" then
  repeat ;
: end-body ( -- ) s" EXIT" compile-word false compiling ! ;

\ These work like the words with the same names in core.fs, but the addresses that they
\ compile are target addresses. ADDRESS-OF compiles the address of a label, as a number.
\ Each word replaces the usual one from there on, so the ones that others need, such as
\ S" and ;, come last.
also image-compiler definitions
: address-of s" LIT" compile-word address-of ;
: ['] s" LIT" compile-word word-cell ;
: [char] char compile-number ;
: begin here ;
: until s" 0BRANCH" compile-word >target , ;
: again s" BRANCH" compile-word >target , ;
: repeat
  again                                     \ go back to BEGIN
  here >target swap ! ;                     \ WHILE comes here at the end
: while s" 0BRANCH" compile-word here 0 , swap ;
: then here >target swap ! ;
: else s" BRANCH" compile-word here 0 , swap here >target swap ! ;
: if s" 0BRANCH" compile-word here 0 , ;
: \ postpone \ ; immediate
: ( postpone ( ; immediate
: s" compile-text ;
: ; end-body ;
previous definitions

\ Define a word in the new kernel, with a header or without one. These must come last in
\ this file, because they take the place of the usual words from here on.
: immediate immediate-flag set-flag ;
: :internal ( "name" -- ) internal compile-body ;
: : ( "name" -- ) header compile-body ;

previous definitions
