
\ Random numbers. Each one is made from the one before, so they only look random. The same
\ seed always gives the same numbers, which is useful for testing.
\
\ This is George Marsaglia's xorshift. It mixes the bits by shifting a copy of the number
\ and combining the two, three times. It goes through every number except 0 before it
\ repeats. 0 would only ever give 0.
: xorshift ( x -- x )
  dup 13 lshift xor
  dup 17 rshift xor
  dup 5 lshift xor ;

\ Until you store a seed, it is 0. That asks the board for one that nobody can guess.
variable seed

\ RND gives any number that fits in a cell. The multiplication mixes the bits again.
\ Without it, a small seed would begin with small numbers.
hex
: rnd ( -- x )
  seed @ ?dup 0= if first-seed then
  xorshift dup seed !  9e3779bb * ;
decimal

\ 6 RANDOM gives a number from 0 to 5. RND is a fraction of the largest cell, so this takes
\ the same fraction of the limit: the high half of their product.
: random ( limit -- n ) rnd um* swap drop ;
