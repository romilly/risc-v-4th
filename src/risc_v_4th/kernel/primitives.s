# The primitives: the words that are written in assembly language.
#
# A thread is a list of words, each given as the address of its code field. The
# code field holds the address of the machine code to run. For a primitive,
# that code comes straight after the code field.

# next: run the next word in the thread. Every primitive ends by jumping here.
next:
        lw      t0, 0(s2)               # W = the address of the code field
        addi    s2, s2, 4               # move IP on to the following word
        lw      t1, 0(t0)               # X = the address of the machine code
        jr      t1

# enter: start a word that is itself a thread. Its code field holds the address
# of this code, and its thread comes straight after the code field.
enter:
        addi    s1, s1, -4              # remember where to carry on afterwards
        sw      s2, 0(s1)
        addi    s2, t0, 4               # W is the address of the code field
        j       next

# EXIT ( -- ) go back to the thread that called this one.
        .balign 4
exit:
        .word   exit_code
exit_code:
        lw      s2, 0(s1)
        addi    s1, s1, 4
        j       next

# EXECUTE ( word -- ) run a word, given the address of its code field.
        .balign 4
execute:
        .word   execute_code
execute_code:
        mv      t0, s3                  # W must point to the word, as in next
        lw      s3, 0(sp)
        addi    sp, sp, 4
        lw      t1, 0(t0)
        jr      t1

# branch ( -- ) carry on from the address that comes next in the thread.
        .balign 4
branch:
        .word   branch_code
branch_code:
        lw      s2, 0(s2)
        j       next

# zero_branch ( flag -- ) branch if the flag is false. Otherwise, skip the
# address and carry on.
        .balign 4
zero_branch:
        .word   zero_branch_code
zero_branch_code:
        mv      t1, s3
        lw      s3, 0(sp)
        addi    sp, sp, 4
        beqz    t1, branch_code
        addi    s2, s2, 4
        j       next

# LIT ( -- x ) push the number that comes next in the thread.
        .balign 4
literal:
        .word   literal_code
literal_code:
        addi    sp, sp, -4              # make room for the old top item
        sw      s3, 0(sp)
        lw      s3, 0(s2)
        addi    s2, s2, 4               # do not run the number as a word
        j       next

# EMIT ( character -- ) write a character to the console.
        .balign 4
emit:
        .word   emit_code
emit_code:
        mv      a0, s3
        lw      s3, 0(sp)               # the item below is now on top
        addi    sp, sp, 4
        call    send_character
        j       next

# KEY ( -- character ) wait for a character from the console.
        .balign 4
key:
        .word   key_code
key_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        call    receive_character
        mv      s3, a0
        j       next

# BYE ( -- ) leave Forth.
        .balign 4
bye:
        .word   stop

# DUP ( x -- x x )
        .balign 4
dup:
        .word   dup_code
dup_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        j       next

# DROP ( x -- )
        .balign 4
drop:
        .word   drop_code
drop_code:
        lw      s3, 0(sp)
        addi    sp, sp, 4
        j       next

# SWAP ( x y -- y x )
        .balign 4
swap:
        .word   swap_code
swap_code:
        mv      t1, s3
        lw      s3, 0(sp)
        sw      t1, 0(sp)
        j       next

# OVER ( x y -- x y x )
        .balign 4
over:
        .word   over_code
over_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        lw      s3, 4(sp)
        j       next

# ROT ( x y z -- y z x )
        .balign 4
rot:
        .word   rot_code
rot_code:
        lw      t0, 0(sp)               # y
        lw      t1, 4(sp)               # x
        sw      t0, 4(sp)
        sw      s3, 0(sp)
        mv      s3, t1
        j       next

# >R ( x -- ) move the top item to the return stack.
        .balign 4
to_r:
        .word   to_r_code
to_r_code:
        addi    s1, s1, -4
        sw      s3, 0(s1)
        lw      s3, 0(sp)
        addi    sp, sp, 4
        j       next

# R> ( -- x ) move the top item back from the return stack.
        .balign 4
r_from:
        .word   r_from_code
r_from_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        lw      s3, 0(s1)
        addi    s1, s1, 4
        j       next

# R@ ( -- x ) copy the top item of the return stack.
        .balign 4
r_fetch:
        .word   r_fetch_code
r_fetch_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        lw      s3, 0(s1)
        j       next
