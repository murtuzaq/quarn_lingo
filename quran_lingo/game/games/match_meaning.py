from quran_lingo.game import questions
from quran_lingo.game.games.spec import Game


def make_factory(context):
    def next_question():
        return questions.build_match_question(context.words, context.progress)

    return next_question


GAME = Game("match_meaning", "Match the meaning", make_factory)
