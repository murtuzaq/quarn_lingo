import math
import tkinter as tk

from quran_lingo.core import actions
from quran_lingo.render.tk import theme
from quran_lingo.render.tk.arabic_flow import build_text_flow


def key_for(state):
    return (state.title, state.number, state.prompt_arabic, state.prompt_text)


def show_view(r, state):
    view = QuestionView(r, state)
    r.question_view = view
    view.update(state)


def arabic_prompt_size(state):
    if state.input_kind == "typed":
        return 60
    word_count = len(state.prompt_arabic.split())
    if word_count <= 4:
        return 44
    if word_count <= 7:
        return 38
    if word_count <= 10:
        return 32
    return 28


class QuestionView:
    def __init__(self, r, state):
        self.r = r
        self.key = key_for(state)
        self.state = state
        self.wrap_targets = []
        self.flow_container = None
        self.flow_entries = None
        self.flow_size = 0
        self.flow_width = 0
        self.delta_label = None
        self.choice_buttons = []
        self.choice_note_labels = []
        self.choice_delta_labels = []
        self.typed_entry = None
        self.submit_button = None
        self.timer_canvas = None
        self.screen = r.swap_screen()
        self.build(state)

    def build(self, state):
        r = self.r
        screen = self.screen
        header = f"{state.title}  ·  {state.number} / {state.total}"
        tk.Label(screen, text=header, font=(r.ui, 13), bg=theme.BACKGROUND, fg=theme.MUTED).pack(anchor="w")
        screen.bind("<Configure>", self.on_screen_resized)
        if state.timer is not None:
            self.build_timer_bar(screen)
        self.build_action_row(screen, state)
        self.feedback = tk.Label(screen, text="", font=(r.ui, 14, "bold"), bg=theme.BACKGROUND)
        self.feedback.pack(side="bottom", pady=6)
        self.build_prompt(screen, state)
        if state.input_kind == "typed":
            self.build_typed_input(screen)
        else:
            self.build_choice_buttons(screen, state)
        if state.timer is not None:
            self.draw_timer(state.timer)

    def build_timer_bar(self, screen):
        r = self.r
        row = tk.Frame(screen, bg=theme.BACKGROUND)
        row.pack(anchor="w", pady=(2, 0))
        self.timer_canvas = tk.Canvas(row, width=theme.TIMER_BAR_WIDTH, height=theme.TIMER_BAR_HEIGHT, bg=theme.TILE_EMPTY, highlightthickness=0)
        self.timer_canvas.pack(side="left")
        self.timer_bar = self.timer_canvas.create_rectangle(0, 0, theme.TIMER_BAR_WIDTH, theme.TIMER_BAR_HEIGHT, fill=theme.STAGE_COLORS[theme.STAGE_GREEN], outline="")
        self.timer_label = tk.Label(row, text="", font=(r.ui, 12, "bold"), bg=theme.BACKGROUND)
        self.timer_label.pack(side="left", padx=10)

    def draw_timer(self, timer):
        if self.timer_canvas is None:
            return
        stage = timer.stage
        color = theme.STAGE_COLORS[theme.STAGE_RED]
        if stage is not None:
            color = theme.STAGE_COLORS[stage]
        self.timer_canvas.coords(self.timer_bar, 0, 0, theme.TIMER_BAR_WIDTH * timer.fraction, theme.TIMER_BAR_HEIGHT)
        self.timer_canvas.itemconfigure(self.timer_bar, fill=color)
        text = f"{math.ceil(timer.remaining_seconds)}s"
        if timer.double_points is True:
            text += "   x2 points"
        self.timer_label.configure(text=text, fg="#333333")

    def build_prompt(self, screen, state):
        r = self.r
        if state.prompt_entries is not None:
            self.build_flow_prompt(screen, state)
            self.add_wrapped(screen, state.prompt_text, (r.ui, 14), "#333", (0, 6), theme.TEXT_MARGIN_INCHES)
        elif state.prompt_arabic != "":
            self.build_prompt_row(screen, state.prompt_arabic, (r.arabic, arabic_prompt_size(state)), (12, 2), "#000000")
            self.add_wrapped(screen, state.prompt_text, (r.ui, 14), "#333", (0, 6), theme.TEXT_MARGIN_INCHES)
        else:
            self.build_prompt_row(screen, state.prompt_text, (r.ui, 30, "bold"), (40, 10), "#333333")
        if state.translation != "":
            self.add_wrapped(screen, state.translation, (r.ui, 15, "italic"), "#2a6b2a", (0, 8), theme.TEXT_MARGIN_INCHES)

    def add_wrapped(self, screen, text, font, color, pad, margin):
        label = tk.Label(screen, text=text, font=font, bg=theme.BACKGROUND, fg=color, wraplength=860)
        label.pack(pady=pad)
        self.wrap_targets.append((label, margin))

    def build_flow_prompt(self, screen, state):
        r = self.r
        row = tk.Frame(screen, bg=theme.BACKGROUND)
        row.pack(pady=(12, 2))
        self.delta_label = tk.Label(row, text="", width=theme.DELTA_WIDTH, font=(r.ui, 26, "bold"), bg=theme.BACKGROUND)
        self.delta_label.pack(side="left")
        self.flow_container = tk.Frame(row, bg=theme.BACKGROUND)
        self.flow_container.pack(side="left")
        tk.Label(row, text="", width=theme.DELTA_WIDTH, bg=theme.BACKGROUND).pack(side="left")
        self.flow_entries = state.prompt_entries
        self.flow_size = arabic_prompt_size(state)
        self.flow_width = 0
        self.refill_flow(r.root.winfo_width() - r.inches(theme.PROMPT_MARGIN_INCHES) - 48)

    def build_prompt_row(self, screen, text, font, pad, color):
        r = self.r
        row = tk.Frame(screen, bg=theme.BACKGROUND)
        row.pack(pady=pad)
        self.delta_label = tk.Label(row, text="", width=theme.DELTA_WIDTH, font=(r.ui, 26, "bold"), bg=theme.BACKGROUND)
        self.delta_label.pack(side="left")
        main = tk.Label(row, text=text, font=font, bg=theme.BACKGROUND, fg=color, wraplength=800, justify="center")
        main.pack(side="left")
        self.wrap_targets.append((main, theme.PROMPT_MARGIN_INCHES))
        tk.Label(row, text="", width=theme.DELTA_WIDTH, bg=theme.BACKGROUND).pack(side="left")

    def refill_flow(self, width):
        r = self.r
        width = max(r.inches(theme.MIN_WRAP_INCHES), width)
        if abs(width - self.flow_width) < theme.FLOW_REFLOW_THRESHOLD:
            return
        self.flow_width = width
        for child in self.flow_container.winfo_children():
            child.destroy()
        flow = build_text_flow(self.flow_container, self.flow_entries, r.arabic, self.flow_size, width, theme.BACKGROUND)
        flow.pack()

    def on_screen_resized(self, event):
        r = self.r
        for label, margin in self.wrap_targets:
            label.configure(wraplength=max(r.inches(theme.MIN_WRAP_INCHES), event.width - r.inches(margin)))
        if self.flow_container is not None:
            self.refill_flow(event.width - r.inches(theme.PROMPT_MARGIN_INCHES))

    def build_choice_buttons(self, screen, state):
        r = self.r
        holder = tk.Frame(screen, bg=theme.BACKGROUND)
        holder.pack(pady=10)
        arabic_choices = state.choice_is_arabic
        choice_font = (r.arabic, 24) if arabic_choices else (r.ui, 18)
        choice_height = theme.ARABIC_CHOICE_HEIGHT_INCHES if arabic_choices else theme.ENGLISH_CHOICE_HEIGHT_INCHES
        note_font = (r.ui, 14, "bold") if arabic_choices else (r.arabic, 20)
        for index, choice in enumerate(state.choices):
            cell = tk.Frame(holder, bg=theme.BACKGROUND)
            cell.grid(row=index // 2, column=index % 2, padx=8, pady=2)
            sizer = tk.Frame(cell, width=r.inches(theme.CHOICE_WIDTH_INCHES), height=r.inches(choice_height))
            sizer.pack_propagate(False)
            sizer.pack()
            button = tk.Button(sizer, text=choice.text, font=choice_font, pady=0, bg=theme.CHOICE_COLOR, command=lambda chosen=index: r.dispatch(actions.Choose(chosen)))
            button.pack(fill="both", expand=True)
            note_row = tk.Frame(cell, bg=theme.BACKGROUND)
            note_row.pack()
            note = tk.Label(note_row, text=" ", font=note_font, bg=theme.BACKGROUND, fg=theme.MISS_COLOR, height=1)
            note.pack(side="left")
            note_delta = tk.Label(note_row, text="", font=(r.ui, 16, "bold"), bg=theme.BACKGROUND, fg=theme.MISS_COLOR)
            note_delta.pack(side="left", padx=6)
            self.choice_buttons.append(button)
            self.choice_note_labels.append(note)
            self.choice_delta_labels.append(note_delta)

    def build_typed_input(self, screen):
        r = self.r
        self.typed_entry = tk.Entry(screen, font=(r.ui, 24), width=24, justify="center")
        self.typed_entry.pack(pady=10)
        self.typed_entry.focus_set()
        self.typed_entry.bind("<Return>", self.on_enter_key)

    def build_action_row(self, screen, state):
        r = self.r
        row = tk.Frame(screen, bg=theme.BACKGROUND)
        row.pack(side="bottom", pady=10)
        if state.input_kind == "typed":
            self.submit_button = tk.Button(row, text="Check", command=self.on_check, font=(r.ui, 14, "bold"), padx=14, pady=6, bg=theme.BUTTON_BLUE, fg="white", relief="flat")
            self.submit_button.pack(side="left", padx=8)
        self.continue_button = tk.Button(row, text="Continue", command=lambda: r.dispatch(actions.Continue()), font=(r.ui, 13, "bold"), padx=14, pady=6)
        self.continue_button.pack(side="left", padx=8)

    def on_check(self):
        self.r.dispatch(actions.SubmitText(self.typed_entry.get()))

    def on_enter_key(self, event):
        if self.state.answered is True:
            self.r.dispatch(actions.Continue())
            return
        self.on_check()

    def update(self, state):
        self.state = state
        self.update_prompt(state)
        self.update_delta(state)
        self.update_choices(state)
        self.update_feedback(state)
        self.update_input(state)
        if state.timer is not None:
            self.draw_timer(state.timer)

    def update_prompt(self, state):
        if self.flow_container is None:
            return
        if state.prompt_entries == self.flow_entries:
            return
        self.flow_entries = state.prompt_entries
        self.flow_width = 0
        self.refill_flow(self.screen.winfo_width() - self.r.inches(theme.PROMPT_MARGIN_INCHES))

    def update_delta(self, state):
        if state.target_points is None:
            return
        color = theme.RIGHT_COLOR
        if state.target_points < 0:
            color = theme.MISS_COLOR
        self.delta_label.configure(text=f"{state.target_points:+d}", fg=color)

    def update_choices(self, state):
        for index, choice in enumerate(state.choices):
            if choice.mark == "correct":
                self.choice_buttons[index].configure(bg=theme.CORRECT_COLOR)
                self.choice_note_labels[index].configure(text=choice.note or " ", fg=theme.RIGHT_COLOR)
            if choice.mark == "wrong":
                self.choice_buttons[index].configure(bg=theme.WRONG_COLOR)
                self.choice_note_labels[index].configure(text=choice.note or " ", fg=theme.MISS_COLOR)
                if choice.points is not None:
                    self.choice_delta_labels[index].configure(text=f"{choice.points:+d}")

    def update_feedback(self, state):
        color = theme.MISS_COLOR
        if state.feedback_good is True:
            color = theme.RIGHT_COLOR
        self.feedback.configure(text=state.feedback_text, fg=color)

    def update_input(self, state):
        if state.answered is False:
            return
        if self.typed_entry is None:
            return
        self.submit_button.configure(state="disabled")
        self.typed_entry.configure(state="disabled")
        self.continue_button.focus_set()
