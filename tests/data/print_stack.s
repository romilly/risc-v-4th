# Words that only the tests use.

# print_stack: write every item on the data stack as 8 hexadecimal digits,
# starting with the lowest item, and stop. Nothing runs after this, so it may
# change any register.
        .balign 4
print_stack:
        .word   print_stack_code
print_stack_code:
        li      a0, 10                  # start a new line
        call    send_character
        addi    sp, sp, -4              # put the top item with the others
        sw      s3, 0(sp)
        la      s4, data_stack_top      # s4 = the item to print
        addi    s4, s4, -4              # the first word is never a real item
print_next_item:
        bleu    s4, sp, stop
        addi    s4, s4, -4
        lw      s5, 0(s4)
        li      s6, 28                  # how far to shift for the next digit
print_next_digit:
        srl     a0, s5, s6
        andi    a0, a0, 15
        addi    a0, a0, '0'
        li      t0, '9'
        bleu    a0, t0, print_digit
        addi    a0, a0, 'A' - '9' - 1
print_digit:
        call    send_character
        addi    s6, s6, -4
        bgez    s6, print_next_digit
        li      a0, ' '
        call    send_character
        j       print_next_item

# test_cell ( -- address ) somewhere to store a number.
        .balign 4
test_cell:
        .word   enter, literal, test_cell_contents, exit
test_cell_contents:
        .word   0
