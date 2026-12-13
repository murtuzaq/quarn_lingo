import csv
import json
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
TOTAL_QURAN_WORDS = 74122
MAX_SHOWN_VERSE_WORDS = 12


@dataclass(frozen=True)
class Word:
    word_id: int
    rank: int
    arabic: str
    translit: str
    word_type: str
    root: str
    meaning: str
    frequency: int
    also_accept: list


@dataclass(frozen=True)
class Sentence:
    ref: str
    tokens: list
    blank_index: int
    word_id: int
    translation: str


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


@dataclass(frozen=True)
class SpotlightVerse:
    ref: str
    tier: int
    tier_label: str
    order: int
    label: str
    words: list
    translation: str

    def title(self):
        parts = [self.tier_label]
        if self.label != self.tier_label:
            if self.label.startswith("Quran") is False:
                parts.append(self.label)
        parts.append(self.ref)
        return "  ·  ".join(parts)

    def ayah_number(self):
        return int(self.ref.split(":")[1])

    def contains_word(self, word_id):
        for segments in self.words:
            for _, segment_word_id in segments:
                if segment_word_id == word_id:
                    return True
        return False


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


def verses_for_word(spotlight, word_id):
    matching = []
    for verse in spotlight:
        if len(verse.words) > MAX_SHOWN_VERSE_WORDS:
            continue
        if verse.contains_word(word_id):
            matching.append(verse)
    matching.sort(key=lambda verse: (verse.tier, verse.order, verse.ayah_number()))
    return matching
