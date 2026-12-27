# Adding to the dictionary. New words and data go in the memory above the
# stacks. Nothing checks that there is room for them.

# HERE ( -- address ) the next free address in the dictionary.
        header  "HERE"
here:
        .word   enter, literal, here_contents, fetch, exit

# , ( x -- ) add a cell to the dictionary.
        header  ","
comma:
        .word   enter
        .word   here, store
        .word   here, literal, 4, plus, literal, here_contents, store
        .word   exit

here_contents:
        .word   dictionary_space        # the linker script says where this is
