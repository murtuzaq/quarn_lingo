from quran_lingo.game import questions
from quran_lingo.game.games.spec import Game


def make_factory(context):
    def next_question():
        return questions.build_blank_question(context.words, context.sentences, context.progress)

    return next_question


GAME = Game("fill_blank", "Fill in the blank", make_factory)
