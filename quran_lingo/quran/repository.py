import csv
import json

from quran_lingo.paths import DATA_DIR
from quran_lingo.quran.models import Sentence, SpotlightVerse, Word


def load_words():
    with (DATA_DIR / "stage1_words.csv").open(encoding="utf-8") as words_file:
        rows = list(csv.DictReader(words_file))
    words = []
    for row in rows:
        words.append(
            Word(
                word_id=int(row["id"]),
                rank=int(row["rank"]),
                arabic=row["arabic"],
                translit=row["translit"],
                word_type=row["type"],
                root=row["root"],
                meaning=row["meaning"],
                frequency=int(row["frequency"]),
                also_accept=row["also_accept"].split("|"),
            )
        )
    return words


def load_sentences():
    raw = json.loads((DATA_DIR / "stage1_sentences.json").read_text(encoding="utf-8"))
    sentences = []
    for item in raw:
        sentences.append(
            Sentence(
                ref=item["ref"],
                tokens=item["tokens"],
                blank_index=item["blank_index"],
                word_id=item["word_id"],
                translation=item["translation"],
            )
        )
    return sentences


def load_spotlight():
    raw = json.loads((DATA_DIR / "stage1_spotlight.json").read_text(encoding="utf-8"))
    verses = []
    for item in raw:
        verses.append(
            SpotlightVerse(
                ref=item["ref"],
                tier=item["tier"],
                tier_label=item["tier_label"],
                order=item["order"],
                label=item["label"],
                words=item["words"],
                translation=item["translation"],
            )
        )
    return verses
