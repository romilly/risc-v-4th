\ Adding to the dictionary. New words and data go in the memory above the
\ stacks. Nothing checks that there is room for them.

\ HERE ( -- address ) the next free address in the dictionary.
: HERE address-of here_contents @ ;

\ , ( x -- ) add a cell to the dictionary.
: , here ! 4 allot ;

\ ALLOT ( n -- ) make n bytes of space in the dictionary, or give them back if n is
\ negative.
: ALLOT here + address-of here_contents ! ;

\ The next free address. New words go in the space after the stacks at first.
label here_contents
  address-of dictionary_space

\ CREATE ( -- ) take a name from the line, and make a word that gives the
\ address of whatever is added to the dictionary next. A spare cell comes
\ between the code field and the data, for DOES> to use.
: CREATE parse-name make-header address-of created_code , 0 , reveal ;

\ created_code: what a word made by CREATE does.
label created_code
  psp psp -4 addi,
  tos 0 psp sw,
  tos w 8 addi,             \ skip the code field and the spare cell
  to next j,

\ DOES> ( -- ) give the newest word, which CREATE has just made, an action. The
\ action is the rest of the definition that DOES> is in. So this puts the address
\ of the rest in the new word's spare cell, and then returns, as EXIT does.
header DOES> compile-only
label does
code-field
  a0 to newest_header load,
  to find_code_field call,
  t1 to run_action la,
  t1 0 t0 sw,
  ip 4 t0 sw,               \ IP is the address of the rest
  to exit_code j,

\ run_action: what a word does after DOES> has changed it. Push the address of its
\ data, as created_code does, and then run its action as enter runs a thread.
label run_action
  psp psp -4 addi,
  tos 0 psp sw,
  tos w 8 addi,
  rsp rsp -4 addi,          \ remember where to carry on afterwards
  ip 0 rsp sw,
  ip 4 w lw,                \ the spare cell
  to next j,

\ [ ( -- ) stop compiling, and run the words that follow. This is immediate, so
\ it works inside a definition.
: [ 0 state ! ; immediate

\ ] ( -- ) start compiling, or carry on after [.
: ] -1 state ! ;

\ : ( -- ) take a name from the line, and start to define it. The words that
\ follow are added to its thread, instead of being run. It cannot be found until
\ the definition is complete, so it can use an older word with the same name.
: : parse-name make-header address-of enter , ] ;

\ ; ( -- ) finish a definition. This is immediate, so it runs while the rest of
\ the definition is being compiled.
: ; ['] exit , reveal [ ; immediate compile-only

\ RECURSE ( -- ) compile the word that is being defined into its own definition.
\ Its name cannot be used for this, because it cannot be found until the end.
: RECURSE newest-word , ; immediate compile-only

\ newest-word ( -- word ) the address of the code field of the newest word.
internal newest-word
label newest_word
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  a0 to newest_header load,
  to find_code_field call,
  tos t0 mv,
  to next j,

\ IMMEDIATE ( -- ) make the newest word immediate, so that it is run even when
\ Forth is compiling.
header IMMEDIATE
label immediate
code-field
  t2 immediate-flag li,
label set_flag              \ set the bit in t2
  t0 to newest_header load,
  t1 header-flags t0 lbu,
  t1 t1 t2 or,
  t1 header-flags t0 sb,
  to next j,

\ COMPILE-ONLY ( -- ) say that the newest word only works inside a definition. If it is
\ used at the prompt, Forth reports a mistake.
header COMPILE-ONLY
label compile_only
code-field
  t2 compile-only-flag li,
  to set_flag j,

\ ' ( -- word ) take a name from the line, and find the word that it belongs to.
: ' find-name drop ;

\ POSTPONE ( -- ) take a name from the line, and delay what the compiler would do
\ with it until the word being defined is run. An immediate word would be run, so
\ just compile it. Any other word would be compiled, so compile a number, which is
\ the word's address, and then the word that compiles it.
: POSTPONE
  find-name 0< if ['] lit , , ['] , then
  , ; immediate compile-only

\ find-name ( -- word 1|-1 ) take a name from the line, and look for it. The
\ number is 1 for an immediate word, and -1 for any other. If there is no such
\ word, say so and return to the prompt.
:internal find-name
  parse-name over over find-in-order
  dup 0= if drop unknown-name then      ( address length word 1|-1 )
  >r >r drop drop r> r> ;

\ MAKE-HEADER ( address length -- ) add a header with this name to the
\ dictionary. See image.fs for its layout. The word cannot be found until
\ REVEAL has run.
header MAKE-HEADER
label make_header
code-field
  a1 0 psp lw,              \ a1 = the next character of the name
  a2 to here_contents load, \ a2 = the next free address, at a
  a2 a2 3 addi,             \ multiple of 4
  a2 a2 -4 andi,
  t0 to current_vocabulary load,    \ link to the newest word that is
  t0 0 t0 lw,                       \ already in the vocabulary
  t0 0 a2 sw,
  a2 a2 4 addi,             \ the header's address comes after it
  t0 to newest_header la,
  a2 0 t0 sw,
  zero header-flags a2 sb,
  tos header-length a2 sb,
  a2 a2 header-name addi,
  a3 a2 tos add,            \ a3 = where the name will end
label copy_next_character
  a2 a3 to fill_with_zeros beq,
  t0 0 a1 lbu,
  t0 0 a2 sb,
  a1 a1 1 addi,
  a2 a2 1 addi,
  to copy_next_character j,
label fill_with_zeros
  t0 a2 3 andi,             \ stop at a multiple of 4
  t0 to header_is_complete beqz,
  zero 0 a2 sb,
  a2 a2 1 addi,
  to fill_with_zeros j,
label header_is_complete
  t0 to here_contents la,
  a2 0 t0 sw,
  tos 4 psp lw,
  psp psp 8 addi,
  to next j,

\ REVEAL ( -- ) put the newest header in its vocabulary, so that it is found.
: REVEAL address-of newest_header @ address-of current_vocabulary @ ! ;

\ GET-CURRENT ( -- vocabulary ) where new words go.
: GET-CURRENT address-of current_vocabulary @ ;

\ SET-CURRENT ( vocabulary -- ) change where new words go.
: SET-CURRENT address-of current_vocabulary ! ;

\ NEWEST ( -- address ) the cell that holds the address of the newest header.
header NEWEST
address-of variable_code
label newest_header
  0 ,

\ The vocabulary where new words go.
label current_vocabulary
  address-of forth_words
