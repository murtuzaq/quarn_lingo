from dataclasses import dataclass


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
