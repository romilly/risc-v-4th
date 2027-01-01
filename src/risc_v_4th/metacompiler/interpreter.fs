\ The text interpreter: read a line, and run each word in it. EVALUATE does the same
\ with text that is already in memory.

\ SOURCE ( -- address length ) the line that is being interpreted.
: SOURCE address-of source_address @ address-of source_length @ ;

\ >IN ( -- address ) the cell that says how much of the line has been used.
header >IN
address-of variable_code
label to_in_contents
  0 ,

\ BLK ( -- address ) the cell with the number of the block that is being interpreted, or
\ 0 for a line that was typed. See blocks.fs.
header BLK
address-of variable_code
label blk_contents
  0 ,

\ PARSE-NAME ( -- address length ) take the next name from the line. Names are
\ separated by spaces, or by control characters such as tabs. At the end of the
\ line, the length is 0.
header PARSE-NAME
label parse_name
code-field
  a1 to source_address load,
  a2 to source_length load,
  a2 a2 a1 add,             \ a2 = the end of the line
  a3 to to_in_contents load,
  a3 a3 a1 add,             \ a3 = the next character
  t1 bl li,
label skip_next_space
  a3 a2 to name_starts bgeu,
  a0 0 a3 lbu,
  a0 t1 to name_starts bgtu,
  a3 a3 1 addi,
  to skip_next_space j,
label name_starts
  a4 a3 mv,                 \ a4 = the start of the name
label find_end_of_name
  a3 a2 to name_ends bgeu,
  a0 0 a3 lbu,
  a0 t1 to name_ends bleu,
  a3 a3 1 addi,
  to find_end_of_name j,
label name_ends
  psp psp -8 addi,
  tos 4 psp sw,
  a4 0 psp sw,
  tos a3 a4 sub,
  a3 a2 to save_position bgeu,
  a3 a3 1 addi,             \ the space after the name is used too
label save_position
  a3 a3 a1 sub,
  t0 to to_in_contents la,
  a3 0 t0 sw,
  to next j,

\ DEPTH ( -- n ) how many items were on the data stack. After an underflow, this
\ is negative.
header DEPTH
label depth
code-field
  t1 to data_stack_top la,
  t1 t1 psp sub,
  t1 t1 2 srai,             \ each item takes 4 bytes
  psp psp -4 addi,
  tos 0 psp sw,
  tos t1 mv,
  to next j,

\ STATE ( -- address ) the cell that says whether Forth is compiling. It is true
\ (-1) inside a definition, and false (0) at other times.
header STATE
address-of variable_code
label state_contents
  0 ,

\ NOT-FOUND ( -- address ) the cell that holds the word to run for a name that is not in
\ the dictionary, and is not a number. The word is given the name: ( address length -- ).
\ A program can put its own word here, to understand other kinds of number.
header NOT-FOUND
address-of variable_code
word-cell unknown-name

\ INTERPRET ( -- ) deal with each word in the rest of the line. Run it, or add it
\ to the definition if Forth is compiling. Immediate words are always run, but some
\ words only work inside a definition. If a name is not in the dictionary, it should be
\ a number.
: INTERPRET
  begin parse-name dup while
    over over find-in-order dup if
      state @ 0= found-compile-only and if drop drop only-inside then
      >r >r drop drop r> r>             ( word 1|-1 )
      \ The number is -1, which has every bit set, unless the word is immediate. So
      \ this is true only for a word that must be compiled.
      0< state @ and if
        ,
      else
        execute
        depth 0< if s" stack underflow" type cr abort then
      then
    else                                ( address length 0 )
      drop number? if
        state @ if ['] lit , , then     \ compile LIT, then the number
      else
        not-found @ execute
      then
    then
  repeat
  drop drop ;

\ unknown-name ( address length -- ) report a name that Forth does not know, and
\ return to the prompt.
:internal unknown-name type s"  ?" type cr abort ;

\ found-compile-only ( -- flag ) does the word that was just found only work inside a
\ definition? 2 is its flag for that: see image.fs.
:internal found-compile-only address-of found_header @ c@ 2 and ;

\ only-inside ( address length -- ) report a word that was used at the prompt, but only
\ works inside a definition, and return to the prompt.
:internal only-inside type s"  only works inside a definition" type cr abort ;

\ EVALUATE ( address length -- ) interpret some text as if it were a line, then
\ carry on with the line that was being interpreted before.
: EVALUATE 0 evaluate-block ;

\ EVALUATE-BLOCK ( address length block -- ) the same, for text from a block.
: EVALUATE-BLOCK
  blk @ >r source >r >r >in @ >r
  blk ! set-source interpret
  r> r> r> set-source                   \ this sets >IN to 0
  >in ! r> blk ! ;

\ set-source ( address length -- ) start to interpret this text.
:internal set-source
  address-of source_length ! address-of source_address ! 0 >in ! ;

\ REFILL ( -- flag ) read another line, to be interpreted instead of what is left of
\ this one. There is no next line for EVALUATE, so then do nothing and give false.
: REFILL
  source drop address-of line_buffer =
  dup if read-line then ;

\ read-line ( -- ) read a line that is typed, and start to interpret it. There is space
\ for 256 characters. First send XON, character 17. Terminals do not show it, but it
\ tells a program on the PC that Forth is ready for a line.
:internal read-line
  17 emit 0 blk !
  address-of line_buffer dup 256 accept set-source ;

\ QUIT ( -- ) forget what was running, and interpret lines for ever. If a
\ definition was not finished, it is abandoned. Interrupts may have been off, if there
\ was a mistake in a critical word, so turn them on.
header QUIT
label quit
code-field
label quit_code
  rsp to return_stack_top la,
  t0 to state_contents la,
  zero 0 t0 sw,
  t0 interrupts-on li,
  zero t0 mstatus csrrs,
  ip to quit_thread la,
  to next j,

\ The thread that QUIT starts.
label quit_thread
word-cell read-lines

\ read-lines ( -- ) interpret lines for ever.
:internal read-lines
  begin
    read-line space interpret
    state @ 0= if s" ok" type then
    cr
  again ;

\ ABORT ( -- ) empty the data stack as well, then act as QUIT.
header ABORT
label abort
code-field
  psp to data_stack_top la,
  to quit_code j,

\ The text that is being interpreted, and the space for a line that is typed.
label source_address
  address-of line_buffer
label source_length
  0 ,
label line_buffer
  256 zeros
