# How the dictionary describes a word. A header comes just before the word's
# code field, and holds
#
#   a cell    the link: the address of the previous header in this vocabulary
#   a byte    flags
#   a byte    the length of the name
#   the name  and enough zeros to reach a multiple of 4
#
# The address of a header is that of its flags, so the link is just before it.
# In the oldest word of a vocabulary, the link is 0.

        .equ    HEADER_LINK, -4         # where each part is in a header
        .equ    HEADER_FLAGS, 0
        .equ    HEADER_LENGTH, 1
        .equ    HEADER_NAME, 2

        .equ    IMMEDIATE, 1            # flag: run this word even when compiling

# header: make the header of a word. The label of the word itself comes next,
# and then its code field.
#
# Without the 0, .balign adds nothing after a name, because the assembler expects
# code to be on a multiple of 4 already.
#
# Every header has the label 9, and 9b means the last one before here. So each
# word is linked to the one before, unless it is given another link.
        .macro  header name, flags=0, link=9b
        .balign 4, 0
        .word   \link
9:
        .byte   \flags
        .byte   name_end_\@ - name_\@
name_\@:
        .ascii  "\name"
name_end_\@:
        .balign 4, 0
        .endm
