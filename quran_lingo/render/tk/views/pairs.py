import tkinter as tk

from quran_lingo.core import actions
from quran_lingo.render.tk import theme

SELECTED_COLOR = "#cfe0ff"
STATUS_COLORS = {
    "idle": theme.CHOICE_COLOR,
    "selected": SELECTED_COLOR,
    "matched": theme.CORRECT_COLOR,
    "wrong": theme.WRONG_COLOR,
}
TILE_WIDTH_INCHES = 3.0
TILE_HEIGHT_INCHES = 0.7


def key_for(state):
    texts = tuple(tile.text for tile in state.left) + tuple(tile.text for tile in state.right)
    return (state.title, state.number, texts)


def show_view(r, state):
    view = PairsView(r, state)
    r.question_view = view
    view.update(state)


class PairsView:
    def __init__(self, r, state):
        self.r = r
        self.key = key_for(state)
        self.screen = r.swap_screen()
        self.timer_canvas = None
        self.left_buttons = []
        self.right_buttons = []
        self.build(state)

    def build(self, state):
        r = self.r
        screen = self.screen
        header = f"{state.title}  ·  {state.number} / {state.total}"
        tk.Label(screen, text=header, font=(r.ui, 13), bg=theme.BACKGROUND, fg=theme.MUTED).pack(anchor="w")
        row = tk.Frame(screen, bg=theme.BACKGROUND)
        row.pack(side="bottom", pady=10)
        self.continue_button = tk.Button(row, text="Continue", command=lambda: r.dispatch(actions.Continue()), font=(r.ui, 13, "bold"), padx=14, pady=6)
        self.continue_button.pack(side="left", padx=8)
        self.feedback = tk.Label(screen, text="", font=(r.ui, 14, "bold"), bg=theme.BACKGROUND, fg=theme.RIGHT_COLOR)
        self.feedback.pack(side="bottom", pady=6)
        tk.Label(screen, text="Match each word with its meaning", font=(r.ui, 20, "bold"), bg=theme.BACKGROUND, fg="#333333").pack(pady=(24, 4))
        self.points_label = tk.Label(screen, text=" ", font=(r.ui, 22, "bold"), bg=theme.BACKGROUND)
        self.points_label.pack()
        board = tk.Frame(screen, bg=theme.BACKGROUND)
        board.pack(pady=10)
        for position in range(len(state.left)):
            self.left_buttons.append(self.make_tile(board, position, 0, "left", state.left[position], (r.arabic, 26)))
            self.right_buttons.append(self.make_tile(board, position, 1, "right", state.right[position], (r.ui, 16)))

    def make_tile(self, board, position, column, side, tile, font):
        r = self.r
        cell = tk.Frame(board, width=r.inches(TILE_WIDTH_INCHES), height=r.inches(TILE_HEIGHT_INCHES))
        cell.pack_propagate(False)
        cell.grid(row=position, column=column, padx=24, pady=5)
        button = tk.Button(cell, text=tile.text, font=font, pady=0, bg=theme.CHOICE_COLOR, command=lambda: r.dispatch(actions.Pick(side, position)))
        button.pack(fill="both", expand=True)
        return button

    def draw_timer(self, timer):
        return

    def update(self, state):
        self.paint(self.left_buttons, state.left)
        self.paint(self.right_buttons, state.right)
        self.update_points(state)
        self.feedback.configure(text=state.feedback_text)

    def paint(self, buttons, tiles):
        for button, tile in zip(buttons, tiles):
            button.configure(bg=STATUS_COLORS[tile.status])

    def update_points(self, state):
        if state.last_points is None:
            self.points_label.configure(text=" ")
            return
        color = theme.RIGHT_COLOR
        if state.last_points < 0:
            color = theme.MISS_COLOR
        self.points_label.configure(text=f"{state.last_points:+d}", fg=color)
