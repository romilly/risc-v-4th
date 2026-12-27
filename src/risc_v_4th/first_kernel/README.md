# The first kernel

**Do not change these files.** They are version 0.2.0 of Forth, written for the GNU assembler. Their only use is to build the current kernel, by running the metacompiler. They have their own copies of `core.fs`, `assembler.fs` and `greeting.fs`.

The current kernel is in `../metacompiler/` and `../forth/`. It must stay possible to build it with this one. So the metacompiler can only use words that this kernel has.
