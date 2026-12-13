import sqlite3

from quran_lingo.game.summary import summarise
from quran_lingo.progress import ProfileStore, Progress, validate_name
from quran_lingo.quran.repository import load_words


def test_validate_name_rules():
    assert validate_name("  ", []) != ""
    assert validate_name("x" * 21, []) != ""
    assert validate_name("Ali", ["ali"]) != ""
    assert validate_name("Ali", ["Sara"]) == ""


def test_profiles_keep_separate_scores(tmp_path):
    store = ProfileStore(tmp_path / "p.db")
    first = Progress(store, store.create_profile("A"))
    second = Progress(store, store.create_profile("B"))
    first.apply_points(1, 30)
    assert first.get_score(1) == 30
    assert second.get_score(1) == 0


def test_rename_reset_delete(tmp_path):
    store = ProfileStore(tmp_path / "p.db")
    profile_id = store.create_profile("A")
    progress = Progress(store, profile_id)
    progress.apply_points(1, 30)
    store.rename_profile(profile_id, "Zed")
    assert store.profile_names() == ["Zed"]
    progress.reset()
    assert progress.get_score(1) == 0
    progress.apply_points(2, 10)
    store.delete_profile(profile_id)
    assert store.list_profiles() == []
    assert store.scores_for(profile_id) == {}


def test_legacy_single_user_progress_is_migrated(tmp_path):
    path = tmp_path / "legacy.db"
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE mastery (word_id INTEGER PRIMARY KEY, score INTEGER NOT NULL)")
    connection.execute("INSERT INTO mastery VALUES (1, 40), (2, 15)")
    connection.commit()
    connection.close()
    store = ProfileStore(path)
    profiles = store.list_profiles()
    assert [name for _, name, _ in profiles] == ["Player 1"]
    assert store.scores_for(profiles[0][0]) == {1: 40, 2: 15}
    store.close()
    again = ProfileStore(path)
    assert len(again.list_profiles()) == 1


def test_summary_numbers():
    words = load_words()
    scores = {word.word_id: 100 for word in words}
    summary = summarise(words, scores)
    assert summary.mastery_percent == 100
    assert summary.mastered_count == len(words)
    assert 30 < summary.recognised_percent < 60
    empty = summarise(words, {})
    assert empty.mastery_percent == 0 and empty.recognised_percent == 0


def test_app_starts_on_player_picker_and_selecting_opens_tree(app):
    app.leave_profile()
    assert app.profile_id is None
    ranked = app.ranked_profiles()
    assert [name for _, _, name, _ in ranked] == ["Tester"]
    app.select_profile(ranked[0][1], "Tester")
    assert app.progress is not None


def test_ranking_orders_best_first(app):
    other = app.store.create_profile("Better")
    Progress(app.store, other).apply_points(1, 80)
    names = [name for _, _, name, _ in app.ranked_profiles()]
    assert names == ["Better", "Tester"]


def test_delete_current_profile_returns_to_picker(app, monkeypatch):
    from quran_lingo import app as app_module
    monkeypatch.setattr(app_module.messagebox, "askyesno", lambda *a, **k: True)
    app.confirm_delete()
    assert app.profile_id is None
    assert app.store.list_profiles() == []
