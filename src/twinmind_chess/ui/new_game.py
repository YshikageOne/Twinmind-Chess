from collections.abc import Callable, Sequence
from enum import Enum, auto
from random import choice


class NewGameColor(Enum):
    WHITE = auto()
    BLACK = auto()
    RANDOM = auto()


def orientation_for(
    color: NewGameColor,
    *,
    choice_fn: Callable[[Sequence[bool]], bool] = choice,
) -> bool:
    if color is NewGameColor.WHITE:
        return True
    if color is NewGameColor.BLACK:
        return False
    return choice_fn((True, False))
