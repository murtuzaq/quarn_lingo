import csv
import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT_DIR / "data" / "source"
WORDS_PATH = ROOT_DIR / "data" / "stage1_words.csv"
OUTPUT_PATH = ROOT_DIR / "data" / "stage1_sentences.json"
MIN_TOKENS = 4
MAX_TOKENS = 8
SENTENCES_PER_WORD = 4
KASRA = "\u0650"
SHADDA = "\u0651"


def load_ayahs(file_name):
    path = SOURCE_DIR / file_name
    surahs = json.loads(path.read_text(encoding="utf-8"))["data"]["surahs"]
    ayahs = {}
    for surah in surahs:
        for ayah in surah["ayahs"]:
            ayahs[(surah["number"], ayah["numberInSurah"])] = ayah["text"]
    return ayahs


def load_words():
    with WORDS_PATH.open(encoding="utf-8") as words_file:
        words = list(csv.DictReader(words_file))
    return words


def build_form_lookup(words):
    lookup = {}
    for word in words:
        for form in word["match_forms"].split("|"):
            lookup.setdefault(form, word["id"])
    return lookup


def find_blankable_indexes(tokens, form_lookup):
    indexes = []
    for index, token in enumerate(tokens):
        if token in form_lookup:
            indexes.append(index)
    return indexes


def resolve_word_id(word_id, uthmani_token):
    if word_id == "1" and KASRA not in uthmani_token:
        return "13"
    if word_id == "4" and SHADDA not in uthmani_token:
        return "14"
    return word_id


def collect_candidates(simple, uthmani, english, form_lookup):
    candidates = {}
    for key, simple_text in simple.items():
        simple_tokens = simple_text.split()
        uthmani_tokens = uthmani[key].split()
        if len(simple_tokens) != len(uthmani_tokens):
            continue
        if len(simple_tokens) < MIN_TOKENS:
            continue
        if len(simple_tokens) > MAX_TOKENS:
            continue
        for index in find_blankable_indexes(simple_tokens, form_lookup):
            word_id = form_lookup[simple_tokens[index]]
            word_id = resolve_word_id(word_id, uthmani_tokens[index])
            candidates.setdefault(word_id, []).append(
                {
                    "ref": f"{key[0]}:{key[1]}",
                    "tokens": uthmani_tokens,
                    "blank_index": index,
                    "word_id": int(word_id),
                    "translation": english[key],
                }
            )
    return candidates


def pick_evenly(candidates, count):
    if len(candidates) <= count:
        return candidates
    step = len(candidates) / count
    picked = []
    for position in range(count):
        picked.append(candidates[int(position * step)])
    return picked


def main():
    simple = load_ayahs("ar.json")
    uthmani = load_ayahs("uth.json")
    english = load_ayahs("en.json")
    words = load_words()
    form_lookup = build_form_lookup(words)
    candidates = collect_candidates(simple, uthmani, english, form_lookup)
    sentences = []
    for word in words:
        word_candidates = candidates.get(word["id"], [])
        sentences.extend(pick_evenly(word_candidates, SENTENCES_PER_WORD))
        print(word["translit"], len(word_candidates))
    OUTPUT_PATH.write_text(json.dumps(sentences, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", len(sentences), "sentences")


if __name__ == "__main__":
    main()
