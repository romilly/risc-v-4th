# The text interpreter: read a line, and run each word in it. EVALUATE does the
# same with text that is already in memory.

        .equ    LINE_SIZE, 256

# SOURCE ( -- address length ) the line that is being interpreted.
        header  "SOURCE"
source:
        .word   enter
        .word   literal, source_address, fetch, literal, source_length, fetch
        .word   exit

# >IN ( -- address ) the cell that says how much of the line has been used.
        header  ">IN"
to_in:
        .word   variable_code
to_in_contents:
        .word   0

# PARSE-NAME ( -- address length ) take the next name from the line. Names are
# separated by spaces, or by control characters such as tabs. At the end of the
# line, the length is 0.
        header  "PARSE-NAME"
parse_name:
        .word   parse_name_code
parse_name_code:
        lw      a1, source_address
        lw      a2, source_length
        add     a2, a2, a1              # a2 = the end of the line
        lw      a3, to_in_contents
        add     a3, a3, a1              # a3 = the next character
        li      t1, ' '
skip_next_space:
        bgeu    a3, a2, name_starts
        lbu     a0, 0(a3)
        bgtu    a0, t1, name_starts
        addi    a3, a3, 1
        j       skip_next_space
name_starts:
        mv      a4, a3                  # a4 = the start of the name
find_end_of_name:
        bgeu    a3, a2, name_ends
        lbu     a0, 0(a3)
        bleu    a0, t1, name_ends
        addi    a3, a3, 1
        j       find_end_of_name
name_ends:
        addi    sp, sp, -8
        sw      s3, 4(sp)
        sw      a4, 0(sp)
        sub     s3, a3, a4
        bgeu    a3, a2, save_position
        addi    a3, a3, 1               # the space after the name is used too
save_position:
        sub     a3, a3, a1
        la      t0, to_in_contents
        sw      a3, 0(t0)
        j       next

# DEPTH ( -- n ) how many items were on the data stack. After an underflow, this
# is negative.
        header  "DEPTH"
depth:
        .word   depth_code
depth_code:
        la      t1, data_stack_top
        sub     t1, t1, sp
        srai    t1, t1, 2               # each item takes 4 bytes
        addi    sp, sp, -4
        sw      s3, 0(sp)
        mv      s3, t1
        j       next

# STATE ( -- address ) the cell that says whether Forth is compiling. It is true
# (-1) inside a definition, and false (0) at other times.
        header  "STATE"
state:
        .word   variable_code
state_contents:
        .word   0

# INTERPRET ( -- ) deal with each word in the rest of the line. Run it, or add it
# to the definition if Forth is compiling. Immediate words are always run. If a
# name is not in the dictionary, it should be a number.
        header  "INTERPRET"
interpret:
        .word   enter
interpret_next_name:
        .word   parse_name
        .word   dup, zero_branch, end_of_line
        .word   over, over, find_in_order
        .word   dup, zero_branch, name_not_found
        .word   to_r, to_r, drop, drop, r_from, r_from  # ( word 1|-1 )
        # The number is -1, which has every bit set, unless the word is
        # immediate. So this is true only for a word that must be compiled.
        .word   zero_less_than, state, fetch, bit_and
        .word   zero_branch, run_word
        .word   comma, branch, interpret_next_name
run_word:
        .word   execute
        .word   depth, zero_less_than, zero_branch, stack_is_right
        .word   branch, say_underflow
underflow_message:
        .ascii  "stack underflow"
        .equ    UNDERFLOW_LENGTH, . - underflow_message
        .balign 4, 0
say_underflow:
        .word   literal, underflow_message, literal, UNDERFLOW_LENGTH, type
        .word   carriage_return, abort
stack_is_right:
        .word   branch, interpret_next_name
name_not_found:                                 # ( address length 0 )
        .word   drop, number
        .word   zero_branch, name_is_unknown
        .word   state, fetch, zero_branch, number_is_done
        .word   literal, literal, comma, comma  # compile LIT, then the number
number_is_done:
        .word   branch, interpret_next_name
name_is_unknown:
        .word   unknown_name
        .word   branch, interpret_next_name
end_of_line:
        .word   drop, drop, exit

# unknown_name ( address length -- ) report a name that Forth does not know, and
# return to the prompt.
        .balign 4
unknown_name:
        .word   enter
        .word   type
        .word   branch, say_unknown
unknown_message:
        .ascii  " ?"
        .equ    UNKNOWN_LENGTH, . - unknown_message
        .balign 4, 0
say_unknown:
        .word   literal, unknown_message, literal, UNKNOWN_LENGTH, type
        .word   carriage_return, abort, exit

# EVALUATE ( address length -- ) interpret some text as if it were a line, then
# carry on with the line that was being interpreted before.
        header  "EVALUATE"
evaluate:
        .word   enter
        .word   source, to_r, to_r, to_in, fetch, to_r
        .word   set_source, interpret
        .word   r_from, r_from, r_from, set_source      # this sets >IN to 0
        .word   to_in, store
        .word   exit

# set_source ( address length -- ) start to interpret this text.
        .balign 4
set_source:
        .word   enter
        .word   literal, source_length, store, literal, source_address, store
        .word   literal, 0, to_in, store
        .word   exit

# REFILL ( -- flag ) read another line, to be interpreted instead of what is left of
# this one. There is no next line for EVALUATE, so then do nothing and give false.
        header  "REFILL"
refill:
        .word   enter
        .word   source, drop, literal, line_buffer, equals
        .word   dup, zero_branch, refill_is_done
        .word   read_line
refill_is_done:
        .word   exit

# read_line ( -- ) read a line that is typed, and start to interpret it.
        .balign 4
read_line:
        .word   enter
        .word   literal, line_buffer, dup, literal, LINE_SIZE, accept
        .word   set_source, exit

# QUIT ( -- ) forget what was running, and interpret lines for ever. If a
# definition was not finished, it is abandoned.
        header  "QUIT"
quit:
        .word   quit_code
quit_code:
        la      s1, return_stack_top
        la      t0, state_contents
        sw      zero, 0(t0)
        la      s2, quit_thread
        j       next

# The thread that QUIT starts.
        .balign 4
quit_thread:
        .word   read_lines

# read_lines ( -- ) interpret lines for ever.
        .balign 4
read_lines:
        .word   enter
interpret_next_line:
        .word   read_line, space, interpret
        .word   state, fetch, zero_equals, zero_branch, line_is_done
        .word   branch, say_ok
ok_message:
        .ascii  "ok"
        .equ    OK_LENGTH, . - ok_message
        .balign 4, 0
say_ok:
        .word   literal, ok_message, literal, OK_LENGTH, type
line_is_done:
        .word   carriage_return, branch, interpret_next_line, exit

# ABORT ( -- ) empty the data stack as well, then act as QUIT.
        header  "ABORT"
abort:
        .word   abort_code
abort_code:
        la      sp, data_stack_top
        j       quit_code

# The text that is being interpreted, and the space for a line that is typed.
        .balign 4, 0
source_address:
        .word   line_buffer
source_length:
        .word   0
line_buffer:
        .space  LINE_SIZE
