# Adding to the dictionary. New words and data go in the memory above the
# stacks. Nothing checks that there is room for them.

# HERE ( -- address ) the next free address in the dictionary.
        header  "HERE"
here:
        .word   enter, literal, here_contents, fetch, exit

# , ( x -- ) add a cell to the dictionary.
        header  ","
comma:
        .word   enter, here, store, literal, 4, allot, exit

# ALLOT ( n -- ) make n bytes of space in the dictionary, or give them back if n is
# negative.
        header  "ALLOT"
allot:
        .word   enter, here, plus, literal, here_contents, store, exit

# The next free address. New words go in the space after the stacks at first.
here_contents:
        .word   dictionary_space        # the linker script says where this is

# CREATE ( -- ) take a name from the line, and make a word that gives the
# address of whatever is added to the dictionary next. A spare cell comes
# between the code field and the data, for DOES> to use.
        header  "CREATE"
create:
        .word   enter
        .word   parse_name, make_header
        .word   literal, created_code, comma
        .word   literal, 0, comma
        .word   reveal, exit

# created_code: what a word made by CREATE does.
created_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        addi    s3, t0, 8               # skip the code field and the spare cell
        j       next

# DOES> ( -- ) give the newest word, which CREATE has just made, an action. The
# action is the rest of the definition that DOES> is in. So this puts the address
# of the rest in the new word's spare cell, and then returns, as EXIT does.
        header  "DOES>"
does:
        .word   does_code
does_code:
        lw      a0, newest_header
        call    find_code_field
        la      t1, run_action
        sw      t1, 0(t0)
        sw      s2, 4(t0)               # IP is the address of the rest
        j       exit_code

# run_action: what a word does after DOES> has changed it. Push the address of its
# data, as created_code does, and then run its action as enter runs a thread.
run_action:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        addi    s3, t0, 8
        addi    s1, s1, -4              # remember where to carry on afterwards
        sw      s2, 0(s1)
        lw      s2, 4(t0)               # the spare cell
        j       next

# [ ( -- ) stop compiling, and run the words that follow. This is immediate, so
# it works inside a definition.
        header  "[", IMMEDIATE
left_bracket:
        .word   enter, literal, 0, state, store, exit

# ] ( -- ) start compiling, or carry on after [.
        header  "]"
right_bracket:
        .word   enter, literal, -1, state, store, exit

# : ( -- ) take a name from the line, and start to define it. The words that
# follow are added to its thread, instead of being run. It cannot be found until
# the definition is complete, so it can use an older word with the same name.
        header  ":"
colon:
        .word   enter
        .word   parse_name, make_header
        .word   literal, enter, comma           # its code field
        .word   right_bracket, exit

# ; ( -- ) finish a definition. This is immediate, so it runs while the rest of
# the definition is being compiled.
        header  ";", IMMEDIATE
semicolon:
        .word   enter
        .word   literal, exit, comma
        .word   reveal, left_bracket, exit

# RECURSE ( -- ) compile the word that is being defined into its own definition.
# Its name cannot be used for this, because it cannot be found until the end.
        header  "RECURSE", IMMEDIATE
recurse:
        .word   enter, newest_word, comma, exit

# newest_word ( -- word ) the address of the code field of the newest word.
        .balign 4
newest_word:
        .word   newest_word_code
newest_word_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        lw      a0, newest_header
        call    find_code_field
        mv      s3, t0
        j       next

# IMMEDIATE ( -- ) make the newest word immediate, so that it is run even when
# Forth is compiling.
        header  "IMMEDIATE"
immediate:
        .word   immediate_code
immediate_code:
        lw      t0, newest_header
        lbu     t1, HEADER_FLAGS(t0)
        ori     t1, t1, IMMEDIATE
        sb      t1, HEADER_FLAGS(t0)
        j       next

# ' ( -- word ) take a name from the line, and find the word that it belongs to.
        header  "'"
tick:
        .word   enter, find_name, drop, exit

# POSTPONE ( -- ) take a name from the line, and delay what the compiler would do
# with it until the word being defined is run. An immediate word would be run, so
# just compile it. Any other word would be compiled, so compile a number, which is
# the word's address, and then the word that compiles it.
        header  "POSTPONE", IMMEDIATE
postpone:
        .word   enter
        .word   find_name, zero_less_than, zero_branch, compile_word
        .word   literal, literal, comma, comma
        .word   literal, comma
compile_word:
        .word   comma, exit

# find_name ( -- word 1|-1 ) take a name from the line, and look for it. The
# number is 1 for an immediate word, and -1 for any other. If there is no such
# word, say so and return to the prompt.
        .balign 4
find_name:
        .word   enter
        .word   parse_name, over, over, find_in_order
        .word   dup, zero_equals, zero_branch, name_has_a_word
        .word   drop, unknown_name              # ( address length 0 )
name_has_a_word:
        .word   to_r, to_r, drop, drop, r_from, r_from, exit

# MAKE-HEADER ( address length -- ) add a header with this name to the
# dictionary. See headers.s for its layout. The word cannot be found until
# REVEAL has run.
        header  "MAKE-HEADER"
make_header:
        .word   make_header_code
make_header_code:
        lw      a1, 0(sp)               # a1 = the next character of the name
        lw      a2, here_contents       # a2 = the next free address, at a
        addi    a2, a2, 3               # multiple of 4
        andi    a2, a2, -4
        lw      t0, current_vocabulary  # link to the newest word that is
        lw      t0, 0(t0)               # already in the vocabulary
        sw      t0, 0(a2)
        addi    a2, a2, 4               # the header's address comes after it
        la      t0, newest_header
        sw      a2, 0(t0)
        sb      zero, HEADER_FLAGS(a2)
        sb      s3, HEADER_LENGTH(a2)
        addi    a2, a2, HEADER_NAME
        add     a3, a2, s3              # a3 = where the name will end
copy_next_character:
        beq     a2, a3, fill_with_zeros
        lbu     t0, 0(a1)
        sb      t0, 0(a2)
        addi    a1, a1, 1
        addi    a2, a2, 1
        j       copy_next_character
fill_with_zeros:
        andi    t0, a2, 3               # stop at a multiple of 4
        beqz    t0, header_is_complete
        sb      zero, 0(a2)
        addi    a2, a2, 1
        j       fill_with_zeros
header_is_complete:
        la      t0, here_contents
        sw      a2, 0(t0)
        lw      s3, 4(sp)
        addi    sp, sp, 8
        j       next

# REVEAL ( -- ) put the newest header in its vocabulary, so that it is found.
        header  "REVEAL"
reveal:
        .word   enter
        .word   literal, newest_header, fetch
        .word   literal, current_vocabulary, fetch, store
        .word   exit

# GET-CURRENT ( -- vocabulary ) where new words go.
        header  "GET-CURRENT"
get_current:
        .word   enter, literal, current_vocabulary, fetch, exit

# SET-CURRENT ( vocabulary -- ) change where new words go.
        header  "SET-CURRENT"
set_current:
        .word   enter, literal, current_vocabulary, store, exit

# NEWEST ( -- address ) the cell that holds the address of the newest header.
        header  "NEWEST"
newest:
        .word   variable_code
newest_header:
        .word   0

# The vocabulary where new words go.
current_vocabulary:
        .word   forth_words
