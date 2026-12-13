MAX_SHOWN_VERSE_WORDS = 12
MAX_SHOWN_VERSES = 12


def verses_for_word(spotlight, word_id):
    matching = []
    for verse in spotlight:
        if len(verse.words) > MAX_SHOWN_VERSE_WORDS:
            continue
        if verse.contains_word(word_id):
            matching.append(verse)
    matching.sort(key=lambda verse: (verse.tier, verse.order, verse.ayah_number()))
    return matching


def sentences_for_word(sentences, word_id):
    matching = []
    for sentence in sentences:
        if sentence.word_id == word_id:
            matching.append(sentence)
    return matching


def written_word(segments):
    forms = []
    for form, _ in segments:
        forms.append(form)
    return "".join(forms)


def is_highlighted(segments, word_id):
    for _, segment_word_id in segments:
        if segment_word_id == word_id:
            return True
    return False


def highlight_entries(verse_words, word_id):
    entries = []
    for segments in verse_words:
        entries.append((written_word(segments), is_highlighted(segments, word_id)))
    return entries
