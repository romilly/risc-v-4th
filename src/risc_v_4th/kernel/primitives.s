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
        header  "EXIT", link=0
exit:
        .word   exit_code
exit_code:
        lw      s2, 0(s1)
        addi    s1, s1, 4
        j       next

# EXECUTE ( word -- ) run a word, given the address of its code field.
        header  "EXECUTE"
execute:
        .word   execute_code
execute_code:
        mv      t0, s3                  # W must point to the word, as in next
        lw      s3, 0(sp)
        addi    sp, sp, 4
        lw      t1, 0(t0)
        jr      t1

# BRANCH ( -- ) carry on from the address that comes next in the thread.
        header  "BRANCH"
branch:
        .word   branch_code
branch_code:
        lw      s2, 0(s2)
        j       next

# 0BRANCH ( flag -- ) branch if the flag is false. Otherwise, skip the
# address and carry on.
        header  "0BRANCH"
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
        header  "LIT"
literal:
        .word   literal_code
literal_code:
        addi    sp, sp, -4              # make room for the old top item
        sw      s3, 0(sp)
        lw      s3, 0(s2)
        addi    s2, s2, 4               # do not run the number as a word
        j       next

# EMIT ( character -- ) write a character to the console.
        header  "EMIT"
emit:
        .word   emit_code
emit_code:
        mv      a0, s3
        lw      s3, 0(sp)               # the item below is now on top
        addi    sp, sp, 4
        call    send_character
        j       next

# KEY ( -- character ) wait for a character from the console.
        header  "KEY"
key:
        .word   key_code
key_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        call    receive_character
        mv      s3, a0
        j       next

# BYE ( -- ) leave Forth.
        header  "BYE"
bye:
        .word   stop

# DUP ( x -- x x )
        header  "DUP"
dup:
        .word   dup_code
dup_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        j       next

# DROP ( x -- )
        header  "DROP"
drop:
        .word   drop_code
drop_code:
        lw      s3, 0(sp)
        addi    sp, sp, 4
        j       next

# SWAP ( x y -- y x )
        header  "SWAP"
swap:
        .word   swap_code
swap_code:
        mv      t1, s3
        lw      s3, 0(sp)
        sw      t1, 0(sp)
        j       next

# OVER ( x y -- x y x )
        header  "OVER"
over:
        .word   over_code
over_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        lw      s3, 4(sp)
        j       next

# ROT ( x y z -- y z x )
        header  "ROT"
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
        header  ">R"
to_r:
        .word   to_r_code
to_r_code:
        addi    s1, s1, -4
        sw      s3, 0(s1)
        lw      s3, 0(sp)
        addi    sp, sp, 4
        j       next

# R> ( -- x ) move the top item back from the return stack.
        header  "R>"
r_from:
        .word   r_from_code
r_from_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        lw      s3, 0(s1)
        addi    s1, s1, 4
        j       next

# R@ ( -- x ) copy the top item of the return stack.
        header  "R@"
r_fetch:
        .word   r_fetch_code
r_fetch_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        lw      s3, 0(s1)
        j       next

# DO loops keep three cells on the return stack while they run. The top one is the
# index, then the limit, and then the address to go to when the loop ends.
        .equ    LOOP_INDEX, 0
        .equ    LOOP_LIMIT, 4
        .equ    LOOP_END, 8
        .equ    LOOP_SIZE, 12

# (DO) ( limit index -- ) start a loop. The address of its end comes next in the
# thread. DO compiles this.
        header  "(DO)"
start_loop:
        .word   start_loop_code
start_loop_code:
        lw      t0, 0(s2)               # the address of the end
        addi    s2, s2, 4
        lw      t1, 0(sp)               # the limit
        addi    s1, s1, -LOOP_SIZE
        sw      t0, LOOP_END(s1)
        sw      t1, LOOP_LIMIT(s1)
        sw      s3, LOOP_INDEX(s1)
        lw      s3, 4(sp)
        addi    sp, sp, 8
        j       next

# LEAVE ( -- ) end the loop now.
        header  "LEAVE"
leave:
        .word   leave_code
leave_code:
        lw      s2, LOOP_END(s1)
        # Carry on into unloop_code, which forgets the loop.

# UNLOOP ( -- ) forget the loop, but do not jump to its end. Use this before EXIT.
unloop_code:
        addi    s1, s1, LOOP_SIZE
        j       next

        header  "UNLOOP"
unloop:
        .word   unloop_code

# I ( -- index )
        header  "I"
loop_index:
        .word   r_fetch_code            # the index is on top of the return stack

# J ( -- index ) the index of the loop that this loop is inside.
        header  "J"
outer_loop_index:
        .word   outer_loop_index_code
outer_loop_index_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        lw      s3, LOOP_SIZE + LOOP_INDEX(s1)
        j       next

# NEXT ( -- address ) where next is, at the start of this file. A word in machine
# code must end by jumping there.
        header  "NEXT"
next_address:
        .word   enter, literal, next, exit

# FENCE.I ( -- ) make sure that the processor sees instructions that have just been
# written to memory. Without this, it might run what was there before.
        header  "FENCE.I"
synchronise:
        .word   synchronise_code
synchronise_code:
        fence.i
        j       next
