# Converting numbers to text, and text to numbers.

# BASE ( -- address ) the cell that holds the number base.
        header  "BASE"
base:
        .word   variable_code
base_contents:
        .word   10

# >NUMBER ( low high address length -- low high address length )
# Convert digits, adding them to the end of an unsigned 64-bit number. Stop at
# the first character that is not a digit, and leave the text from there on.
        header  ">NUMBER"
to_number:
        .word   to_number_code
to_number_code:
        lw      a1, 0(sp)               # a1 = the next character
        lw      a2, base_contents
        lw      a3, 8(sp)               # a3 = the low half of the number
        lw      a5, 4(sp)               # a5 = the high half
convert_next_digit:
        beqz    s3, number_is_converted
        lbu     a4, 0(a1)
        jal     t0, to_upper_case
        li      t0, '0'
        bltu    a4, t0, number_is_converted
        li      t0, '9'
        bleu    a4, t0, add_digit
        li      t0, 'A'
        bltu    a4, t0, number_is_converted
        addi    a4, a4, '9' + 1 - 'A'   # so that A follows 9
add_digit:
        addi    a4, a4, -'0'
        bgeu    a4, a2, number_is_converted
        mul     a5, a5, a2              # multiply both halves by the base
        mulhu   t0, a3, a2
        add     a5, a5, t0
        mul     a3, a3, a2
        add     a3, a3, a4              # add the digit
        sltu    t0, a3, a4              # and carry 1 if that overflowed
        add     a5, a5, t0
        addi    a1, a1, 1
        addi    s3, s3, -1
        j       convert_next_digit
number_is_converted:
        sw      a1, 0(sp)
        sw      a3, 8(sp)
        sw      a5, 4(sp)
        j       next

# NUMBER? ( address length -- n -1 | address length 0 ) convert text to a number.
# If it is not a number, leave the text and a false flag.
        header  "NUMBER?"
number:
        .word   enter
        .word   over, c_fetch, literal, '-', equals, to_r
        .word   over, over                      # keep the text, in case
        # A true flag is -1, so this moves past a minus sign if there is one.
        .word   r_fetch, plus, swap, r_fetch, minus, swap
        .word   dup, zero_branch, no_digits
        .word   to_r, to_r, literal, 0, literal, 0, r_from, r_from
        .word   to_number                       # ( address length low high end left )
        .word   zero_equals, zero_branch, characters_are_left
        .word   drop, drop
        # Negate the number if the flag is -1: change every bit and add 1.
        .word   r_fetch, bit_xor, r_from, minus
        .word   to_r, drop, drop, r_from
        .word   literal, -1, exit
characters_are_left:                            # ( address length low high end )
        .word   drop, drop, drop
        .word   branch, not_a_number
no_digits:
        .word   drop, drop
not_a_number:                                   # ( address length )
        .word   r_from, drop, literal, 0, exit

# Print the digits of an unsigned number. All but the last digit are printed
# first, by running this word again.
        .balign 4
print_digits:
        .word   enter
        .word   literal, 0, base, fetch, um_divide      # ( digit rest )
        .word   dup, zero_branch, no_more_digits
        .word   print_digits, branch, print_last_digit
no_more_digits:
        .word   drop
print_last_digit:
        # Skip the characters between 9 and A if the digit is more than 9.
        .word   literal, 9, over, less_than, literal, 'A' - '9' - 1, bit_and
        .word   plus, literal, '0', plus, emit
        .word   exit

# U. ( u -- ) print an unsigned number and a space.
        header  "U."
u_dot:
        .word   enter, print_digits, space, exit

# . ( n -- ) print a signed number and a space.
        header  "."
dot:
        .word   enter
        .word   dup, zero_less_than, zero_branch, print_magnitude
        .word   literal, '-', emit
        .word   literal, 0, swap, minus
print_magnitude:
        .word   u_dot, exit
