CHOICE_RIGHT = 5
CHOICE_WRONG = 5
TYPED_RIGHT = 25
TYPED_WRONG = 25
PAIRS_RIGHT = 5
PAIRS_WRONG = 5

KIND_CHOICE = "choice"
KIND_TYPED = "typed"
KIND_PAIRS = "pairs"


def points_if_right(kind):
    if kind == KIND_PAIRS:
        return PAIRS_RIGHT
    if kind == KIND_TYPED:
        return TYPED_RIGHT
    return CHOICE_RIGHT


def points_if_wrong(kind):
    if kind == KIND_PAIRS:
        return PAIRS_WRONG
    if kind == KIND_TYPED:
        return TYPED_WRONG
    return CHOICE_WRONG
