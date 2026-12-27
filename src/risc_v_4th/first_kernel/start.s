# The first code to run. It sets up Forth's registers and runs the first thread.
#
#   sp   PSP   the data stack, except for its top item
#   s1   RSP   the return stack
#   s2   IP    where to find the next word in the thread
#   s3   TOS   the top item of the data stack
#   t0   W     the word being run: the address of its code field
#   t1   X     a working register

        .globl  start                   # the linker needs to find this
start:
        la      sp, data_stack_top      # both stacks grow down
        la      s1, return_stack_top
        la      s2, first_thread
        j       next
