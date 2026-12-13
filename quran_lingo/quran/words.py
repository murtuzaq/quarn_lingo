def find_word(words, word_id):
    for word in words:
        if word.word_id == word_id:
            return word
    return None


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
