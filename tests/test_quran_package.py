import ast
from pathlib import Path

from quran_lingo.quran import statistics
from quran_lingo.quran.repository import load_sentences, load_spotlight, load_words
from quran_lingo.quran.verses import MAX_SHOWN_VERSE_WORDS, verses_for_word
from quran_lingo.quran.words import find_word, is_confusable

QURAN_DIR = Path(__file__).resolve().parent.parent / "quran_lingo" / "quran"
ALLOWED_QURAN_IMPORTS = ("quran_lingo.quran", "quran_lingo.paths")


def imported_modules(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            names.append(node.module)
    return names


def test_quran_package_imports_no_game_or_ui_code():
    for path in QURAN_DIR.glob("*.py"):
        for name in imported_modules(path):
            if name.startswith("quran_lingo"):
                assert name.startswith(ALLOWED_QURAN_IMPORTS), f"{path.name} imports {name}"
            assert not name.startswith("tkinter"), f"{path.name} imports tkinter"


def test_stage_one_has_24_words_in_rank_order():
    words = load_words()
    assert len(words) == 24
    ranks = [word.rank for word in words]
    assert ranks == sorted(ranks)


def test_stage_share_is_a_sensible_percentage():
    share = statistics.share_of_quran_percent(load_words())
    assert 30 < share < 60


def test_recognised_percent_scales_with_scores():
    words = load_words()
    none = {word.word_id: 0 for word in words}
    full = {word.word_id: 100 for word in words}
    assert statistics.recognised_percent(words, none) == 0
    assert statistics.recognised_percent(words, full) == statistics.share_of_quran_percent(words)


def test_find_word():
    words = load_words()
    assert find_word(words, words[3].word_id) is words[3]
    assert find_word(words, -1) is None


def test_words_sharing_a_meaning_are_confusable():
    words = load_words()
    assert is_confusable(words[0], words[0])


def test_every_word_has_short_verses_and_sentences():
    words = load_words()
    spotlight = load_spotlight()
    sentences = load_sentences()
    for word in words:
        verses = verses_for_word(spotlight, word.word_id)
        assert len(verses) >= 6
        assert all(len(verse.words) <= MAX_SHOWN_VERSE_WORDS for verse in verses)
    assert {sentence.word_id for sentence in sentences} <= {word.word_id for word in words}
