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

# BYE ( -- ) leave Forth.
        .balign 4
bye:
        .word   stop
