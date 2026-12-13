from quran_lingo.game import questions
from quran_lingo.quran.verses import verses_for_word


def make_factory(context, word):
    verses = verses_for_word(context.spotlight, word.word_id)

    def make_source():
        queue = questions.build_targeted_questions(word, context.words, context.progress, verses)
        return lambda: queue.pop(0)

    return make_source


def question_count(context, word):
    verses = verses_for_word(context.spotlight, word.word_id)
    count = questions.targeted_question_count(verses)
    return count
