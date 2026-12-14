import ast
import dataclasses
import json
from pathlib import Path

import pytest

from quran_lingo.core import actions
from quran_lingo.core.controller import AppController
from quran_lingo.core.fake_renderer import FakeRenderer
from quran_lingo.core.scripted_player import is_challenge_state, play_challenge
from quran_lingo.core.states import (
    ConfirmState,
    NameEntryState,
    ProfilePageState,
    ProfilePickerState,
    QuestionState,
    SkillTreeState,
    SummaryState,
    WordState,
)
from quran_lingo.game.registry import GAMES
from quran_lingo.progress import ProfileStore
from quran_lingo.quran.repository import load_sentences, load_spotlight, load_words

CORE_DIR = Path(__file__).resolve().parent.parent / "quran_lingo" / "core"


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def renderer():
    return FakeRenderer()


@pytest.fixture
def controller(tmp_path, renderer, clock):
    store = ProfileStore(tmp_path / "p.db")
    instance = AppController(renderer, store, load_words(), load_sentences(), load_spotlight(), clock)
    instance.start()
    yield instance
    store.close()


def sign_in(controller, name="Tester"):
    controller.dispatch(actions.NewPlayer())
    controller.dispatch(actions.SubmitName(name))


def correct_choice(controller):
    return controller.presenter.question.answer_index


def test_core_never_imports_tkinter():
    for path in CORE_DIR.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert not any(a.name.startswith("tkinter") for a in node.names), path.name
            if isinstance(node, ast.ImportFrom):
                assert not node.module.startswith("tkinter"), path.name


def test_starts_on_empty_picker_then_creates_player(controller, renderer):
    assert isinstance(renderer.current(), ProfilePickerState)
    assert renderer.current().profiles == []
    controller.dispatch(actions.NewPlayer())
    assert isinstance(renderer.current(), NameEntryState)
    controller.dispatch(actions.SubmitName("  "))
    assert renderer.current().error != ""
    controller.dispatch(actions.SubmitName("Ali"))
    state = renderer.current()
    assert isinstance(state, SkillTreeState)
    assert state.player_name == "Ali"
    assert len(state.tiles) == 24
    assert [game.game_id for game in state.games] == [game.game_id for game in GAMES]


def test_duplicate_name_is_rejected_and_cancel_returns(controller, renderer):
    sign_in(controller, "Ali")
    controller.dispatch(actions.SwitchPlayer())
    controller.dispatch(actions.NewPlayer())
    controller.dispatch(actions.SubmitName("ali"))
    assert "already" in renderer.current().error
    controller.dispatch(actions.CancelName())
    assert isinstance(renderer.current(), ProfilePickerState)


def test_rename_reset_delete_flow(controller, renderer):
    sign_in(controller, "Ali")
    controller.dispatch(actions.ShowProfilePage())
    assert isinstance(renderer.current(), ProfilePageState)
    controller.dispatch(actions.RequestRename())
    assert renderer.current().initial == "Ali"
    controller.dispatch(actions.SubmitName("Zed"))
    assert renderer.current().name == "Zed"
    controller.progress.apply_points(1, 40)
    controller.dispatch(actions.RequestReset())
    assert isinstance(renderer.current(), ConfirmState)
    controller.dispatch(actions.Confirm(False))
    assert controller.progress.get_score(1) == 40
    controller.dispatch(actions.RequestReset())
    controller.dispatch(actions.Confirm(True))
    assert controller.progress.get_score(1) == 0
    controller.dispatch(actions.RequestDelete())
    controller.dispatch(actions.Confirm(True))
    assert isinstance(renderer.current(), ProfilePickerState)
    assert renderer.current().profiles == []


def test_home_goes_to_picker_without_player_and_tree_with_one(controller, renderer):
    controller.dispatch(actions.Home())
    assert isinstance(renderer.current(), ProfilePickerState)
    sign_in(controller)
    controller.dispatch(actions.OpenWord(1))
    assert isinstance(renderer.current(), WordState)
    controller.dispatch(actions.Home())
    assert isinstance(renderer.current(), SkillTreeState)


def test_question_state_never_reveals_the_answer_before_answering(controller, renderer):
    sign_in(controller)
    controller.dispatch(actions.StartGame("match_meaning"))
    state = renderer.current()
    assert isinstance(state, QuestionState)
    assert all(choice.mark is None and choice.note == "" for choice in state.choices)
    assert state.answered is False and state.target_points is None
    assert state.timer is not None and state.timer.stage == "green" and state.timer.double_points is True


def test_correct_choice_in_green_doubles_and_marks(controller, renderer):
    sign_in(controller)
    controller.dispatch(actions.StartGame("match_meaning"))
    word_id = controller.presenter.question.word_id
    controller.dispatch(actions.Choose(correct_choice(controller)))
    state = renderer.current()
    assert state.answered and state.target_points == 10
    assert state.choices[controller.presenter.question.answer_index].mark == "correct"
    assert controller.progress.get_score(word_id) == 10


def test_correct_choice_in_yellow_is_normal(controller, renderer, clock):
    sign_in(controller)
    controller.dispatch(actions.StartGame("match_meaning"))
    word_id = controller.presenter.question.word_id
    clock.now = 6
    controller.dispatch(actions.Choose(correct_choice(controller)))
    assert renderer.current().target_points == 5
    assert controller.progress.get_score(word_id) == 5


def test_wrong_choice_marks_both_and_penalises_both(controller, renderer):
    sign_in(controller)
    controller.dispatch(actions.StartGame("match_meaning"))
    question = controller.presenter.question
    wrong = (question.answer_index + 1) % 4
    controller.progress.apply_points(question.word_id, 50)
    controller.progress.apply_points(question.choice_word_ids[wrong], 50)
    controller.dispatch(actions.Choose(wrong))
    state = renderer.current()
    assert state.target_points == -5
    assert state.choices[wrong].mark == "wrong" and state.choices[wrong].points == -5
    assert state.choices[question.answer_index].mark == "correct"
    assert controller.progress.get_score(question.word_id) == 45
    assert controller.progress.get_score(question.choice_word_ids[wrong]) == 45


def test_continue_before_answering_skips_without_reveal_or_score(controller, renderer):
    sign_in(controller)
    controller.dispatch(actions.StartGame("match_meaning"))
    word_id = controller.presenter.question.word_id
    controller.dispatch(actions.Continue())
    assert controller.session.skipped == 1 and controller.session.number == 2
    assert controller.progress.get_score(word_id) == 0
    assert renderer.current().answered is False


def test_tick_updates_timer_then_times_out(controller, renderer, clock):
    sign_in(controller)
    controller.dispatch(actions.StartGame("match_meaning"))
    word_id = controller.presenter.question.word_id
    controller.progress.apply_points(word_id, 50)
    clock.now = 6
    controller.dispatch(actions.Tick())
    assert renderer.timer_updates[-1].stage == "yellow"
    clock.now = 21
    controller.dispatch(actions.Tick())
    state = renderer.current()
    assert state.answered and state.target_points == -5 and "Time's up" in state.feedback_text
    assert controller.progress.get_score(word_id) == 45
    assert controller.session.timed_out == 1


def test_typed_round_scoring_and_empty_input(controller, renderer, clock):
    sign_in(controller)
    controller.dispatch(actions.StartGame("type_meaning"))
    controller.dispatch(actions.SubmitText("   "))
    assert renderer.current().answered is False
    word = next(w for w in controller.words if w.word_id == controller.presenter.question.word_id)
    clock.now = 12
    controller.dispatch(actions.SubmitText(word.also_accept[0]))
    state = renderer.current()
    assert state.input_kind == "typed" and state.target_points == 25 and state.feedback_good
    assert controller.progress.get_score(word.word_id) == 25


def test_practice_has_no_timer_no_points_and_returns_to_word(controller, renderer):
    sign_in(controller)
    controller.dispatch(actions.OpenWord(1))
    controller.dispatch(actions.StartPractice(1))
    state = renderer.current()
    assert state.scored is False and state.timer is None
    while isinstance(renderer.current(), QuestionState):
        controller.dispatch(actions.Continue())
    assert isinstance(renderer.current(), WordState)
    assert controller.progress.get_score(1) == 0
    assert not any(isinstance(s, SummaryState) for s in renderer.states)


@pytest.mark.parametrize("game", GAMES, ids=lambda game: game.game_id)
def test_every_registered_game_plays_a_full_round_headless(controller, renderer, game):
    sign_in(controller)
    controller.dispatch(actions.StartGame(game.game_id))
    guard = 0
    while is_challenge_state(renderer.current()) and guard < 100:
        guard += 1
        play_challenge(controller, renderer)
        controller.dispatch(actions.Continue())
    summary = renderer.current()
    assert isinstance(summary, SummaryState)
    assert summary.correct + summary.wrong >= game.challenges_per_round
    controller.dispatch(actions.PlayAgain())
    assert is_challenge_state(renderer.current())
    assert renderer.current().number == 1


def test_every_state_is_json_serialisable(controller, renderer):
    sign_in(controller)
    controller.dispatch(actions.ShowProfilePage())
    controller.dispatch(actions.OpenWord(1))
    for game in GAMES:
        controller.dispatch(actions.StartGame(game.game_id))
        for _ in range(2):
            play_challenge(controller, renderer)
            controller.dispatch(actions.Continue())
    controller.dispatch(actions.Home())
    assert len(renderer.states) > 10
    for state in renderer.states:
        json.dumps(dataclasses.asdict(state))
