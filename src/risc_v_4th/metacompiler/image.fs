\ Building a new kernel. This Forth puts the new kernel, or a part of it, in its own
\ dictionary. That part is called the image. It is only data here, so it does not
\ change the words that are running.
\
\ The new kernel will run at another address. Branches and jumps do not mind, because
\ they hold distances. But an address in a cell must be the one that will be right when
\ the new kernel runs, which is called its target address.

also assembler definitions

\ How far it is from an address here to its target address.
variable image-offset
: >target ( address -- target ) image-offset @ + ;
: address, ( address -- ) >target , ;

\ Start an image that will run at this target address.
: image ( target -- ) here - image-offset ! new-labels ;

\ Give a label to something that is outside the image.
: known-label ( target "name" -- ) image-offset @ - find-label ! ;

\ Make the header of a word. Its layout is in headers.s: a link to the header before
\ it, flags, the length of the name, the name, and zeros up to a multiple of 4. The
\ first header of a vocabulary has a link of 0.
variable last-header 0 last-header !
: zeros-to-align ( -- ) begin here 3 and while 0 c, repeat ;
: header ( "name" -- )
  last-header @ ,
  here >target last-header !
  0 c,
  parse-name dup c, text,
  zeros-to-align ;

\ The code field of a primitive, which points to the machine code just after it.
: code-field ( -- ) here cell+ address, ;

\ Numbers that the parts of the kernel use. They must be defined before the image is
\ started, because CONSTANT adds a word to the dictionary.

\ Where a DO loop keeps its index and limit on the return stack.
0 constant loop-index
4 constant loop-limit

previous definitions
