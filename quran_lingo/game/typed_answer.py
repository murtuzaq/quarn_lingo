import difflib
import re

LEADING_FILLERS = ("to ", "the ", "a ", "he ", "she ", "they ")
FUZZY_MIN_TYPED_LENGTH = 4
FUZZY_MIN_CANDIDATE_LENGTH = 5
FUZZY_MIN_RATIO = 0.85


def normalize(text):
    cleaned = re.sub(r"\([^)]*\)", " ", text.lower())
    cleaned = re.sub(r"[^a-z' ]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    for filler in LEADING_FILLERS:
        if cleaned.startswith(filler):
            cleaned = cleaned[len(filler):]
    return cleaned


def accepted_answers(word):
    accepted = set()
    for part in word.meaning.split(";"):
        accepted.add(normalize(part))
    for part in word.also_accept:
        accepted.add(normalize(part))
    accepted.discard("")
    return accepted


def is_close_spelling(typed, candidate):
    if len(typed) < FUZZY_MIN_TYPED_LENGTH:
        return False
    if len(candidate) < FUZZY_MIN_CANDIDATE_LENGTH:
        return False
    ratio = difflib.SequenceMatcher(None, typed, candidate).ratio()
    if ratio >= FUZZY_MIN_RATIO:
        return True
    return False


def is_typed_answer_correct(typed, word):
    cleaned = normalize(typed)
    if cleaned == "":
        return False
    accepted = accepted_answers(word)
    if cleaned in accepted:
        return True
    for candidate in accepted:
        if is_close_spelling(cleaned, candidate):
            return True
    return False
