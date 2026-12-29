
\ Everything has been compiled, so say that Forth is ready. The version must be the same
\ as in pyproject.toml.
: version ( -- address length ) s" risc-v-4th 0.2.18" ;
: .version ( -- ) version type space ;
version type cr
