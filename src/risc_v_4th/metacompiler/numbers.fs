\ Converting numbers to text, and text to numbers.

\ BASE ( -- address ) the cell that holds the number base.
header BASE
address-of variable_code
label base_contents
  10 ,

\ >NUMBER ( low high address length -- low high address length )
\ Convert digits, adding them to the end of an unsigned 64-bit number. Stop at
\ the first character that is not a digit, and leave the text from there on.
header >NUMBER
label to_number
code-field
  a1 0 psp lw,              \ a1 = the next character
  a2 to base_contents load,
  a3 8 psp lw,              \ a3 = the low half of the number
  a5 4 psp lw,              \ a5 = the high half
label convert_next_digit
  tos to number_is_converted beqz,
  a4 0 a1 lbu,
  t0 to to_upper_case jal,
  t0 char 0 li,
  a4 t0 to number_is_converted bltu,
  t0 char 9 li,
  a4 t0 to add_digit bleu,
  t0 char A li,
  a4 t0 to number_is_converted bltu,
  a4 a4 char 9 1+ char A - addi,    \ so that A follows 9
label add_digit
  a4 a4 char 0 negate addi,
  a4 a2 to number_is_converted bgeu,
  a5 a5 a2 mul,             \ multiply both halves by the base
  t0 a3 a2 mulhu,
  a5 a5 t0 add,
  a3 a3 a2 mul,
  a3 a3 a4 add,             \ add the digit
  t0 a3 a4 sltu,            \ and carry 1 if that overflowed
  a5 a5 t0 add,
  a1 a1 1 addi,
  tos tos -1 addi,
  to convert_next_digit j,
label number_is_converted
  a1 0 psp sw,
  a3 8 psp sw,
  a5 4 psp sw,
  to next j,

\ NUMBER? ( address length -- n -1 | address length 0 ) convert text to a number.
\ If it is not a number, leave the text and a false flag.
: NUMBER?
  over c@ [char] - = >r     \ is there a minus sign?
  over over                 \ keep the text, in case it is not a number
  \ A true flag is -1, so this moves past a minus sign if there is one.
  r@ + swap r@ - swap
  dup if
    >r >r 0 0 r> r> >number
    0= if                   ( address length low high end )
      drop drop
      \ Negate the number if the flag is -1: change every bit and add 1.
      r@ xor r> -
      >r drop drop r> -1 exit
    then
    drop drop drop
  else
    drop drop
  then                      ( address length )
  r> drop 0 ;

\ Print the digits of an unsigned number. All but the last digit are printed first, by
\ running this word again.
:internal print-digits
  0 base @ um/mod           ( digit rest )
  dup if print-digits else drop then
  \ Skip the 7 characters between 9 and A if the digit is more than 9.
  9 over < 7 and +
  [char] 0 + emit ;

\ U. ( u -- ) print an unsigned number and a space.
: U. print-digits space ;

\ . ( n -- ) print a signed number and a space.
: .
  dup 0< if [char] - emit 0 swap - then
  u. ;
