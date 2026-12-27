# Reading and writing text.

        .equ    END_OF_INPUT, 4         # tests send this when there is no more
        .equ    BACKSPACE, 8
        .equ    NEW_LINE, 10
        .equ    RETURN, 13
        .equ    DELETE, 127

# TYPE ( address length -- ) write some characters.
        header  "TYPE"
type:
        .word   type_code
type_code:
        lw      a1, 0(sp)
        add     a2, a1, s3              # where the text ends
        lw      s3, 4(sp)
        addi    sp, sp, 8
type_next_character:
        beq     a1, a2, next
        lbu     a0, 0(a1)
        call    send_character
        addi    a1, a1, 1
        j       type_next_character

# CR ( -- ) start a new line. A terminal needs both characters.
        header  "CR"
carriage_return:
        .word   enter
        .word   literal, RETURN, emit
        .word   literal, NEW_LINE, emit
        .word   exit

# SPACE ( -- )
        header  "SPACE"
space:
        .word   enter, literal, ' ', emit, exit

# ACCEPT ( address size -- length ) read a line, and show it as it is typed.
# Backspace rubs out the last character. If the line is too long for the space,
# the rest is ignored.
        header  "ACCEPT"
accept:
        .word   accept_code
accept_code:
        lw      a1, 0(sp)               # a1 = where the line starts
        addi    sp, sp, 4
        add     a2, a1, s3              # a2 = the end of the space for it
        mv      a3, a1                  # a3 = where to put the next character
accept_next_character:
        call    receive_character
        li      t0, END_OF_INPUT
        beq     a0, t0, stop
        li      t0, NEW_LINE
        beq     a0, t0, line_is_complete
        li      t0, RETURN
        beq     a0, t0, line_is_complete
        li      t0, BACKSPACE
        beq     a0, t0, rub_out
        li      t0, DELETE
        beq     a0, t0, rub_out
        beq     a3, a2, accept_next_character
        sb      a0, 0(a3)
        addi    a3, a3, 1
        call    send_character
        j       accept_next_character
rub_out:
        beq     a3, a1, accept_next_character
        addi    a3, a3, -1
        li      a0, BACKSPACE           # go back, write a space over the
        call    send_character          # character, and go back again
        li      a0, ' '
        call    send_character
        li      a0, BACKSPACE
        call    send_character
        j       accept_next_character
line_is_complete:
        sub     s3, a3, a1
        j       next
