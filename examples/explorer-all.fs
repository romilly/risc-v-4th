\ Load everything for the Pimoroni Explorer, with the FORTH command. A web page cannot
\ include files, so there you need to load these one at a time, in this order.
include explorer-display.fs
include screen-text.fs
include explorer-text.fs
include tic-tac-toe.fs
include qwst-pad.fs
include explorer-game.fs
include timing.fs
