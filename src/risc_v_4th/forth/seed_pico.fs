
\ The ROM makes a random number each time that the chip starts. The function GS fills some
\ memory with facts about the chip (section 5.4.8.17). The flag 16 asks for that number.
\ The first cell says which flags it understood, and the number is in the next four. One
\ of them is enough. RND needs a seed that is not 0, so make sure of that.
create boot-facts 5 cells allot
: first-seed ( -- x )
  boot-facts 5 16 0 [char] G [char] S rom-function rom-call drop
  boot-facts cell+ @ 1 or ;
