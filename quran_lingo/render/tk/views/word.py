import tkinter as tk
from tkinter import ttk

from quran_lingo.core import actions
from quran_lingo.render.tk import theme
from quran_lingo.render.tk.arabic_flow import build_text_flow


def show_word(r, state):
    screen = r.swap_screen()
    build_header(r, screen, state)
    build_verses(r, screen, state)


def build_header(r, screen, state):
    header = tk.Frame(screen, bg=theme.BACKGROUND)
    header.pack(fill="x", pady=(0, 6))
    card = tk.Frame(header, bg=theme.BACKGROUND)
    card.pack(side="left")
    tk.Label(card, text=state.arabic, font=(r.arabic, 64), bg=theme.BACKGROUND).pack(side="left", padx=(0, 24))
    details = tk.Frame(card, bg=theme.BACKGROUND)
    details.pack(side="left")
    tk.Label(details, text=state.meaning, font=(r.ui, 24, "bold"), bg=theme.BACKGROUND, fg="#2a6b2a").pack(anchor="w")
    line = f"{state.translit}  ·  {state.word_type}"
    if state.root:
        line += f"  ·  root {state.root}"
    tk.Label(details, text=line, font=(r.ui, 12), bg=theme.BACKGROUND, fg=theme.MUTED).pack(anchor="w")
    counts = f"{state.frequency} times in the Quran  ·  mastery {state.score}%"
    tk.Label(details, text=counts, font=(r.ui, 12), bg=theme.BACKGROUND, fg=theme.MUTED).pack(anchor="w")
    r.add_button(header, "Practice this word", lambda: r.dispatch(actions.StartPractice(state.word_id)))


def build_verses(r, screen, state):
    holder = tk.Frame(screen, bg=theme.BACKGROUND)
    holder.pack(fill="both", expand=True)
    canvas = tk.Canvas(holder, bg=theme.BACKGROUND, highlightthickness=0)
    scrollbar = ttk.Scrollbar(holder, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=theme.BACKGROUND)
    inner.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
    inner_window = canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(inner_window, width=event.width))
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    r.scroll_canvas = canvas
    for verse in state.verses:
        build_verse_card(r, inner, verse)


def build_verse_card(r, parent, verse):
    card = tk.Frame(parent, bg=theme.CARD_WHITE, highlightthickness=1, highlightbackground=theme.CARD_BORDER)
    card.pack(fill="x", pady=5, padx=(0, 12))
    tk.Label(card, text=verse.title, font=(r.ui, 10, "bold"), bg=theme.CARD_WHITE, fg=theme.TIER_COLORS[verse.tier]).pack(anchor="w", padx=10, pady=(6, 0))
    flow = build_text_flow(card, verse.entries, r.arabic, 24, theme.VERSE_WIDTH, theme.CARD_WHITE)
    flow.pack(anchor="e", padx=10, pady=4)
    tk.Label(card, text=verse.translation, font=(r.ui, 11, "italic"), bg=theme.CARD_WHITE, fg="#444", wraplength=theme.VERSE_WIDTH, justify="left").pack(anchor="w", padx=10, pady=(0, 8))
