from quran_lingo.game.games.spec import Game
from quran_lingo.game.pairs import build_pairs_board


def make_factory(context):
    def next_board():
        return build_pairs_board(context.words, context.progress)

    return next_board


GAME = Game("match_pairs", "Match pairs", make_factory, presenter="pairs", challenges_per_round=2)
