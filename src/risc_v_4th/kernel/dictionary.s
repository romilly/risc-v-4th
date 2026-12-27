# Finding words by name. A vocabulary is a list of headers, newest first. It is
# known by the address of a cell that points to the newest header.
# The search order lists the vocabularies to look in.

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
        call    find_code_field
        sw      t0, 0(sp)
        lbu     t0, HEADER_FLAGS(a0)
        andi    t0, t0, IMMEDIATE
        li      s3, 1
        bnez    t0, next
        li      s3, -1
        j       next

# find_code_field: put the address of a word's code field in t0. Its header is at
# a0. The code field comes after the name, at the next multiple of 4.
find_code_field:
        lbu     t0, HEADER_LENGTH(a0)
        add     t0, t0, a0
        addi    t0, t0, HEADER_NAME + 3
        andi    t0, t0, -4
        ret

# FIND-IN-ORDER ( address length -- 0 | word 1 | word -1 ) look for a name in
# each vocabulary of the search order. The first word found is the result.
        header  "FIND-IN-ORDER"
find_in_order:
        .word   find_in_order_code
find_in_order_code:
        lw      a1, 0(sp)
        mv      a2, s3
        la      a6, search_order        # where to find the next vocabulary
        lw      a7, search_order_length # how many are left
search_next_vocabulary:
        li      a0, 0
        beqz    a7, leave_search_result
        lw      a3, 0(a6)
        call    search_vocabulary
        bnez    a0, leave_search_result
        addi    a6, a6, 4
        addi    a7, a7, -1
        j       search_next_vocabulary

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

# GET-ORDER ( -- vocabularies count ) copy the search order to the stack. The
# vocabulary that is searched first is on top, just below the count.
        header  "GET-ORDER"
get_order:
        .word   get_order_code
get_order_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        lw      s3, search_order_length
        la      t0, search_order
        slli    t1, s3, 2
        add     t1, t1, t0              # the end of the search order
push_next_vocabulary:
        beq     t0, t1, next
        addi    t1, t1, -4              # work back to the first
        lw      t2, 0(t1)
        addi    sp, sp, -4
        sw      t2, 0(sp)
        j       push_next_vocabulary

# SET-ORDER ( vocabularies count -- ) change the search order. If the count is
# -1, search only the kernel's words. There is room for 8 vocabularies, and
# nothing checks that there are no more.
        header  "SET-ORDER"
set_order:
        .word   set_order_code
set_order_code:
        li      t0, -1
        bne     s3, t0, set_length
        la      t0, forth_words         # act as if this and 1 were given
        addi    sp, sp, -4
        sw      t0, 0(sp)
        li      s3, 1
set_length:
        la      t0, search_order_length
        sw      s3, 0(t0)
        la      t0, search_order
pop_next_vocabulary:
        beqz    s3, order_is_set
        lw      t1, 0(sp)
        addi    sp, sp, 4
        sw      t1, 0(t0)
        addi    t0, t0, 4
        addi    s3, s3, -1
        j       pop_next_vocabulary
order_is_set:
        lw      s3, 0(sp)
        addi    sp, sp, 4
        j       next

        .balign 4
search_order_length:
        .word   1
search_order:                           # the first is searched first
        .word   forth_words
        .space  7 * 4

# The vocabulary that holds the kernel's words. This must come after every
# header in the kernel.
        .balign 4
forth_words:
        .word   9b                      # the last header
