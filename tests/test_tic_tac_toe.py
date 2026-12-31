"""Checks the rules of tic-tac-toe, by playing it at the prompt."""

import shutil
from pathlib import Path

import pytest
from hamcrest import assert_that, contains_string, empty, ends_with, equal_to, not_

from risc_v_4th.adapters.qemu_runner import QemuRunner

pytestmark = pytest.mark.skipif(
    shutil.which("qemu-system-riscv32") is None, reason="QEMU is not installed"
)

GAME = Path(__file__).parent.parent / "examples" / "tic-tac-toe.fs"
# These moves fill the board, and nobody wins.
DRAW = "1 2 3 5 4 6 8 7 9"


def play(moves: str, players: str = "") -> str:
    """Play in each square in turn, X first, and return what the last move shows."""
    lines = [f"{players} new-game".strip(), *(f"{square} play" for square in moves.split())]
    typed = "\n".join([*lines, "depth ."])
    screen = QemuRunner().run(f"{GAME.read_text()}\n{typed}\n")
    mistakes = [line for line in screen.splitlines() if line.endswith(" ?")]
    assert_that(mistakes, empty())
    # Nothing is left on the stack.
    before, after = screen.rstrip().rsplit("\ndepth . ", 1)
    assert_that(after, equal_to("0 ok"))
    return before.rsplit(f"{lines[-1]} ", 1)[1].lstrip("\n")


def test_a_new_game_has_an_empty_board() -> None:
    board = " 1 | 2 | 3\n 4 | 5 | 6\n 7 | 8 | 9\nX to play ok"
    assert_that(play(""), equal_to(board))


def test_players_take_turns() -> None:
    board = " O | 2 | 3\n 4 | X | 6\n 7 | 8 | X\nO to play ok"
    assert_that(play("5 1 9"), equal_to(board))


@pytest.mark.parametrize("square", ["5", "0", "10", "-1"])
def test_refuses_a_square_that_is_taken_or_does_not_exist(square: str) -> None:
    answer = play(f"5 {square}")
    assert_that(answer, equal_to("You cannot play there. O to play ok"))
    # It is still the turn of the same player, and the board has not changed.
    board = " O | 2 | 3\n 4 | X | 6\n 7 | 8 | 9\nX to play ok"
    assert_that(play(f"5 {square} 1"), equal_to(board))


@pytest.mark.parametrize(
    "line", ["1 2 3", "4 5 6", "7 8 9", "1 4 7", "2 5 8", "3 6 9", "1 5 9", "3 5 7"]
)
def test_three_in_a_line_wins(line: str) -> None:
    first, second, third = line.split()
    others = [square for square in "123456789" if square not in line]
    x_wins = play(f"{first} {others[0]} {second} {others[1]} {third}")
    assert_that(x_wins, ends_with("X wins ok"))


def test_the_second_player_can_win() -> None:
    assert_that(play("1 4 2 5 9 6"), ends_with("O wins ok"))


def test_nobody_wins_if_the_board_is_full() -> None:
    assert_that(play(DRAW), ends_with("Nobody wins ok"))


def test_the_last_move_can_win() -> None:
    assert_that(play("1 2 3 4 5 6 8 7 9"), ends_with("X wins ok"))


@pytest.mark.parametrize(
    ("moves", "result"), [("1 4 2 5 3", "X wins"), (DRAW, "Nobody wins")]
)
def test_nobody_can_play_when_the_game_is_over(moves: str, result: str) -> None:
    answer = play(f"{moves} 9")
    assert_that(answer, equal_to(f"You cannot play there. {result} ok"))


def test_a_new_game_forgets_the_last_one() -> None:
    moves = "1 play 4 play 2 play 5 play 3 play"
    screen = QemuRunner().run(
        f"{GAME.read_text()}\nnew-game {moves}\nnew-game\n9 play\n"
    )
    board = " 1 | 2 | 3\n 4 | 5 | 6\n 7 | 8 | X\nO to play ok"
    assert_that(screen.rstrip(), ends_with(board))


def test_the_pico_answers_each_move() -> None:
    """It likes the middle best."""
    board = " X | 2 | 3\n 4 | O | 6\n 7 | 8 | 9\nX to play ok"
    assert_that(play("1", "one-player"), equal_to(f"The Pico plays 5 \n{board}"))


@pytest.mark.parametrize(
    ("moves", "answer", "result"),
    [
        ("5", 1, "X to play"),  # the middle is taken, so it plays in a corner
        ("1 2", 3, "X to play"),  # it stops X from winning
        ("5 3 9", 4, "O wins"),  # it wins, and does not need to stop X at 6
        ("1 9 7", 4, "X to play"),  # X could win in two places, so it can only stop one
        ("5 9 2", 8, "X to play"),
    ],
)
def test_the_pico_wins_or_stops_x(moves: str, answer: int, result: str) -> None:
    shown = play(moves, "one-player")
    assert_that(shown.splitlines()[0], equal_to(f"The Pico plays {answer} "))
    assert_that(shown, ends_with(f"{result} ok"))


@pytest.mark.parametrize(
    ("moves", "result"), [("1 9 7 8", "X wins"), ("5 9 2 4 7", "Nobody wins")]
)
def test_the_pico_does_not_play_after_the_end(moves: str, result: str) -> None:
    shown = play(moves, "one-player")
    assert_that(shown, not_(contains_string("The Pico plays")))
    assert_that(shown, ends_with(f"{result} ok"))


def test_the_pico_waits_if_its_opponent_cannot_play_there() -> None:
    answer = play("1 5", "one-player")
    assert_that(answer, equal_to("You cannot play there. X to play ok"))


def test_two_people_can_play_again() -> None:
    board = " X | 2 | 3\n 4 | 5 | 6\n 7 | 8 | 9\nO to play ok"
    assert_that(play("1", "one-player two-players"), equal_to(board))
