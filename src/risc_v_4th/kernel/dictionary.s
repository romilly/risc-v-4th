# Finding words by name. A vocabulary is a list of headers, newest first. It is
# known by the address of a cell that points to the newest header.

# SEARCH-WORDLIST ( address length vocabulary -- 0 | word 1 | word -1 )
# Look for a name in one vocabulary. The word is the address of its code field.
# The number above it is 1 for an immediate word, and -1 for any other.
        header  "SEARCH-WORDLIST"
search_wordlist:
        .word   search_wordlist_code
search_wordlist_code:
        lw      a1, 4(sp)
        lw      a2, 0(sp)
        mv      a3, s3
        addi    sp, sp, 4               # leave one item below the top
        call    search_vocabulary
        # Carry on into leave_search_result.

# leave_search_result: a0 holds a header, or 0 if nothing was found. Replace the
# top two items of the stack with the result of the search.
leave_search_result:
        bnez    a0, leave_word
        addi    sp, sp, 4
        li      s3, 0
        j       next
leave_word:
        lbu     t0, HEADER_LENGTH(a0)   # the code field comes after the name
        add     t0, t0, a0
        addi    t0, t0, HEADER_NAME + 3 # round up to a multiple of 4
        andi    t0, t0, -4
        sw      t0, 0(sp)
        lbu     t0, HEADER_FLAGS(a0)
        andi    t0, t0, IMMEDIATE
        li      s3, 1
        bnez    t0, next
        li      s3, -1
        j       next

# search_vocabulary: look for the name at a1, with its length in a2, in the
# vocabulary at a3. Return its header in a0, or 0. Uses a4, a5 and t0 to t4.
search_vocabulary:
        lw      a0, 0(a3)               # start with the newest word
        add     t3, a1, a2              # where the name ends
check_header:
        beqz    a0, search_finished     # there are no more words
        lbu     t0, HEADER_LENGTH(a0)
        bne     t0, a2, try_previous_header
        mv      t1, a1                  # compare the names from the start
        addi    t2, a0, HEADER_NAME
compare_next_character:
        beq     t1, t3, search_finished # every character was the same
        lbu     a4, 0(t1)
        jal     t0, to_upper_case
        mv      a5, a4
        lbu     a4, 0(t2)
        jal     t0, to_upper_case
        bne     a4, a5, try_previous_header
        addi    t1, t1, 1
        addi    t2, t2, 1
        j       compare_next_character
try_previous_header:
        lw      a0, HEADER_LINK(a0)
        j       check_header
search_finished:
        ret

# to_upper_case: change the character in a4 to a capital, if it is a small
# letter. The address to return to is in t0. Uses t4.
to_upper_case:
        li      t4, 'a'
        bltu    a4, t4, case_is_right
        li      t4, 'z'
        bgtu    a4, t4, case_is_right
        addi    a4, a4, 'A' - 'a'
case_is_right:
        jr      t0

# The vocabulary that holds the kernel's words. This must come after every
# header in the kernel.
        .balign 4
forth_words:
        .word   9b                      # the last header
