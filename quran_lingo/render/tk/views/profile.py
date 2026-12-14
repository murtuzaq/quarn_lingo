import tkinter as tk

from quran_lingo.core import actions
from quran_lingo.render.tk import theme


def show_profile_page(r, state):
    screen = r.swap_screen()
    tk.Label(screen, text=state.name, font=(r.ui, 30, "bold"), bg=theme.BACKGROUND).pack(pady=(30, 6))
    stats = f"Mastery {state.mastery_percent:.0f}%   ·   {state.mastered_count} of {state.word_count} words mastered   ·   recognises {state.recognised_percent:.1f}% of the Quran"
    tk.Label(screen, text=stats, font=(r.ui, 14), bg=theme.BACKGROUND, fg=theme.MUTED).pack(pady=(0, 24))
    row = tk.Frame(screen, bg=theme.BACKGROUND)
    row.pack()
    r.add_button(row, "Change name", lambda: r.dispatch(actions.RequestRename()))
    r.add_button(row, "Reset progress", lambda: r.dispatch(actions.RequestReset()))
    r.add_button(row, "Delete player", lambda: r.dispatch(actions.RequestDelete()))


def show_name_entry(r, state):
    screen = r.swap_screen(with_home_button=False)
    tk.Label(screen, text=state.title, font=(r.ui, 26, "bold"), bg=theme.BACKGROUND).pack(pady=(60, 10))
    tk.Label(screen, text="Player name:", font=(r.ui, 14), bg=theme.BACKGROUND, fg=theme.MUTED).pack()
    entry = tk.Entry(screen, font=(r.ui, 20), width=20, justify="center")
    entry.insert(0, state.initial)
    entry.pack(pady=10)
    entry.focus_set()
    entry.select_range(0, "end")
    tk.Label(screen, text=state.error, font=(r.ui, 12, "bold"), bg=theme.BACKGROUND, fg=theme.MISS_COLOR).pack()
    row = tk.Frame(screen, bg=theme.BACKGROUND)
    row.pack(pady=20)
    submit = lambda: r.dispatch(actions.SubmitName(entry.get()))
    r.add_button(row, "OK", submit)
    r.add_button(row, "Cancel", lambda: r.dispatch(actions.CancelName()))
    entry.bind("<Return>", lambda event: submit())


def show_confirm(r, state):
    screen = r.swap_screen(with_home_button=False)
    tk.Label(screen, text=state.title, font=(r.ui, 26, "bold"), bg=theme.BACKGROUND).pack(pady=(80, 10))
    tk.Label(screen, text=state.message, font=(r.ui, 15), bg=theme.BACKGROUND, fg=theme.MUTED, wraplength=700).pack(pady=10)
    row = tk.Frame(screen, bg=theme.BACKGROUND)
    row.pack(pady=20)
    r.add_button(row, "Yes", lambda: r.dispatch(actions.Confirm(True)))
    r.add_button(row, "No", lambda: r.dispatch(actions.Confirm(False)))
