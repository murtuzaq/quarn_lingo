TOTAL_QURAN_WORDS = 74122
FULL_SCORE = 100


def share_of_quran_percent(words):
    total = 0
    for word in words:
        total += word.frequency
    return 100 * total / TOTAL_QURAN_WORDS


def recognised_percent(words, scores):
    covered = 0.0
    for word in words:
        covered += word.frequency * scores[word.word_id] / FULL_SCORE
    return 100 * covered / TOTAL_QURAN_WORDS
