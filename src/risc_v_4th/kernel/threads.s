# What Forth does when it starts.

        .balign 4, 0
first_thread:
        .word   load_core, quit
