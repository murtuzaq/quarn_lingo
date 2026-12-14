import random
from dataclasses import dataclass, field

from quran_lingo.game.questions import pick_target
from quran_lingo.quran.words import is_confusable

PAIRS_PER_BOARD = 5
MAX_PICK_ATTEMPTS = 200


@dataclass
class PairsBoard:
    words: list
    left_order: list
    right_order: list
    matched: set = field(default_factory=set)

    def is_complete(self):
        if len(self.matched) == len(self.words):
            return True
        return False

    def word_at(self, side, position):
        if side == "left":
            return self.left_order[position]
        return self.right_order[position]


def is_compatible(candidate, chosen):
    for other in chosen:
        if is_confusable(candidate, other) is True:
            return False
    return True


def pick_board_words(words, progress):
    chosen = []
    attempts = 0
    while len(chosen) < PAIRS_PER_BOARD and attempts < MAX_PICK_ATTEMPTS:
        attempts += 1
        candidate = pick_target(words, progress)
        if is_compatible(candidate, chosen) is True:
            chosen.append(candidate)
    return chosen


def build_pairs_board(words, progress):
    chosen = pick_board_words(words, progress)
    left_order = list(range(len(chosen)))
    right_order = list(range(len(chosen)))
    random.shuffle(left_order)
    random.shuffle(right_order)
    return PairsBoard(chosen, left_order, right_order)
