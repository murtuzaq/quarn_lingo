import ast
from pathlib import Path

from quran_lingo.game import grading, timing
from quran_lingo.game.outcome import RIGHT, SKIPPED, TIMED_OUT, WRONG
from quran_lingo.game.questions import build_match_question, build_typed_question
from quran_lingo.game.registry import GAMES, GameContext
from quran_lingo.game.session import RoundSession
from quran_lingo.game.timer import RoundTimer
from quran_lingo.quran.repository import load_sentences, load_spotlight, load_words

GAME_DIR = Path(__file__).resolve().parent.parent / "quran_lingo" / "game"


class StubProgress:
    def __init__(self):
        self.scores = {}

    def get_score(self, word_id):
        return self.scores.get(word_id, 0)

    def apply_points(self, word_id, points):
        self.scores[word_id] = self.scores.get(word_id, 0) + points


def test_game_package_never_imports_tkinter_or_the_app():
    for path in GAME_DIR.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            if isinstance(node, ast.ImportFrom):
                names = [node.module]
            for name in names:
                assert not name.startswith("tkinter"), path.name
                assert name != "quran_lingo.app", path.name


def test_grade_choice_right_wrong_events():
    words = load_words()
    question = build_match_question(words, StubProgress())
    right = grading.grade_choice(question, question.answer_index, 2)
    assert right.result == RIGHT and right.word_events == [(question.word_id, 10)]
    wrong_index = (question.answer_index + 1) % 4
    wrong = grading.grade_choice(question, wrong_index, 2)
    assert wrong.result == WRONG
    assert wrong.word_events == [(question.word_id, -5), (question.choice_word_ids[wrong_index], -5)]


def test_grade_timeout_and_skip():
    question = build_typed_question(load_words(), StubProgress())
    assert grading.grade_timeout(question).result == TIMED_OUT
    assert grading.grade_timeout(question).word_events == [(question.word_id, -25)]
    skip = grading.grade_skip()
    assert skip.result == SKIPPED and skip.word_events == []


def test_session_applies_events_only_when_scored():
    words = load_words()
    for scored, expected in ((True, 10), (False, 0)):
        progress = StubProgress()
        context = GameContext(words, load_sentences(), load_spotlight(), progress)
        session = RoundSession(progress, lambda: GAMES[0].make_factory(context), "t", 2, scored)
        question = session.next_question()
        session.record(grading.grade_choice(question, question.answer_index, 2))
        assert progress.get_score(question.word_id) == expected
        assert session.correct == 1


def test_session_finishes_after_total_and_restarts_fresh():
    progress = StubProgress()
    context = GameContext(load_words(), load_sentences(), load_spotlight(), progress)
    session = RoundSession(progress, lambda: GAMES[1].make_factory(context), "t", 2, True)
    session.next_question()
    session.next_question()
    assert session.is_finished()
    assert not session.restarted().is_finished()


def test_every_registered_game_produces_challenges():
    progress = StubProgress()
    context = GameContext(load_words(), load_sentences(), load_spotlight(), progress)
    for game in GAMES:
        next_question = game.make_factory(context)
        for _ in range(20):
            assert next_question() is not None


def test_round_timer_with_fake_clock():
    now = [0.0]
    timer = RoundTimer(lambda: now[0])
    assert timer.stage() is None
    timer.start(timing.CHOICE_PLAN)
    assert timer.stage() == timing.GREEN
    now[0] = 6
    assert timer.stage() == timing.YELLOW
    assert timer.remaining() == 14
    now[0] = 21
    assert timer.stage() is None
