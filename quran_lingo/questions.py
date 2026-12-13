import random
from dataclasses import dataclass

from quran_lingo.scoring import KIND_CHOICE, KIND_TYPED

CHOICE_COUNT = 4
BLANK = "\u0640" * 8
BASE_WEIGHT = 10


@dataclass
class Question:
    word_id: int
    prompt_arabic: str
    prompt_text: str
    translation: str
    choices: list
    answer_index: int
    choice_is_arabic: bool
    kind: str = KIND_CHOICE
    correct_text: str = ""
    choice_notes: list = None
    choice_word_ids: list = None
    prompt_entries: list = None
    revealed_entries: list = None


def meaning_parts(word):
    parts = set()
    for part in word.meaning.split(";"):
        parts.add(part.strip())
    return parts


def is_confusable(first, second):
    if first.word_id == second.word_id:
        return True
    shared = meaning_parts(first) & meaning_parts(second)
    if len(shared) > 0:
        return True
    return False


def pick_distractors(target, words, count):
    pool = []
    for word in words:
        if is_confusable(target, word) is False:
            pool.append(word)
    return random.sample(pool, count)


def pick_target(words, progress):
    weights = []
    for word in words:
        weights.append(BASE_WEIGHT + 100 - progress.get_score(word.word_id))
    return random.choices(words, weights=weights, k=1)[0]


def shuffle_with_answer(target, distractors):
    options = [target] + distractors
    random.shuffle(options)
    return options, options.index(target)


def notes_for(options, choice_is_arabic):
    notes = []
    for option in options:
        if choice_is_arabic is True:
            notes.append(option.meaning)
        else:
            notes.append(option.arabic)
    return notes


def build_match_question(words, progress, target=None, arabic_to_meaning=None):
    if target is None:
        target = pick_target(words, progress)
    if arabic_to_meaning is None:
        arabic_to_meaning = random.choice([True, False])
    options, answer_index = shuffle_with_answer(target, pick_distractors(target, words, CHOICE_COUNT - 1))
    if arabic_to_meaning is True:
        return Question(
            word_id=target.word_id,
            prompt_arabic=target.arabic,
            prompt_text=f"{target.translit}  ({target.word_type})",
            translation="",
            choices=[option.meaning for option in options],
            answer_index=answer_index,
            choice_is_arabic=False,
            choice_notes=notes_for(options, False),
            choice_word_ids=[option.word_id for option in options],
        )
    return Question(
        word_id=target.word_id,
        prompt_arabic="",
        prompt_text=target.meaning,
        translation="",
        choices=[option.arabic for option in options],
        answer_index=answer_index,
        choice_is_arabic=True,
        choice_notes=notes_for(options, True),
        choice_word_ids=[option.word_id for option in options],
    )


def build_typed_question(words, progress, target=None):
    if target is None:
        target = pick_target(words, progress)
    return Question(
        word_id=target.word_id,
        prompt_arabic=target.arabic,
        prompt_text="Type the meaning in English",
        translation="",
        choices=[],
        answer_index=-1,
        choice_is_arabic=False,
        kind=KIND_TYPED,
        correct_text=target.meaning,
    )


def sentences_for_word(sentences, word_id):
    matching = []
    for sentence in sentences:
        if sentence.word_id == word_id:
            matching.append(sentence)
    return matching


def pick_sentence_target(words, sentences, progress):
    for _ in range(50):
        target = pick_target(words, progress)
        if len(sentences_for_word(sentences, target.word_id)) > 0:
            return target
    return None


def sentence_entries(sentence, reveal=False):
    entries = []
    for index, token in enumerate(sentence.tokens):
        if index == sentence.blank_index:
            if reveal is True:
                entries.append((token, True))
            else:
                entries.append((BLANK, True))
        else:
            entries.append((token, False))
    return entries


def render_blanked_sentence(sentence):
    tokens = list(sentence.tokens)
    tokens[sentence.blank_index] = BLANK
    return " ".join(tokens)


def build_blank_question(words, sentences, progress):
    target = pick_sentence_target(words, sentences, progress)
    sentence = random.choice(sentences_for_word(sentences, target.word_id))
    options, answer_index = shuffle_with_answer(target, pick_distractors(target, words, CHOICE_COUNT - 1))
    return Question(
        word_id=target.word_id,
        prompt_arabic=render_blanked_sentence(sentence),
        prompt_entries=sentence_entries(sentence),
        revealed_entries=sentence_entries(sentence, reveal=True),
        prompt_text=f"Quran {sentence.ref}",
        translation=sentence.translation,
        choices=[option.arabic for option in options],
        answer_index=answer_index,
        choice_is_arabic=True,
        choice_notes=notes_for(options, True),
        choice_word_ids=[option.word_id for option in options],
    )


SPOTLIGHT_BLANK_COUNT = 3
SPOTLIGHT_POOL_SIZE = 8


def spotlight_entries(verse, target_word_id, reveal=False):
    entries = []
    for segments in verse.words:
        pieces = []
        is_blank = False
        for form, segment_word_id in segments:
            if segment_word_id == target_word_id:
                is_blank = True
                if reveal is True:
                    pieces.append(form)
                else:
                    pieces.append(BLANK)
            else:
                pieces.append(form)
        entries.append(("".join(pieces), is_blank))
    return entries


def render_spotlight_verse(verse, target_word_id):
    rendered = []
    for segments in verse.words:
        pieces = []
        for form, segment_word_id in segments:
            if segment_word_id == target_word_id:
                pieces.append(BLANK)
            else:
                pieces.append(form)
        rendered.append("".join(pieces))
    return " ".join(rendered)


def build_spotlight_blank_question(verse, target, words):
    options, answer_index = shuffle_with_answer(target, pick_distractors(target, words, CHOICE_COUNT - 1))
    return Question(
        word_id=target.word_id,
        prompt_arabic=render_spotlight_verse(verse, target.word_id),
        prompt_entries=spotlight_entries(verse, target.word_id),
        revealed_entries=spotlight_entries(verse, target.word_id, reveal=True),
        prompt_text=verse.title(),
        translation=verse.translation,
        choices=[option.arabic for option in options],
        answer_index=answer_index,
        choice_is_arabic=True,
        choice_notes=notes_for(options, True),
        choice_word_ids=[option.word_id for option in options],
    )


def build_targeted_questions(target, words, progress, verses):
    built = [
        build_match_question(words, progress, target=target, arabic_to_meaning=True),
        build_match_question(words, progress, target=target, arabic_to_meaning=False),
    ]
    pool = verses[:SPOTLIGHT_POOL_SIZE]
    chosen = random.sample(pool, min(SPOTLIGHT_BLANK_COUNT, len(pool)))
    chosen.sort(key=lambda verse: (verse.tier, verse.order, verse.ayah_number()))
    for verse in chosen:
        built.append(build_spotlight_blank_question(verse, target, words))
    built.append(build_typed_question(words, progress, target=target))
    return built


def targeted_question_count(verses):
    pool = verses[:SPOTLIGHT_POOL_SIZE]
    return 3 + min(SPOTLIGHT_BLANK_COUNT, len(pool))
