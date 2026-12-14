from quran_lingo.core import actions
from quran_lingo.core.states import PairsState, PairTile
from quran_lingo.game import grading
from quran_lingo.game.outcome import RIGHT

IDLE = "idle"
SELECTED = "selected"
MATCHED = "matched"
WRONG = "wrong"
LEFT = "left"
RIGHT_SIDE = "right"


class PairsPresenter:
    def __init__(self, session, words, clock, show):
        self.session = session
        self.show = show
        self.board = None
        self.answered = False
        self.selected = None
        self.flash = None
        self.last_points = None

    def start(self, board):
        self.board = board
        self.show(self.build_state())

    def skip(self):
        self.session.record(grading.grade_skip())

    def tick(self, update_timer):
        return

    def handle(self, action):
        if isinstance(action, actions.Pick) is False:
            return
        if self.answered is True:
            return
        self.flash = None
        word = self.board.word_at(action.side, action.index)
        if self.is_matched(word) is True:
            self.show(self.build_state())
            return
        if self.selected is None or self.selected[0] == action.side:
            self.selected = (action.side, action.index)
            self.show(self.build_state())
            return
        self.attempt(action)

    def is_matched(self, word_index):
        if word_index in self.board.matched:
            return True
        return False

    def attempt(self, action):
        first_side, first_index = self.selected
        self.selected = None
        left_index, right_index = self.positions(first_side, first_index, action)
        left_word = self.board.words[self.board.left_order[left_index]]
        right_word = self.board.words[self.board.right_order[right_index]]
        outcome = grading.grade_pair(left_word, right_word)
        self.session.record(outcome)
        self.last_points = None
        if self.session.scored is True:
            self.last_points = outcome.target_points
        if outcome.result == RIGHT:
            self.board.matched.add(self.board.left_order[left_index])
        else:
            self.flash = (left_index, right_index)
        if self.board.is_complete() is True:
            self.answered = True
        self.show(self.build_state())

    def positions(self, first_side, first_index, action):
        if first_side == LEFT:
            return first_index, action.index
        return action.index, first_index

    def build_state(self):
        session = self.session
        feedback = ""
        if self.answered is True:
            feedback = "All matched!"
        return PairsState(
            title=session.title,
            number=session.number,
            total=session.total,
            scored=session.scored,
            left=self.build_tiles(LEFT),
            right=self.build_tiles(RIGHT_SIDE),
            answered=self.answered,
            last_points=self.last_points,
            feedback_text=feedback,
        )

    def build_tiles(self, side):
        tiles = []
        order = self.board.left_order
        if side == RIGHT_SIDE:
            order = self.board.right_order
        for position, word_index in enumerate(order):
            word = self.board.words[word_index]
            text = word.arabic
            if side == RIGHT_SIDE:
                text = word.meaning
            tiles.append(PairTile(text, side == LEFT, self.status_of(side, position, word_index)))
        return tiles

    def status_of(self, side, position, word_index):
        if word_index in self.board.matched:
            return MATCHED
        if self.flash is not None:
            flashed = self.flash[0]
            if side == RIGHT_SIDE:
                flashed = self.flash[1]
            if flashed == position:
                return WRONG
        if self.selected == (side, position):
            return SELECTED
        return IDLE
