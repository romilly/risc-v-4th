"""Checks the words for random numbers. Under QEMU, they always begin in the same way."""

from hamcrest import (
    assert_that,
    equal_to,
    greater_than,
    has_length,
    less_than,
)

from tests.stack import stack_after


def xorshift(seed: int, count: int) -> list[int]:
    """Return what RND should give after a seed, as signed numbers."""
    numbers: list[int] = []
    for _ in range(count):
        seed ^= seed << 13 & 0xFFFFFFFF
        seed ^= seed >> 17
        seed ^= seed << 5 & 0xFFFFFFFF
        number = seed * 0x9E3779BB & 0xFFFFFFFF
        numbers.append(number - (number >> 31 << 32))
    return numbers


def test_a_seed_always_gives_the_same_numbers() -> None:
    assert_that(stack_after("1234 seed ! rnd rnd rnd"), equal_to(xorshift(1234, 3)))
    assert_that(stack_after("-1 seed ! rnd"), equal_to(xorshift(0xFFFFFFFF, 1)))


def test_random_stays_below_its_limit_and_reaches_every_number() -> None:
    rolls = stack_after("1 seed ! 100 0 do 6 random loop")
    assert_that(set(rolls), equal_to(set(range(6))))


def test_every_number_is_about_as_likely() -> None:
    counted = stack_after(
        "7 seed ! 6000 0 do 1 6 random cells counts + +! loop"
        " 6 0 do i cells counts + @ loop",
        "create counts 6 cells allot counts 6 cells erase",
    )
    assert_that(sum(counted), equal_to(6000))
    # The usual spread is about 29 each way, so this allows more than 5 times that.
    assert_that(min(counted), greater_than(840))
    assert_that(max(counted), less_than(1160))


def test_small_seeds_give_different_first_rolls() -> None:
    rolls = stack_after("20 1 do i seed ! 6 random loop")
    assert_that(len(set(rolls)), greater_than(3))


def test_limits_with_only_one_answer() -> None:
    assert_that(stack_after("1 random 0 random"), equal_to([0, 0]))


def test_numbers_can_be_used_without_choosing_a_seed() -> None:
    numbers = stack_after("rnd rnd rnd")
    assert_that(set(numbers), has_length(3))


def test_a_seed_of_zero_asks_for_the_first_seed_again() -> None:
    first, _, again = stack_after("rnd rnd 0 seed ! rnd")
    assert_that(again, equal_to(first))
