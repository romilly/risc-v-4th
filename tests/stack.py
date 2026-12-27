"""Shows what some words leave on the data stack."""

from tests.answers import screen_after

SHOW_STACK = ": show-stack decimal begin depth while . repeat ;\n"


def stack_after(words: str, definitions: str = "") -> list[int]:
    """Run some words inside a definition, and return the whole stack, top item last."""
    typed = f"{SHOW_STACK}{definitions}\n: try {words} ;\ntry show-stack\n"
    answer = screen_after(typed).splitlines()[-1]
    items = answer.removeprefix("try show-stack ").removesuffix("ok")
    return [int(item) for item in reversed(items.split())]
