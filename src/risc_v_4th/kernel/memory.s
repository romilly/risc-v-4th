# Reading and writing memory. The address of a cell must be a multiple of 4.

# @ ( address -- x ) read a cell.
        header  "@"
fetch:
        .word   fetch_code
fetch_code:
        lw      s3, 0(s3)
        j       next

# ! ( x address -- ) write a cell.
        header  "!"
store:
        .word   store_code
store_code:
        lw      t1, 0(sp)
        sw      t1, 0(s3)
        lw      s3, 4(sp)
        addi    sp, sp, 8
        j       next

# C@ ( address -- character ) read one byte.
        header  "C@"
c_fetch:
        .word   c_fetch_code
c_fetch_code:
        lbu     s3, 0(s3)
        j       next

# C! ( character address -- ) write one byte.
        header  "C!"
c_store:
        .word   c_store_code
c_store_code:
        lw      t1, 0(sp)
        sb      t1, 0(s3)
        lw      s3, 4(sp)
        addi    sp, sp, 8
        j       next

# variable_code: push the address of the data that comes just after the word's
# code field. Built-in variables use this.
variable_code:
        addi    sp, sp, -4
        sw      s3, 0(sp)
        addi    s3, t0, 4               # W is the address of the code field
        j       next
