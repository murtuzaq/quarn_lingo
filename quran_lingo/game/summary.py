from dataclasses import dataclass

from quran_lingo.quran import statistics

MASTERED_SCORE = 100


@dataclass(frozen=True)
class ProfileSummary:
    mastery_percent: float
    mastered_count: int
    word_count: int
    recognised_percent: float


def summarise(words, scores):
    complete = {}
    mastered = 0
    total = 0
    for word in words:
        score = scores.get(word.word_id, 0)
        complete[word.word_id] = score
        total += score
        if score >= MASTERED_SCORE:
            mastered += 1
    recognised = statistics.recognised_percent(words, complete)
    return ProfileSummary(total / len(words), mastered, len(words), recognised)
