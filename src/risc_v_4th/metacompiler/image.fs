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

\ Start an image that will run at this target address. See IMAGE-OFFSET in assembler.fs.
: image ( target -- ) new-labels 0 image-words ! here - image-offset ! ;

\ Give an address to a label or a word that is outside the image.
: known-label ( target "name" -- ) image-offset @ - find-label ! ;
: known-word ( target "name" -- ) image-offset @ - parse-name image-word ! ;

\ Make the header of a word. Its layout is in headers.s: a link to the header before
\ it, flags, the length of the name, the name, and zeros up to a multiple of 4. The
\ first header of a vocabulary has a link of 0. The code field comes next.
variable last-header 0 last-header !
: zeros-to-align ( -- ) begin here 3 and while 0 c, repeat ;
: header ( "name" -- )
  last-header @ ,
  here >target last-header !
  0 c,
  parse-name 2dup dup c, text,
  zeros-to-align
  image-word place ;

\ The code field of a primitive, which points to the machine code just after it.
: code-field ( -- ) here cell+ >target , ;

\ Numbers that the parts of the kernel use. They must be defined before the image is
\ started, because CONSTANT adds a word to the dictionary.

\ DO loops keep three cells on the return stack while they run. The top one is the
\ index, then the limit, and then the address to go to when the loop ends.
0 constant loop-index
4 constant loop-limit
8 constant loop-end
12 constant loop-size

\ Characters that ACCEPT deals with.
4 constant end-of-input             \ tests send this when there is no more
8 constant backspace-key
10 constant new-line
13 constant return-key
127 constant delete-key

\ Where each part is in a header, and the flag for a word that runs even when Forth is
\ compiling. The layout is in headers.s.
-4 constant header-link
0 constant header-flags
1 constant header-length
2 constant header-name
1 constant immediate-flag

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

\ These work like the words with the same names in core.fs, but the addresses that they
\ compile are target addresses. Each word replaces the usual one from there on, so the
\ ones that others need, such as IF and ;, come last.
also image-compiler definitions
: [char] char compile-number ;
: begin here ;
: until s" 0BRANCH" compile-word >target , ;
: repeat
  s" BRANCH" compile-word >target ,         \ go back to BEGIN
  here >target swap ! ;                     \ WHILE comes here at the end
: while s" 0BRANCH" compile-word here 0 , swap ;
: then here >target swap ! ;
: else s" BRANCH" compile-word here 0 , swap here >target swap ! ;
: if s" 0BRANCH" compile-word here 0 , ;
: \ postpone \ ; immediate
: ( postpone ( ; immediate
: ; s" EXIT" compile-word false compiling ! ;
previous definitions

\ Define a word that has no header, because only the kernel uses it.
: :internal ( "name" -- ) parse-name image-word place compile-body ;

\ Define a word in the new kernel. This must come last in this file, because it takes
\ the place of the usual : from here on.
: : ( "name" -- ) header compile-body ;

previous definitions
