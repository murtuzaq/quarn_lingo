import tkinter as tk
import tkinter.font as tkfont

HIGHLIGHT_COLOR = "#ffe58a"
WORD_PADDING = 6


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


def split_into_lines(entries, font, max_width):
    lines = [[]]
    used = 0
    for text, highlighted in entries:
        needed = font.measure(text) + 2 * WORD_PADDING + 6
        if used + needed > max_width and len(lines[-1]) > 0:
            lines.append([])
            used = 0
        lines[-1].append((text, highlighted))
        used += needed
    return lines


def build_text_flow(parent, entries, family, size, max_width, background):
    font = tkfont.Font(family=family, size=size)
    frame = tk.Frame(parent, bg=background)
    for line in split_into_lines(entries, font, max_width):
        row = tk.Frame(frame, bg=background)
        row.pack(anchor="e")
        for text, highlighted in line:
            fill = HIGHLIGHT_COLOR if highlighted else background
            tk.Label(row, text=text, font=font, bg=fill).pack(side="right", padx=WORD_PADDING // 2)
    return frame


def build_arabic_flow(parent, verse_words, word_id, family, size, max_width, background):
    entries = []
    for segments in verse_words:
        entries.append((written_word(segments), is_highlighted(segments, word_id)))
    return build_text_flow(parent, entries, family, size, max_width, background)
