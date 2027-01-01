\ Finding words by name. A vocabulary is a list of headers, newest first. It is
\ known by the address of a cell that points to the newest header. The search order
\ lists the vocabularies to look in.

\ SEARCH-WORDLIST ( address length vocabulary -- 0 | word 1 | word -1 )
\ Look for a name in one vocabulary. The word is the address of its code field.
\ The number above it is 1 for an immediate word, and -1 for any other.
header SEARCH-WORDLIST
label search_wordlist
code-field
  a1 4 psp lw,
  a2 0 psp lw,
  a3 tos mv,
  psp psp 4 addi,           \ leave one item below the top
  to search_vocabulary call,
  \ Carry on into leave_search_result.

\ leave_search_result: a0 holds a header, or 0 if nothing was found. Replace the
\ top two items of the stack with the result of the search.
label leave_search_result
  a0 to leave_word bnez,
  psp psp 4 addi,
  tos 0 li,
  to next j,
label leave_word
  t0 to found_header la,    \ INTERPRET looks at its flags
  a0 0 t0 sw,
  to find_code_field call,
  t0 0 psp sw,
  t0 header-flags a0 lbu,
  t0 t0 immediate-flag andi,
  tos 1 li,
  t0 to word_is_not_immediate beqz,
  to next j,                \ this is too far away for a branch
label word_is_not_immediate
  tos -1 li,
  to next j,

\ The header of the last word that was found.
label found_header
  0 ,

\ find_code_field: put the address of a word's code field in t0. Its header is at
\ a0. The code field comes after the name, at the next multiple of 4.
label find_code_field
  t0 header-length a0 lbu,
  t0 t0 a0 add,
  t0 t0 header-name 3 + addi,
  t0 t0 -4 andi,
  ret,

\ FIND-IN-ORDER ( address length -- 0 | word 1 | word -1 ) look for a name in
\ each vocabulary of the search order. The first word found is the result.
header FIND-IN-ORDER
label find_in_order
code-field
  a1 0 psp lw,
  a2 tos mv,
  a6 to search_order la,            \ where to find the next vocabulary
  a7 to search_order_length load,   \ how many are left
label search_next_vocabulary
  a0 0 li,
  a7 to leave_search_result beqz,
  a3 0 a6 lw,
  to search_vocabulary call,
  a0 to leave_search_result bnez,
  a6 a6 4 addi,
  a7 a7 -1 addi,
  to search_next_vocabulary j,

\ search_vocabulary: look for the name at a1, with its length in a2, in the
\ vocabulary at a3. Return its header in a0, or 0. Uses a4, a5 and t0 to t4.
label search_vocabulary
  a0 0 a3 lw,               \ start with the newest word
  t3 a1 a2 add,             \ where the name ends
label check_header
  a0 to search_finished beqz,       \ there are no more words
  t0 header-length a0 lbu,
  t0 a2 to try_previous_header bne,
  t1 a1 mv,                 \ compare the names from the start
  t2 a0 header-name addi,
label compare_next_character
  t1 t3 to search_finished beq,     \ every character was the same
  a4 0 t1 lbu,
  t0 to to_upper_case jal,
  a5 a4 mv,
  a4 0 t2 lbu,
  t0 to to_upper_case jal,
  a4 a5 to try_previous_header bne,
  t1 t1 1 addi,
  t2 t2 1 addi,
  to compare_next_character j,
label try_previous_header
  a0 header-link a0 lw,
  to check_header j,
label search_finished
  ret,

\ to_upper_case: change the character in a4 to a capital, if it is a small
\ letter. The address to return to is in t0. Uses t4.
label to_upper_case
  t4 char a li,
  a4 t4 to case_is_right bltu,
  t4 char z li,
  a4 t4 to case_is_right bgtu,
  a4 a4 char A char a - addi,
label case_is_right
  t0 jr,

\ GET-ORDER ( -- vocabularies count ) copy the search order to the stack. The
\ vocabulary that is searched first is on top, just below the count.
header GET-ORDER
label get_order
code-field
  psp psp -4 addi,
  tos 0 psp sw,
  tos to search_order_length load,
  t0 to search_order la,
  t1 tos 2 slli,
  t1 t1 t0 add,             \ the end of the search order
label push_next_vocabulary
  t0 t1 to push_this_vocabulary bne,
  to next j,                \ this is too far away for a branch
label push_this_vocabulary
  t1 t1 -4 addi,            \ work back to the first
  t2 0 t1 lw,
  psp psp -4 addi,
  t2 0 psp sw,
  to push_next_vocabulary j,

\ SET-ORDER ( vocabularies count -- ) change the search order. If the count is
\ -1, search only the kernel's words. There is room for 8 vocabularies, and
\ nothing checks that there are no more. If Ctrl-C stopped this part of the way through,
\ Forth might not be able to find any of its words, so turn interrupts off.
header SET-ORDER
label set_order
code-field
  t0 interrupts-on li,
  a2 t0 mstatus csrrc,      \ a2 = whether they were on
  a2 a2 interrupts-on andi,
  t0 -1 li,
  tos t0 to set_length bne,
  t0 to forth_words la,     \ act as if this and 1 were given
  psp psp -4 addi,
  t0 0 psp sw,
  tos 1 li,
label set_length
  t0 to search_order_length la,
  tos 0 t0 sw,
  t0 to search_order la,
label pop_next_vocabulary
  tos to order_is_set beqz,
  t1 0 psp lw,
  psp psp 4 addi,
  t1 0 t0 sw,
  t0 t0 4 addi,
  tos tos -1 addi,
  to pop_next_vocabulary j,
label order_is_set
  tos 0 psp lw,
  psp psp 4 addi,
  zero a2 mstatus csrrs,    \ turn them on again if they were
  to next j,

label search_order_length
  1 ,
label search_order          \ the first is searched first
  address-of forth_words
  7 cells zeros

\ The vocabulary that holds the kernel's words. This must come after every
\ header in the kernel.
label forth_words
  last-header @ ,
