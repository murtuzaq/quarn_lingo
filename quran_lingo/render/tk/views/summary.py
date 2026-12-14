import tkinter as tk

from quran_lingo.core import actions
from quran_lingo.render.tk import theme


def show_summary(r, state):
    screen = r.swap_screen()
    tk.Label(screen, text="Round complete", font=(r.ui, 28, "bold"), bg=theme.BACKGROUND).pack(pady=(80, 10))
    counts = f"{state.correct} correct   ·   {state.wrong} wrong   ·   {state.skipped} skipped   ·   {state.timed_out} timed out"
    tk.Label(screen, text=counts, font=(r.ui, 20), bg=theme.BACKGROUND).pack()
    closing = f"Stage mastery is now {state.mastery_percent:.0f}%"
    tk.Label(screen, text=closing, font=(r.ui, 16), bg=theme.BACKGROUND, fg=theme.MUTED).pack(pady=10)
    row = tk.Frame(screen, bg=theme.BACKGROUND)
    row.pack(pady=30)
    r.add_button(row, "Play again", lambda: r.dispatch(actions.PlayAgain()))
    r.add_button(row, "Skill tree", lambda: r.dispatch(actions.Home()))
