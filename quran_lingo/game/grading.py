from quran_lingo.game import scoring
from quran_lingo.game.outcome import RIGHT, SKIPPED, TIMED_OUT, WRONG, Outcome
from quran_lingo.game.typed_answer import is_typed_answer_correct


def grade_choice(question, chosen, multiplier):
    if chosen == question.answer_index:
        return right_outcome(question, multiplier)
    penalty = scoring.points_if_wrong(question.kind)
    events = [(question.word_id, -penalty)]
    if question.choice_word_ids is not None:
        events.append((question.choice_word_ids[chosen], -penalty))
    return Outcome(WRONG, events, target_points=-penalty, chosen_points=-penalty)


def grade_typed(question, typed, word, multiplier):
    if is_typed_answer_correct(typed, word) is True:
        return right_outcome(question, multiplier)
    penalty = scoring.points_if_wrong(question.kind)
    return Outcome(WRONG, [(question.word_id, -penalty)], target_points=-penalty)


def grade_pair(left_word, right_word):
    if left_word.word_id == right_word.word_id:
        points = scoring.points_if_right(scoring.KIND_PAIRS)
        return Outcome(RIGHT, [(left_word.word_id, points)], target_points=points)
    penalty = scoring.points_if_wrong(scoring.KIND_PAIRS)
    events = [(left_word.word_id, -penalty), (right_word.word_id, -penalty)]
    return Outcome(WRONG, events, target_points=-penalty, chosen_points=-penalty)


def grade_timeout(question):
    penalty = scoring.points_if_wrong(question.kind)
    return Outcome(TIMED_OUT, [(question.word_id, -penalty)], target_points=-penalty)


def grade_skip():
    return Outcome(SKIPPED, [])


def right_outcome(question, multiplier):
    points = scoring.points_if_right(question.kind) * multiplier
    return Outcome(RIGHT, [(question.word_id, points)], target_points=points)
