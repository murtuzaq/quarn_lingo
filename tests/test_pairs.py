import pytest

from quran_lingo.core import actions
from quran_lingo.core.fake_renderer import FakeRenderer
from quran_lingo.core.states import PairsState, SummaryState
from quran_lingo.core.controller import AppController
from quran_lingo.game import grading
from quran_lingo.game.outcome import RIGHT, WRONG
from quran_lingo.game.pairs import PAIRS_PER_BOARD, build_pairs_board
from quran_lingo.progress import ProfileStore
from quran_lingo.quran.repository import load_sentences, load_spotlight, load_words
from quran_lingo.quran.words import is_confusable


class Stub:
    def get_score(self, word_id):
        return 0


def test_board_has_five_distinct_unambiguous_words():
    words = load_words()
    for _ in range(50):
        board = build_pairs_board(words, Stub())
        assert len(board.words) == PAIRS_PER_BOARD
        assert sorted(board.left_order) == sorted(board.right_order) == list(range(PAIRS_PER_BOARD))
        for first in board.words:
            for second in board.words:
                if first is not second:
                    assert not is_confusable(first, second)


def test_grade_pair_right_and_wrong():
    words = load_words()
    right = grading.grade_pair(words[0], words[0])
    assert right.result == RIGHT and right.word_events == [(words[0].word_id, 5)]
    wrong = grading.grade_pair(words[0], words[1])
    assert wrong.result == WRONG
    assert wrong.word_events == [(words[0].word_id, -5), (words[1].word_id, -5)]


@pytest.fixture
def ctl(tmp_path):
    renderer = FakeRenderer()
    store = ProfileStore(tmp_path / "p.db")
    controller = AppController(renderer, store, load_words(), load_sentences(), load_spotlight(), lambda: 0.0)
    controller.start()
    controller.dispatch(actions.NewPlayer())
    controller.dispatch(actions.SubmitName("T"))
    controller.dispatch(actions.StartGame("match_pairs"))
    yield controller, renderer
    store.close()


def find_right(board, left_position):
    word = board.left_order[left_position]
    return board.right_order.index(word)


def test_correct_pair_scores_and_matches(ctl):
    controller, renderer = ctl
    board = controller.presenter.board
    word = board.words[board.left_order[0]]
    controller.dispatch(actions.Pick("left", 0))
    assert renderer.current().left[0].status == "selected"
    controller.dispatch(actions.Pick("right", find_right(board, 0)))
    state = renderer.current()
    assert state.left[0].status == "matched" and state.last_points == 5
    assert controller.progress.get_score(word.word_id) == 5


def test_wrong_pair_penalises_both_words_and_flashes(ctl):
    controller, renderer = ctl
    board = controller.presenter.board
    wrong_right = (find_right(board, 0) + 1) % PAIRS_PER_BOARD
    left_word = board.words[board.left_order[0]]
    right_word = board.words[board.right_order[wrong_right]]
    for word in (left_word, right_word):
        controller.progress.apply_points(word.word_id, 50)
    controller.dispatch(actions.Pick("right", wrong_right))
    controller.dispatch(actions.Pick("left", 0))
    state = renderer.current()
    assert state.left[0].status == "wrong" and state.right[wrong_right].status == "wrong"
    assert state.last_points == -5
    assert controller.progress.get_score(left_word.word_id) == 45
    assert controller.progress.get_score(right_word.word_id) == 45
    controller.dispatch(actions.Pick("left", 1))
    assert renderer.current().left[0].status == "idle"


def test_completing_a_board_enables_continue_and_finishes_round(ctl):
    controller, renderer = ctl
    for _ in range(2):
        board = controller.presenter.board
        for position in range(PAIRS_PER_BOARD):
            controller.dispatch(actions.Pick("left", position))
            controller.dispatch(actions.Pick("right", find_right(board, position)))
        assert renderer.current().answered and renderer.current().feedback_text == "All matched!"
        controller.dispatch(actions.Continue())
    summary = renderer.current()
    assert isinstance(summary, SummaryState)
    assert summary.correct == 10 and summary.wrong == 0


def test_continue_before_finishing_is_a_skip_with_no_penalty(ctl):
    controller, renderer = ctl
    controller.dispatch(actions.Continue())
    assert controller.session.skipped == 1
    assert isinstance(renderer.current(), PairsState) and renderer.current().number == 2


def test_matched_tile_ignores_further_clicks_and_no_timer(ctl):
    controller, renderer = ctl
    board = controller.presenter.board
    controller.dispatch(actions.Pick("left", 0))
    controller.dispatch(actions.Pick("right", find_right(board, 0)))
    controller.dispatch(actions.Pick("left", 0))
    assert renderer.current().left[0].status == "matched"
    assert renderer.current().timer is None
    controller.dispatch(actions.Tick())
