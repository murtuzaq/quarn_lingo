from quran_lingo.game import questions
from quran_lingo.game.games.spec import Game


def make_factory(context):
    def next_question():
        return questions.build_typed_question(context.words, context.progress)

    return next_question


GAME = Game("type_meaning", "Type the meaning", make_factory)
