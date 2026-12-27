# Logic and comparisons. A comparison leaves a flag: true is -1, which has every
# bit set, and false is 0. So the words for bits also work on flags.

# AND ( x y -- z )
        header  "AND"
bit_and:
        .word   bit_and_code
bit_and_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        and     s3, t1, s3
        j       next

# OR ( x y -- z )
        header  "OR"
bit_or:
        .word   bit_or_code
bit_or_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        or      s3, t1, s3
        j       next

# XOR ( x y -- z )
        header  "XOR"
bit_xor:
        .word   bit_xor_code
bit_xor_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        xor     s3, t1, s3
        j       next

# = ( x y -- flag )
        header  "="
equals:
        .word   equals_code
equals_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        xor     s3, t1, s3              # zero if they are the same
        seqz    s3, s3
        neg     s3, s3                  # turn 1 into -1
        j       next

# < ( n1 n2 -- flag ) is n1 less than n2, as signed numbers?
        header  "<"
less_than:
        .word   less_than_code
less_than_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        slt     s3, t1, s3
        neg     s3, s3                  # turn 1 into -1
        j       next

# U< ( u1 u2 -- flag ) is u1 less than u2, as unsigned numbers?
        header  "U<"
u_less_than:
        .word   u_less_than_code
u_less_than_code:
        lw      t1, 0(sp)
        addi    sp, sp, 4
        sltu    s3, t1, s3
        neg     s3, s3                  # turn 1 into -1
        j       next

# 0= ( x -- flag )
        header  "0="
zero_equals:
        .word   zero_equals_code
zero_equals_code:
        seqz    s3, s3
        neg     s3, s3                  # turn 1 into -1
        j       next

# 0< ( n -- flag )
        header  "0<"
zero_less_than:
        .word   zero_less_than_code
zero_less_than_code:
        sltz    s3, s3
        neg     s3, s3                  # turn 1 into -1
        j       next
