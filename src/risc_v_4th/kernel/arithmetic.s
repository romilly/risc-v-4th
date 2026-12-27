# Arithmetic. These primitives are kept together because a 64-bit processor
# needs other instructions to do arithmetic on 32-bit cells.

# + ( x y -- sum )
        header  "+"
plus:
        .word   plus_code
plus_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        add     s3, t1, s3
        j       next

# - ( x y -- difference )
        header  "-"
minus:
        .word   minus_code
minus_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        sub     s3, t1, s3
        j       next

# * ( x y -- product )
        header  "*"
times:
        .word   times_code
times_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        mul     s3, t1, s3
        j       next

# LSHIFT ( x count -- y ) shift left, filling with zeros.
        header  "LSHIFT"
left_shift:
        .word   left_shift_code
left_shift_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        sll     s3, t1, s3
        j       next

# RSHIFT ( x count -- y ) shift right, filling with zeros.
        header  "RSHIFT"
right_shift:
        .word   right_shift_code
right_shift_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        srl     s3, t1, s3
        j       next

# UM* ( u1 u2 -- low high ) multiply unsigned numbers, keeping all 64 bits.
        header  "UM*"
um_times:
        .word   um_times_code
um_times_code:
        lw      t1, 0(sp)
        mul     t0, t1, s3
        sw      t0, 0(sp)
        mulhu   s3, t1, s3
        j       next

# UM/MOD ( low high divisor -- remainder quotient ) divide an unsigned 64-bit
# number. The quotient must fit in one cell.
#
# This is long division in binary, because RV32 cannot divide 64-bit numbers.
# Each step moves the number one bit left, from t0 into a1. Whenever the divisor
# can be taken away from a1, the quotient has a 1 in that place. The bits of the
# quotient fill the space that opens up at the right of t0.
        header  "UM/MOD"
um_divide:
        .word   um_divide_code
um_divide_code:
        lw      a1, 0(sp)               # the high half, and then the remainder
        lw      t0, 4(sp)               # the low half, and then the quotient
        addi    sp, sp, 4
        li      t2, 32                  # how many bits are left to do
divide_next_bit:
        srli    t1, a1, 31              # the bit that is about to be lost
        slli    a1, a1, 1
        srli    a2, t0, 31
        or      a1, a1, a2
        slli    t0, t0, 1
        bnez    t1, take_divisor_away   # with that bit, a1 must be big enough
        bltu    a1, s3, divide_step_done
take_divisor_away:
        sub     a1, a1, s3
        ori     t0, t0, 1
divide_step_done:
        addi    t2, t2, -1
        bnez    t2, divide_next_bit
        sw      a1, 0(sp)
        mv      s3, t0
        j       next
