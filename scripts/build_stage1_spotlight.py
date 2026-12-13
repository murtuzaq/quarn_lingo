import csv
import json
import unicodedata
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT_DIR / "data" / "source"
PRIORITY_PATH = ROOT_DIR / "data" / "priority_verses.csv"
OUTPUT_PATH = ROOT_DIR / "data" / "stage1_spotlight.json"
NO_WORD = 0
MIN_VERSES_PER_WORD = 6
MAX_SHOWN_VERSE_WORDS = 12
MAX_EXTRA_VERSE_WORDS = 10
EXTRA_TIER = 4
EXTRA_TIER_LABEL = "More places in the Quran"
EXTRA_ORDER = 99

WORD_RULES = {
    1: {"lem": "مِن", "pos": "P"},
    2: {"lem": "اللَّه"},
    3: {"lem": "فِي"},
    4: {"lem": "إِنّ", "pos": "P"},
    5: {"lem": "قالَ"},
    6: {"lem": "عَلَى"},
    7: {"lem": "الَّذِي"},
    8: {"lem": "لا", "tag": "NEG"},
    9: {"lem": "كانَ"},
    10: {"lem": "ما"},
    11: {"lem": "رَبّ"},
    12: {"lem": "إِلَى"},
    13: {"lem": "مَن"},
    14: {"lem": "إِن", "tag": "COND"},
    15: {"lem": "أَن", "pos": "P"},
    16: {"lem": "إِلّا"},
    17: {"lem": "آمَنَ"},
    18: {"lem": "ذا", "tag": "DEM", "word_tag": "DIST"},
    19: {"lem": "عَن"},
    20: {"lem": "أَرْض"},
    21: {"lem": "قَد"},
    22: {"lem": "إِذا"},
    23: {"lem": "قَوْم"},
    24: {"lem": "آيَة"},
}


def parse_morphology():
    words = {}
    for line in (SOURCE_DIR / "morph.txt").read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) != 4:
            continue
        surah, ayah, word_number, _ = parts[0].split(":")
        segment = {"form": parts[1], "pos": parts[2], "tags": parts[3].split("|")}
        words.setdefault((int(surah), int(ayah)), {}).setdefault(int(word_number), []).append(segment)
    return words


def normalize(text):
    return unicodedata.normalize("NFC", text)


def lemma_of(segment):
    for tag in segment["tags"]:
        if tag.startswith("LEM:"):
            return normalize(tag[4:])
    return ""


def is_stem(segment):
    if "PREF" in segment["tags"]:
        return False
    if "SUFF" in segment["tags"]:
        return False
    return True


def matches_rule(segment, word_tags, rule):
    if lemma_of(segment) != normalize(rule["lem"]):
        return False
    if "pos" in rule and segment["pos"] != rule["pos"]:
        return False
    if "tag" in rule and rule["tag"] not in segment["tags"]:
        return False
    if "word_tag" in rule and rule["word_tag"] not in word_tags:
        return False
    return True


def stage_word_id_of(segment, word_tags):
    if is_stem(segment) is False:
        return NO_WORD
    for word_id, rule in WORD_RULES.items():
        if matches_rule(segment, word_tags, rule):
            return word_id
    return NO_WORD


def collect_word_tags(segments):
    tags = set()
    for segment in segments:
        tags.update(segment["tags"])
    return tags


def build_verse_words(verse_words):
    built = []
    for word_number in sorted(verse_words):
        segments = verse_words[word_number]
        word_tags = collect_word_tags(segments)
        built.append([[segment["form"], stage_word_id_of(segment, word_tags)] for segment in segments])
    return built


def load_translations():
    surahs = json.loads((SOURCE_DIR / "en.json").read_text(encoding="utf-8"))["data"]["surahs"]
    translations = {}
    for surah in surahs:
        for ayah in surah["ayahs"]:
            translations[(surah["number"], ayah["numberInSurah"])] = ayah["text"]
    return translations


def ayah_count(translations, surah):
    count = 0
    for key in translations:
        if key[0] == surah:
            count += 1
    return count


def read_priority_rows():
    with PRIORITY_PATH.open(encoding="utf-8") as priority_file:
        return list(csv.DictReader(priority_file))


def last_ayah_of(row, translations):
    if row["last_ayah"] == "all":
        return ayah_count(translations, int(row["surah"]))
    return int(row["last_ayah"])


def build_priority_verses(morphology, translations):
    verses = []
    for row in read_priority_rows():
        surah = int(row["surah"])
        for ayah in range(int(row["first_ayah"]), last_ayah_of(row, translations) + 1):
            verses.append(
                {
                    "ref": f"{surah}:{ayah}",
                    "tier": int(row["tier"]),
                    "tier_label": row["tier_label"],
                    "order": int(row["order"]),
                    "label": row["label"],
                    "words": build_verse_words(morphology[(surah, ayah)]),
                    "translation": translations[(surah, ayah)],
                }
            )
    return verses


def word_ids_in(verse):
    found = set()
    for word in verse["words"]:
        for _, word_id in word:
            if word_id != NO_WORD:
                found.add(word_id)
    return found


def count_verses_per_word(verses):
    counts = {word_id: 0 for word_id in WORD_RULES}
    for verse in verses:
        if len(verse["words"]) > MAX_SHOWN_VERSE_WORDS:
            continue
        for word_id in word_ids_in(verse):
            counts[word_id] += 1
    return counts


def build_extra_candidates(morphology, translations, taken_refs):
    candidates = {word_id: [] for word_id in WORD_RULES}
    for (surah, ayah), verse_words in sorted(morphology.items()):
        ref = f"{surah}:{ayah}"
        if ref in taken_refs:
            continue
        if len(verse_words) > MAX_EXTRA_VERSE_WORDS:
            continue
        verse = {
            "ref": ref,
            "tier": EXTRA_TIER,
            "tier_label": EXTRA_TIER_LABEL,
            "order": EXTRA_ORDER,
            "label": f"Quran {ref}",
            "words": build_verse_words(verse_words),
            "translation": translations[(surah, ayah)],
        }
        for word_id in word_ids_in(verse):
            candidates[word_id].append(verse)
    return candidates


def top_up_verses(verses, morphology, translations):
    counts = count_verses_per_word(verses)
    taken_refs = {verse["ref"] for verse in verses}
    candidates = build_extra_candidates(morphology, translations, taken_refs)
    added = {}
    for word_id, count in counts.items():
        missing = MIN_VERSES_PER_WORD - count
        if missing <= 0:
            continue
        ranked = sorted(candidates[word_id], key=lambda verse: len(verse["words"]))
        for verse in ranked[:missing]:
            added[verse["ref"]] = verse
    return list(added.values())


def main():
    morphology = parse_morphology()
    translations = load_translations()
    verses = build_priority_verses(morphology, translations)
    verses.extend(top_up_verses(verses, morphology, translations))
    OUTPUT_PATH.write_text(json.dumps(verses, ensure_ascii=False), encoding="utf-8")
    report(verses)


def report(verses):
    counts = count_verses_per_word(verses)
    print("verses:", len(verses))
    print("verses per word id:", counts)


if __name__ == "__main__":
    main()
