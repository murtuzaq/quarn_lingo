import tkinter as tk
from tkinter import ttk

from quran_lingo.core import actions
from quran_lingo.render.tk import theme


def show_picker(r, state):
    screen = r.swap_screen(with_home_button=False)
    tk.Label(screen, text="Quran Lingo", font=(r.ui, 30, "bold"), bg=theme.BACKGROUND).pack(pady=(30, 4))
    tk.Label(screen, text="Choose your player", font=(r.ui, 16), bg=theme.BACKGROUND, fg=theme.MUTED).pack(pady=(0, 18))
    holder = tk.Frame(screen, bg=theme.BACKGROUND)
    holder.pack()
    for card in state.profiles:
        build_card(r, holder, card)
    if len(state.profiles) == 0:
        tk.Label(holder, text="No players yet. Add the first one!", font=(r.ui, 13), bg=theme.BACKGROUND, fg=theme.MUTED).pack(pady=10)
    new_row = tk.Frame(screen, bg=theme.BACKGROUND)
    new_row.pack(pady=20)
    r.add_button(new_row, "+ New player", lambda: r.dispatch(actions.NewPlayer()))


def build_card(r, parent, card):
    frame = tk.Frame(parent, bg=theme.CARD_WHITE, highlightthickness=1, highlightbackground=theme.CARD_BORDER, cursor="hand2")
    frame.pack(fill="x", pady=5, ipadx=14, ipady=8)
    rank = tk.Label(frame, text=f"#{card.rank}", font=(r.ui, 20, "bold"), bg=theme.CARD_WHITE, fg="#888", width=4)
    rank.pack(side="left")
    details = tk.Frame(frame, bg=theme.CARD_WHITE)
    details.pack(side="left", fill="x", expand=True)
    title = tk.Label(details, text=card.name, font=(r.ui, 18, "bold"), bg=theme.CARD_WHITE, anchor="w")
    title.pack(fill="x")
    stats = f"Mastery {card.mastery_percent:.0f}%   ·   {card.mastered_count} of {card.word_count} words mastered   ·   recognises {card.recognised_percent:.1f}% of the Quran"
    line = tk.Label(details, text=stats, font=(r.ui, 11), bg=theme.CARD_WHITE, fg=theme.MUTED, anchor="w")
    line.pack(fill="x")
    bar = ttk.Progressbar(details, maximum=100, value=card.mastery_percent, length=420)
    bar.pack(anchor="w", pady=(4, 0))
    for widget in (frame, rank, details, title, line):
        widget.bind("<Button-1>", lambda event, chosen=card.profile_id: r.dispatch(actions.OpenProfile(chosen)))
