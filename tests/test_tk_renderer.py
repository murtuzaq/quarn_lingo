import ast
import tkinter as tk
from pathlib import Path

from quran_lingo.core import actions
from quran_lingo.core.states import ProfilePickerState, QuestionState, SkillTreeState, SummaryState, WordState
from quran_lingo.render.tk import theme

PACKAGE = Path(__file__).resolve().parent.parent / "quran_lingo"


def sign_in(app, name="Tester"):
    app.controller.dispatch(actions.NewPlayer())
    app.controller.dispatch(actions.SubmitName(name))
    app.root.update()


def widgets(root):
    found = [root]
    for child in root.winfo_children():
        found.extend(widgets(child))
    return found


def buttons_with_text(app, text):
    return [w for w in widgets(app.renderer.screen) if isinstance(w, tk.Button) and w.cget("text") == text]


def test_only_the_render_package_and_app_import_tkinter():
    offenders = []
    for path in PACKAGE.rglob("*.py"):
        relative = path.relative_to(PACKAGE).as_posix()
        if relative.startswith("render/") or relative == "app.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and any(a.name.startswith("tkinter") for a in node.names):
                offenders.append(relative)
            if isinstance(node, ast.ImportFrom) and node.module.startswith("tkinter"):
                offenders.append(relative)
    assert offenders == []


def test_every_screen_renders(tk_app):
    assert isinstance(tk_app.renderer.current_state, ProfilePickerState)
    sign_in(tk_app)
    assert isinstance(tk_app.renderer.current_state, SkillTreeState)
    for action in (actions.ShowProfilePage(), actions.RequestRename(), actions.CancelName(), actions.RequestReset(), actions.Confirm(False), actions.OpenWord(1)):
        tk_app.controller.dispatch(action)
        tk_app.root.update()
    assert isinstance(tk_app.renderer.current_state, WordState)


def test_clicking_buttons_plays_a_round_to_the_summary(tk_app):
    sign_in(tk_app)
    buttons_with_text(tk_app, "Match the meaning")[0].invoke()
    for _ in range(10):
        view = tk_app.renderer.question_view
        view.choice_buttons[tk_app.controller.presenter.question.answer_index].invoke()
        tk_app.root.update()
        view.continue_button.invoke()
        tk_app.root.update()
    assert isinstance(tk_app.renderer.current_state, SummaryState)
    assert tk_app.renderer.current_state.correct == 10


def test_wrong_pick_colours_both_buttons_and_shows_points(tk_app):
    sign_in(tk_app)
    buttons_with_text(tk_app, "Match the meaning")[0].invoke()
    view = tk_app.renderer.question_view
    answer = tk_app.controller.presenter.question.answer_index
    wrong = (answer + 1) % 4
    view.choice_buttons[wrong].invoke()
    tk_app.root.update()
    assert view.choice_buttons[wrong].cget("bg") == theme.WRONG_COLOR
    assert view.choice_buttons[answer].cget("bg") == theme.CORRECT_COLOR
    assert view.choice_delta_labels[wrong].cget("text") == "-5"
    assert view.delta_label.cget("text") == "-5"


def test_timer_bar_follows_ticks_and_times_out(tk_app, tk_clock):
    sign_in(tk_app)
    buttons_with_text(tk_app, "Match the meaning")[0].invoke()
    view = tk_app.renderer.question_view
    tk_clock.now = 6
    tk_app.controller.dispatch(actions.Tick())
    assert theme.STAGE_COLORS["yellow"] in view.timer_canvas.itemcget(view.timer_bar, "fill")
    tk_clock.now = 30
    tk_app.controller.dispatch(actions.Tick())
    assert tk_app.renderer.current_state.answered is True
    assert "Time's up" in tk_app.renderer.question_view.feedback.cget("text")


def test_practice_has_no_timer_bar_and_returns_to_word_page(tk_app):
    sign_in(tk_app)
    tk_app.controller.dispatch(actions.OpenWord(1))
    tk_app.controller.dispatch(actions.StartPractice(1))
    assert tk_app.renderer.question_view.timer_canvas is None
    while isinstance(tk_app.renderer.current_state, QuestionState):
        tk_app.renderer.question_view.continue_button.invoke()
    assert isinstance(tk_app.renderer.current_state, WordState)


def test_typed_question_checks_and_locks_the_entry(tk_app):
    sign_in(tk_app)
    buttons_with_text(tk_app, "Type the meaning")[0].invoke()
    view = tk_app.renderer.question_view
    view.typed_entry.insert(0, "qqqq")
    view.submit_button.invoke()
    assert str(view.typed_entry.cget("state")) == "disabled"
    assert view.feedback.cget("text").startswith("Answer:")


def test_escape_goes_home(tk_app):
    sign_in(tk_app)
    tk_app.controller.dispatch(actions.OpenWord(1))
    tk_app.renderer.on_escape(None)
    assert isinstance(tk_app.renderer.current_state, SkillTreeState)


def test_pairs_game_renders_and_colours_matches_and_mistakes(tk_app):
    sign_in(tk_app)
    buttons_with_text(tk_app, "Match pairs")[0].invoke()
    view = tk_app.renderer.question_view
    presenter = tk_app.controller.presenter
    board = presenter.board
    left_word = board.left_order[0]
    right_for_left = board.right_order.index(left_word)
    wrong_right = (right_for_left + 1) % len(board.right_order)
    view.left_buttons[0].invoke()
    view.right_buttons[wrong_right].invoke()
    assert view.left_buttons[0].cget("bg") == theme_color("wrong")
    assert view.points_label.cget("text") == "-5"
    view.left_buttons[0].invoke()
    view.right_buttons[right_for_left].invoke()
    assert view.left_buttons[0].cget("bg") == theme_color("matched")
    assert view.points_label.cget("text") == "+5"


def test_pairs_round_can_be_completed_by_clicking(tk_app):
    from quran_lingo.core.scripted_player import play_challenge
    sign_in(tk_app)
    buttons_with_text(tk_app, "Match pairs")[0].invoke()
    for _ in range(2):
        play_challenge(tk_app.controller, tk_app.renderer)
        tk_app.renderer.question_view.continue_button.invoke()
    assert isinstance(tk_app.renderer.current_state, SummaryState)


def theme_color(status):
    from quran_lingo.render.tk.views.pairs import STATUS_COLORS
    return STATUS_COLORS[status]
