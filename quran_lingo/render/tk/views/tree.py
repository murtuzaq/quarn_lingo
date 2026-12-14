import tkinter as tk
from tkinter import ttk

from quran_lingo.core import actions
from quran_lingo.render.tk import theme


def show_tree(r, state):
    screen = r.swap_screen(with_home_button=False)
    build_player_bar(r, screen, state)
    build_header(r, screen, state)
    build_tiles(r, screen, state)
    build_game_buttons(r, screen, state)


def build_player_bar(r, screen, state):
    bar = tk.Frame(screen, bg=theme.BACKGROUND)
    bar.pack(fill="x")
    tk.Label(bar, text=f"Player: {state.player_name}", font=(r.ui, 12, "bold"), bg=theme.BACKGROUND, fg=theme.MUTED).pack(side="left")
    r.small_button(bar, "Switch player", lambda: r.dispatch(actions.SwitchPlayer())).pack(side="right", padx=(8, 0))
    r.small_button(bar, "My profile", lambda: r.dispatch(actions.ShowProfilePage())).pack(side="right")


def build_header(r, screen, state):
    tk.Label(screen, text="Stage 1 · The first 24 words", font=(r.ui, 22, "bold"), bg=theme.BACKGROUND).pack(anchor="w")
    summary = f"Stage mastery {state.mastery_percent:.0f}%   ·   {state.mastered_count} of {state.word_count} words mastered"
    tk.Label(screen, text=summary, font=(r.ui, 13), bg=theme.BACKGROUND).pack(anchor="w", pady=(4, 0))
    bar = ttk.Progressbar(screen, maximum=100, value=state.mastery_percent, length=560)
    bar.pack(anchor="w", pady=6)


def build_tiles(r, screen, state):
    grid = tk.Frame(screen, bg=theme.BACKGROUND)
    grid.pack(pady=6)
    for index, tile in enumerate(state.tiles):
        canvas = make_tile(r, grid, tile)
        canvas.grid(row=index // theme.TILE_COLUMNS, column=index % theme.TILE_COLUMNS, padx=6, pady=6)


def make_tile(r, parent, tile):
    width, height = theme.TILE_WIDTH, theme.TILE_HEIGHT
    canvas = tk.Canvas(parent, width=width, height=height, bg=theme.TILE_EMPTY, highlightthickness=1, highlightbackground="#b9b4a3")
    fill_top = height - height * tile.score / 100
    canvas.create_rectangle(0, fill_top, width, height, fill=theme.TILE_FILL, outline="")
    canvas.create_text(width / 2, 38, text=tile.arabic, font=(r.arabic, 26))
    canvas.create_text(width / 2, 76, text=f"{tile.short_meaning}  ·  {tile.score}%", font=(r.ui, 10))
    canvas.configure(cursor="hand2")
    canvas.bind("<Button-1>", lambda event, chosen=tile.word_id: r.dispatch(actions.OpenWord(chosen)))
    return canvas


def build_game_buttons(r, screen, state):
    row = tk.Frame(screen, bg=theme.BACKGROUND)
    row.pack(pady=14)
    for game in state.games:
        r.add_button(row, game.title, lambda chosen=game.game_id: r.dispatch(actions.StartGame(chosen)))
    tk.Label(screen, text=state.legend, font=(r.ui, 11), bg=theme.BACKGROUND, fg=theme.MUTED).pack(pady=(0, 10))
