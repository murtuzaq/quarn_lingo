from dataclasses import dataclass

from quran_lingo.game.games import fill_blank, match_meaning, match_pairs, type_meaning

QUESTIONS_PER_ROUND = 10


@dataclass
class GameContext:
    words: list
    sentences: list
    spotlight: list
    progress: object


GAMES = [match_meaning.GAME, fill_blank.GAME, type_meaning.GAME, match_pairs.GAME]
