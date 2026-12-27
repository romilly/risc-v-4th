\ Arithmetic. These primitives are kept together because a 64-bit processor
\ needs other instructions to do arithmetic on 32-bit cells.

\ + ( x y -- sum )
header +
label plus
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos add,
  to next j,

\ - ( x y -- difference )
header -
label minus
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos sub,
  to next j,

\ * ( x y -- product )
header *
label times
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos mul,
  to next j,

\ LSHIFT ( x count -- y ) shift left, filling with zeros.
header LSHIFT
label left_shift
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos sll,
  to next j,

\ RSHIFT ( x count -- y ) shift right, filling with zeros.
header RSHIFT
label right_shift
code-field
  x 0 psp lw,
  psp psp 4 addi,
  tos x tos srl,
  to next j,

\ 2/ ( n1 -- n2 ) shift right by one bit, but keep the sign.
header 2/
label two_slash
code-field
  tos tos 1 srai,
  to next j,

\ UM* ( u1 u2 -- low high ) multiply unsigned numbers, keeping all 64 bits.
header UM*
label um_times
code-field
  x 0 psp lw,
  t0 x tos mul,
  t0 0 psp sw,
  tos x tos mulhu,
  to next j,

\ UM/MOD ( low high divisor -- remainder quotient ) divide an unsigned 64-bit
\ number. The quotient must fit in one cell.
\
\ This is long division in binary, because RV32 cannot divide 64-bit numbers.
\ Each step moves the number one bit left, from t0 into a1. Whenever the divisor
\ can be taken away from a1, the quotient has a 1 in that place. The bits of the
\ quotient fill the space that opens up at the right of t0.
header UM/MOD
label um_divide
code-field
  a1 0 psp lw,              \ the high half, and then the remainder
  t0 4 psp lw,              \ the low half, and then the quotient
  psp psp 4 addi,
  t2 32 li,                 \ how many bits are left to do
label divide_next_bit
  t1 a1 31 srli,            \ the bit that is about to be lost
  a1 a1 1 slli,
  a2 t0 31 srli,
  a1 a1 a2 or,
  t0 t0 1 slli,
  t1 to take_divisor_away bnez,     \ with that bit, a1 must be big enough
  a1 tos to divide_step_done bltu,
label take_divisor_away
  a1 a1 tos sub,
  t0 t0 1 ori,
label divide_step_done
  t2 t2 -1 addi,
  t2 to divide_next_bit bnez,
  a1 0 psp sw,
  tos t0 mv,
  to next j,

\ (+LOOP) ( step -- ) add to the index of a loop. Go back to the address that comes
\ next in the thread, unless the loop has ended. LOOP and +LOOP compile this.
\
\ The loop ends when the index crosses between limit - 1 and limit, in either
\ direction. The distance from the limit to the index then changes sign: it is
\ negative below the limit, and 0 or more above. But a very large distance can also
\ change sign, by overflowing. In that case the old distance and the step have the
\ same sign, and in a real crossing they have different signs.
header (+LOOP)
label add_to_loop
code-field
  t0 loop-index rsp lw,
  t1 loop-limit rsp lw,
  a1 t0 t1 sub,             \ a1 = the old distance
  a2 a1 tos add,            \ a2 = the new distance
  t0 t0 tos add,
  t0 loop-index rsp sw,
  a2 a1 a2 xor,             \ negative if the distance changed sign
  a3 a1 tos xor,            \ negative if the step's sign differs
  a2 a2 a3 and,             \ negative if both are true
  tos 0 psp lw,
  psp psp 4 addi,
  a2 to branch_code bgez,   \ go round again
  ip ip 4 addi,             \ skip the address
  to unloop_code j,
