/* Where things go in the memory of QEMU's virt board. */

ENTRY(start)

STACK_SIZE = 4K;

SECTIONS
{
    /* RAM begins here, and QEMU starts running at its first word. */
    . = 0x80000000;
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
