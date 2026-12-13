MAX_SHOWN_VERSE_WORDS = 12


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
