from quran_lingo.game import scoring, timing
from quran_lingo.quran.repository import load_words
from quran_lingo.game.questions import Question, build_match_question, build_typed_question
from quran_lingo.progress import ProfileStore, Progress
from quran_lingo.game.typed_answer import is_typed_answer_correct


def test_choice_points():
    assert scoring.points_if_right(scoring.KIND_CHOICE) == 5
    assert scoring.points_if_wrong(scoring.KIND_CHOICE) == 5


def test_typed_points():
    assert scoring.points_if_right(scoring.KIND_TYPED) == 25
    assert scoring.points_if_wrong(scoring.KIND_TYPED) == 25


def test_timer_stages_choice_plan():
    plan = timing.CHOICE_PLAN
    assert timing.stage_at(plan, 0) == timing.GREEN
    assert timing.stage_at(plan, 4.9) == timing.GREEN
    assert timing.stage_at(plan, 5) == timing.YELLOW
    assert timing.stage_at(plan, 14.9) == timing.YELLOW
    assert timing.stage_at(plan, 15) == timing.RED
    assert timing.stage_at(plan, 19.9) == timing.RED
    assert timing.stage_at(plan, 20) is None


def test_only_green_doubles():
    assert timing.multiplier_for(timing.GREEN) == 2
    assert timing.multiplier_for(timing.YELLOW) == 1
    assert timing.multiplier_for(timing.RED) == 1


def test_progress_is_clamped(tmp_path):
    store = ProfileStore(tmp_path / "p.db")
    progress = Progress(store, store.create_profile("A"))
    assert progress.apply_points(1, 150) == 100
    assert progress.apply_points(1, -500) == 0
    store.close()


def test_match_questions_have_four_distinct_choices_and_one_answer():
    words = load_words()
    progress_stub = type("P", (), {"get_score": lambda self, word_id: 0})()
    for _ in range(100):
        question = build_match_question(words, progress_stub)
        assert len(set(question.choices)) == 4
        assert 0 <= question.answer_index < 4
        assert len(set(question.choice_word_ids)) == 4


def test_typed_answer_accepts_meaning_and_rejects_nonsense():
    word = load_words()[0]
    assert is_typed_answer_correct(word.also_accept[0], word)
    assert not is_typed_answer_correct("zzzzzz", word)
    assert not is_typed_answer_correct("   ", word)


def test_typed_question_kind():
    words = load_words()
    progress_stub = type("P", (), {"get_score": lambda self, word_id: 0})()
    question = build_typed_question(words, progress_stub)
    assert question.kind == scoring.KIND_TYPED
