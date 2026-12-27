/* Where things go in the memory of a Pico 2 or a Pico Plus 2 W. */

ENTRY(start_board)

STACK_SIZE = 4K;

SECTIONS
{
    /* The RP2350 has 520 KB of its own memory, which begins here. */
    . = 0x20000000;
    .kernel : { *(.text) }

    /* Both stacks grow down from their tops. */
    . = ALIGN(16);
    . += STACK_SIZE;
    data_stack_top = .;
    . += STACK_SIZE;
    return_stack_top = .;

    /* New words use the rest of the memory. */
    dictionary_space = .;
}
