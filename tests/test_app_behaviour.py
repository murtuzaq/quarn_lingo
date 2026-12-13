from quran_lingo.game import timing
from quran_lingo.game.registry import GAMES


def score_of(app, word_id):
    return app.progress.get_score(word_id)


def wrong_index(question):
    for index in range(len(question.choices)):
        if index != question.answer_index:
            return index


def test_correct_choice_in_green_is_doubled(app):
    app.start_game(GAMES[0])
    question = app.question
    app.on_choice(question.answer_index)
    assert score_of(app, question.word_id) == 10


def test_correct_choice_in_yellow_is_normal(app, clock):
    app.start_game(GAMES[0])
    question = app.question
    clock.advance(6)
    app.on_choice(question.answer_index)
    assert score_of(app, question.word_id) == 5


def test_wrong_choice_penalises_both_words(app):
    app.start_game(GAMES[0])
    question = app.question
    app.progress.apply_points(question.word_id, 50)
    chosen = wrong_index(question)
    chosen_id = question.choice_word_ids[chosen]
    app.progress.apply_points(chosen_id, 50)
    app.on_choice(chosen)
    assert score_of(app, question.word_id) == 45
    assert score_of(app, chosen_id) == 45


def test_continue_before_answering_is_a_skip_with_no_score_change(app):
    app.start_game(GAMES[0])
    first = app.question
    app.on_continue()
    assert app.session.skipped == 1
    assert score_of(app, first.word_id) == 0
    assert app.session.number == 2


def test_continue_after_answering_just_advances(app):
    app.start_game(GAMES[0])
    app.on_choice(app.question.answer_index)
    app.on_continue()
    assert app.session.skipped == 0
    assert app.session.number == 2


def test_timeout_penalises_target_only(app, clock):
    app.start_game(GAMES[0])
    question = app.question
    app.progress.apply_points(question.word_id, 50)
    clock.advance(timing.CHOICE_PLAN.total_seconds() + 1)
    app.timer_tick()
    assert score_of(app, question.word_id) == 45
    assert app.session.timed_out == 1


def test_typed_correct_in_yellow_gives_25(app, clock):
    app.start_game(GAMES[2])
    question = app.question
    word = app.word_by_id(question.word_id)
    clock.advance(12)
    app.typed_entry.insert(0, word.also_accept[0])
    app.on_submit_typed()
    assert score_of(app, question.word_id) == 25


def test_typed_wrong_loses_25(app):
    app.start_game(GAMES[2])
    question = app.question
    app.progress.apply_points(question.word_id, 60)
    app.typed_entry.insert(0, "qqqqqqqq")
    app.on_submit_typed()
    assert score_of(app, question.word_id) == 35


def test_empty_typed_answer_is_ignored(app):
    app.start_game(GAMES[2])
    app.typed_entry.insert(0, "   ")
    app.on_submit_typed()
    assert app.answered is False


def test_practice_gives_no_points_and_no_timer(app):
    word = app.words[0]
    app.start_targeted_round(word)
    assert app.timer.plan is None
    question = app.question
    if question.kind == "choice":
        app.on_choice(question.answer_index)
    assert score_of(app, word.word_id) == 0


def test_practice_returns_to_word_page_without_summary(app, monkeypatch):
    word = app.words[0]
    shown = []
    monkeypatch.setattr(app, "show_word", lambda w: shown.append(w))
    monkeypatch.setattr(app, "show_round_summary", lambda: shown.append("summary"))
    app.start_targeted_round(word)
    for _ in range(app.session.total):
        app.on_continue()
        app.on_continue() if app.answered else None
    assert shown == [word]


def test_scored_round_still_shows_summary(app, monkeypatch):
    shown = []
    monkeypatch.setattr(app, "show_round_summary", lambda: shown.append("summary"))
    app.start_game(GAMES[0])
    for _ in range(app.session.total):
        app.on_continue()
    assert shown == ["summary"]
