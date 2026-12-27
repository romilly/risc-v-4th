\ The greatest number that divides two others, by Euclid's method.
: gcd ( a b -- divisor )
  begin dup while
    swap over mod
  repeat drop ;
