# The part of Forth that is written in Forth. Its text is in the kernel, and is
# compiled each time that Forth starts.

# CORE-SOURCE ( -- address length ) the text. The metacompiler copies it to the kernel
# that it builds.
        header  "CORE-SOURCE"
core_text:
        .word   enter, literal, core_source, literal, core_length, fetch, exit

# load_core ( -- ) interpret the files at the end of this one. This is done a line at a
# time, because that is what a comment ends with. What is left of the text waits on
# the return stack, so that a definition can use the data stack from one line to the
# next.
        .balign 4
load_core:
        .word   enter, core_text
load_next_line:                                 # ( address length )
        .word   dup, zero_branch, core_is_loaded
        .word   split_line, to_r, to_r, evaluate
        .word   r_from, r_from, branch, load_next_line
core_is_loaded:
        .word   drop, drop, exit

# split_line ( address length -- address1 length1 address2 length2 ) divide some
# text into its first line, and the rest. The end of the line is in neither.
        .balign 4
split_line:
        .word   split_line_code
split_line_code:
        lw      a1, 0(sp)               # a1 = where the text starts
        add     a2, a1, s3              # a2 = where it ends
        mv      a3, a1                  # a3 = the next character
        li      t0, NEW_LINE
find_end_of_line:
        beq     a3, a2, text_has_ended  # the last line may have no end
        lbu     t1, 0(a3)
        addi    a3, a3, 1
        bne     t1, t0, find_end_of_line
        addi    t1, a3, -1              # leave out the new line itself
        j       push_both_parts
text_has_ended:
        mv      t1, a3
push_both_parts:
        sub     t1, t1, a1
        addi    sp, sp, -8
        sw      t1, 4(sp)               # the length of the first line
        sw      a3, 0(sp)
        sub     s3, a2, a3
        j       next

# The text, with its length first.
core_length:
        .word   1f - core_source
core_source:
        .incbin "core.fs"
        .incbin "assembler.fs"
        .incbin "greeting.fs"
1:
