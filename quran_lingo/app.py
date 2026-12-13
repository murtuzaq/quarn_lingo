import math
import time
import tkinter as tk
from tkinter import messagebox, ttk

from quran_lingo import fonts, questions, scoring, timing
from quran_lingo.arabic_flow import build_arabic_flow, build_text_flow
from quran_lingo.quran import statistics
from quran_lingo.quran.repository import load_sentences, load_spotlight, load_words
from quran_lingo.quran.verses import verses_for_word
from quran_lingo.quran.words import find_word
from quran_lingo.progress import Progress
from quran_lingo.typed_answer import is_typed_answer_correct

QUESTIONS_PER_ROUND = 10
VERSE_WIDTH = 820
DELTA_WIDTH = 5
RIGHT_COLOR = "#2a7a2a"
MISS_COLOR = "#b03030"
STAGE_COLORS = {timing.GREEN: "#4caf50", timing.YELLOW: "#f2c230", timing.RED: "#d9534f"}
TIMER_BAR_WIDTH = 420
TIMER_BAR_HEIGHT = 16
TIMER_TICK_MS = 100
CHOICE_WIDTH_INCHES = 3.4
ARABIC_CHOICE_HEIGHT_INCHES = 0.8
ENGLISH_CHOICE_HEIGHT_INCHES = 0.55
PROMPT_MARGIN_INCHES = 2.6
TEXT_MARGIN_INCHES = 1.2
MIN_WRAP_INCHES = 4
FLOW_REFLOW_THRESHOLD = 30
MIN_WINDOW_WIDTH_INCHES = 8
MIN_WINDOW_HEIGHT_INCHES = 6.5
WINDOW_SCREEN_FRACTION = 0.85
MAX_VERSES_SHOWN = 12
TIER_COLORS = {1: "#2a6b2a", 2: "#2a4f9c", 3: "#8a4a1c", 4: "#666666"}
TILE_COLUMNS = 6
TILE_WIDTH = 150
TILE_HEIGHT = 90
BACKGROUND = "#f7f4ec"
TILE_EMPTY = "#e3dfd2"
TILE_FILL = "#7fcf6b"
CORRECT_COLOR = "#a8e6a1"
WRONG_COLOR = "#f4a6a6"
CHOICE_COLOR = "#ffffff"


class App:
    def __init__(self):
        fonts.register_arabic_font()
        self.root = tk.Tk()
        self.root.title("Quran Lingo")
        self.root.configure(bg=BACKGROUND)
        self.root.geometry(self.default_geometry())
        self.root.minsize(self.inches(MIN_WINDOW_WIDTH_INCHES), self.inches(MIN_WINDOW_HEIGHT_INCHES))
        self.arabic = fonts.resolve_arabic_family()
        self.ui = fonts.UI_FAMILY
        self.words = load_words()
        self.sentences = load_sentences()
        self.spotlight = load_spotlight()
        self.scroll_canvas = None
        self.round_exit = None
        self.clock = time.monotonic
        self.timer_job = None
        self.timer_plan = None
        self.timer_started_at = 0.0
        self.wrap_targets = []
        self.flow_container = None
        self.flow_entries = None
        self.flow_size = 0
        self.flow_width = 0
        self.progress = Progress()
        self.screen = None
        self.root.bind("<Escape>", self.on_escape)
        self.root.bind_all("<MouseWheel>", self.on_mouse_wheel)
        self.show_home()

    def run(self):
        self.root.mainloop()
        self.progress.close()

    def on_escape(self, event):
        self.show_home()

    def on_mouse_wheel(self, event):
        if self.scroll_canvas is None:
            return
        self.scroll_canvas.yview_scroll(int(-event.delta / 120), "units")

    def default_geometry(self):
        width = int(self.root.winfo_screenwidth() * WINDOW_SCREEN_FRACTION)
        height = int(self.root.winfo_screenheight() * WINDOW_SCREEN_FRACTION)
        return f"{width}x{height}+20+20"

    def inches(self, amount):
        return int(self.root.winfo_fpixels(f"{amount}i"))

    def on_screen_resized(self, event):
        for label, margin in self.wrap_targets:
            label.configure(wraplength=max(self.inches(MIN_WRAP_INCHES), event.width - self.inches(margin)))
        if self.flow_container is not None:
            self.refill_flow(event.width - self.inches(PROMPT_MARGIN_INCHES))

    def refill_flow(self, width):
        width = max(self.inches(MIN_WRAP_INCHES), width)
        if abs(width - self.flow_width) < FLOW_REFLOW_THRESHOLD:
            return
        self.flow_width = width
        for child in self.flow_container.winfo_children():
            child.destroy()
        flow = build_text_flow(self.flow_container, self.flow_entries, self.arabic, self.flow_size, width, BACKGROUND)
        flow.pack()

    def swap_screen(self, with_home_button=True):
        self.stop_timer()
        self.scroll_canvas = None
        if self.screen is not None:
            self.screen.destroy()
        self.screen = tk.Frame(self.root, bg=BACKGROUND)
        self.screen.pack(fill="both", expand=True, padx=24, pady=16)
        if with_home_button is True:
            self.add_home_button(self.screen)
        return self.screen

    def add_home_button(self, screen):
        bar = tk.Frame(screen, bg=BACKGROUND)
        bar.pack(fill="x")
        home = tk.Button(bar, text="⌂  Home", command=self.show_home, font=(self.ui, 12, "bold"), padx=12, pady=4, bg="#e3dfd2", relief="flat")
        home.pack(side="right")

    def stage_percent(self):
        total = 0
        for word in self.words:
            total += self.progress.get_score(word.word_id)
        return total / len(self.words)

    def coverage_percent(self):
        scores = {}
        for word in self.words:
            scores[word.word_id] = self.progress.get_score(word.word_id)
        percent = statistics.recognised_percent(self.words, scores)
        return percent

    def mastered_count(self):
        count = 0
        for word in self.words:
            if self.progress.get_score(word.word_id) >= 100:
                count += 1
        return count

    def show_home(self):
        screen = self.swap_screen(with_home_button=False)
        self.build_home_header(screen)
        self.build_skill_tree(screen)
        self.build_home_buttons(screen)

    def build_home_header(self, screen):
        percent = self.stage_percent()
        coverage = self.coverage_percent()
        tk.Label(screen, text="Stage 1 · The first 24 words", font=(self.ui, 22, "bold"), bg=BACKGROUND).pack(anchor="w")
        summary = f"Stage mastery {percent:.0f}%   ·   {self.mastered_count()} of {len(self.words)} words mastered"
        tk.Label(screen, text=summary, font=(self.ui, 13), bg=BACKGROUND).pack(anchor="w", pady=(4, 0))
        bar = ttk.Progressbar(screen, maximum=100, value=percent, length=560)
        bar.pack(anchor="w", pady=6)
        tk.Label(screen, text="Click any word to study it and practise it in the most-read parts of the Quran.", font=(self.ui, 11, "italic"), bg=BACKGROUND, fg="#2a6b2a").pack(anchor="w")
        coverage_text = f"These words are {self.stage_share():.1f}% of the Quran. You currently recognise {coverage:.1f}% of its words."
        tk.Label(screen, text=coverage_text, font=(self.ui, 11), bg=BACKGROUND, fg="#555").pack(anchor="w", pady=(0, 10))

    def stage_share(self):
        percent = statistics.share_of_quran_percent(self.words)
        return percent

    def build_skill_tree(self, screen):
        grid = tk.Frame(screen, bg=BACKGROUND)
        grid.pack(pady=6)
        for index, word in enumerate(self.words):
            tile = self.make_tile(grid, word)
            tile.grid(row=index // TILE_COLUMNS, column=index % TILE_COLUMNS, padx=6, pady=6)

    def make_tile(self, parent, word):
        score = self.progress.get_score(word.word_id)
        canvas = tk.Canvas(parent, width=TILE_WIDTH, height=TILE_HEIGHT, bg=TILE_EMPTY, highlightthickness=1, highlightbackground="#b9b4a3")
        fill_top = TILE_HEIGHT - TILE_HEIGHT * score / 100
        canvas.create_rectangle(0, fill_top, TILE_WIDTH, TILE_HEIGHT, fill=TILE_FILL, outline="")
        canvas.create_text(TILE_WIDTH / 2, 38, text=word.arabic, font=(self.arabic, 26))
        canvas.create_text(TILE_WIDTH / 2, 76, text=f"{word.meaning.split(';')[0]}  ·  {score}%", font=(self.ui, 10))
        canvas.configure(cursor="hand2")
        canvas.bind("<Button-1>", lambda event, chosen=word: self.show_word(chosen))
        return canvas

    def build_home_buttons(self, screen):
        row = tk.Frame(screen, bg=BACKGROUND)
        row.pack(pady=14)
        self.add_button(row, "Match the meaning", self.start_match_round)
        self.add_button(row, "Fill in the blank", self.start_blank_round)
        self.add_button(row, "Type the meaning", self.start_typed_round)
        legend = f"Multiple choice: +{scoring.CHOICE_RIGHT}% right, -{scoring.CHOICE_WRONG}% wrong     Type the meaning: +{scoring.TYPED_RIGHT}% right, -{scoring.TYPED_WRONG}% wrong     Continue without answering: no change"
        tk.Label(screen, text=legend, font=(self.ui, 11), bg=BACKGROUND, fg="#555").pack(pady=(0, 10))
        reset = tk.Button(screen, text="Reset progress", command=self.confirm_reset, font=(self.ui, 10))
        reset.pack(anchor="e")

    def add_button(self, parent, text, command):
        button = tk.Button(parent, text=text, command=command, font=(self.ui, 14, "bold"), padx=16, pady=10, bg="#4f8cff", fg="white", activebackground="#3b73d9", activeforeground="white", relief="flat")
        button.pack(side="left", padx=10)

    def confirm_reset(self):
        if messagebox.askyesno("Reset progress", "Erase all mastery scores?"):
            self.progress.reset()
            self.show_home()

    def show_word(self, word):
        screen = self.swap_screen()
        self.build_word_header(screen, word)
        self.build_word_verses(screen, word)

    def build_word_header(self, screen, word):
        header = tk.Frame(screen, bg=BACKGROUND)
        header.pack(fill="x", pady=(0, 6))
        card = tk.Frame(header, bg=BACKGROUND)
        card.pack(side="left")
        tk.Label(card, text=word.arabic, font=(self.arabic, 64), bg=BACKGROUND).pack(side="left", padx=(0, 24))
        details = tk.Frame(card, bg=BACKGROUND)
        details.pack(side="left")
        tk.Label(details, text=word.meaning, font=(self.ui, 24, "bold"), bg=BACKGROUND, fg="#2a6b2a").pack(anchor="w")
        tk.Label(details, text=f"{word.translit}  ·  {word.word_type}" + (f"  ·  root {word.root}" if word.root else ""), font=(self.ui, 12), bg=BACKGROUND, fg="#555").pack(anchor="w")
        tk.Label(details, text=f"{word.frequency} times in the Quran  ·  mastery {self.progress.get_score(word.word_id)}%", font=(self.ui, 12), bg=BACKGROUND, fg="#555").pack(anchor="w")
        self.add_button(header, "Practice this word", lambda: self.start_targeted_round(word))

    def build_word_verses(self, screen, word):
        verses = verses_for_word(self.spotlight, word.word_id)
        shown = verses[:MAX_VERSES_SHOWN]
        holder = tk.Frame(screen, bg=BACKGROUND)
        holder.pack(fill="both", expand=True)
        canvas = tk.Canvas(holder, bg=BACKGROUND, highlightthickness=0)
        scrollbar = ttk.Scrollbar(holder, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=BACKGROUND)
        inner.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
        inner_window = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(inner_window, width=event.width))
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.scroll_canvas = canvas
        for verse in shown:
            self.build_verse_card(inner, verse, word)

    def build_verse_card(self, parent, verse, word):
        card = tk.Frame(parent, bg="#ffffff", highlightthickness=1, highlightbackground="#d8d3c4")
        card.pack(fill="x", pady=5, padx=(0, 12))
        title = verse.title()
        tk.Label(card, text=title, font=(self.ui, 10, "bold"), bg="#ffffff", fg=TIER_COLORS[verse.tier]).pack(anchor="w", padx=10, pady=(6, 0))
        flow = build_arabic_flow(card, verse.words, word.word_id, self.arabic, 24, VERSE_WIDTH, "#ffffff")
        flow.pack(anchor="e", padx=10, pady=4)
        tk.Label(card, text=verse.translation, font=(self.ui, 11, "italic"), bg="#ffffff", fg="#444", wraplength=VERSE_WIDTH, justify="left").pack(anchor="w", padx=10, pady=(0, 8))

    def start_targeted_round(self, word):
        verses = verses_for_word(self.spotlight, word.word_id)

        def builder():
            queue = questions.build_targeted_questions(word, self.words, self.progress, verses)
            return lambda: queue.pop(0)

        total = questions.targeted_question_count(verses)
        self.start_round(builder, f"Practising {word.translit}", total, ("Back to word", lambda: self.show_word(word)), scored=False)

    def start_match_round(self):
        self.start_round(self.match_factory, "Match the meaning", QUESTIONS_PER_ROUND)

    def start_blank_round(self):
        self.start_round(self.blank_factory, "Fill in the blank", QUESTIONS_PER_ROUND)

    def start_typed_round(self):
        self.start_round(self.typed_factory, "Type the meaning", QUESTIONS_PER_ROUND)

    def typed_factory(self):
        return lambda: questions.build_typed_question(self.words, self.progress)

    def match_factory(self):
        return lambda: questions.build_match_question(self.words, self.progress)

    def blank_factory(self):
        return lambda: questions.build_blank_question(self.words, self.sentences, self.progress)

    def start_round(self, factory_builder, title, total, exit_action=None, scored=True):
        self.round_scored = scored
        self.round_builder = factory_builder
        self.round_factory = factory_builder()
        self.round_title = title
        self.round_total = total
        self.round_exit = exit_action
        self.round_number = 0
        self.round_correct = 0
        self.round_wrong = 0
        self.round_skipped = 0
        self.round_timed_out = 0
        self.next_question()

    def restart_round(self):
        self.start_round(self.round_builder, self.round_title, self.round_total, self.round_exit, self.round_scored)

    def next_question(self):
        if self.round_number == self.round_total:
            if self.round_scored is False:
                self.round_exit[1]()
                return
            self.show_round_summary()
            return
        self.round_number += 1
        self.question = self.round_factory()
        self.answered = False
        self.render_question()

    def render_question(self):
        screen = self.swap_screen()
        question = self.question
        header = f"{self.round_title}  ·  {self.round_number} / {self.round_total}"
        tk.Label(screen, text=header, font=(self.ui, 13), bg=BACKGROUND, fg="#555").pack(anchor="w")
        self.wrap_targets = []
        self.flow_container = None
        screen.bind("<Configure>", self.on_screen_resized)
        self.timer_plan = None
        if self.round_scored is True:
            self.build_timer_bar(screen)
        self.choice_buttons = []
        self.typed_entry = None
        self.build_action_row(screen)
        self.feedback = tk.Label(screen, text="", font=(self.ui, 14, "bold"), bg=BACKGROUND)
        self.feedback.pack(side="bottom", pady=6)
        self.build_prompt(screen, question)
        if question.kind == scoring.KIND_TYPED:
            self.build_typed_input(screen)
        else:
            self.build_choice_buttons(screen)
        if self.round_scored is True:
            self.start_timer()

    def build_timer_bar(self, screen):
        row = tk.Frame(screen, bg=BACKGROUND)
        row.pack(anchor="w", pady=(2, 0))
        self.timer_canvas = tk.Canvas(row, width=TIMER_BAR_WIDTH, height=TIMER_BAR_HEIGHT, bg="#e3dfd2", highlightthickness=0)
        self.timer_canvas.pack(side="left")
        self.timer_bar = self.timer_canvas.create_rectangle(0, 0, TIMER_BAR_WIDTH, TIMER_BAR_HEIGHT, fill=STAGE_COLORS[timing.GREEN], outline="")
        self.timer_label = tk.Label(row, text="", font=(self.ui, 12, "bold"), bg=BACKGROUND)
        self.timer_label.pack(side="left", padx=10)

    def start_timer(self):
        self.timer_plan = timing.plan_for(self.question)
        self.timer_started_at = self.clock()
        self.timer_tick()

    def timer_elapsed(self):
        return self.clock() - self.timer_started_at

    def timer_tick(self):
        stage = timing.stage_at(self.timer_plan, self.timer_elapsed())
        if stage is None:
            self.timer_job = None
            self.on_timeout()
            return
        self.draw_timer(stage)
        self.timer_job = self.root.after(TIMER_TICK_MS, self.timer_tick)

    def draw_timer(self, stage):
        total = self.timer_plan.total_seconds()
        remaining = max(0.0, total - self.timer_elapsed())
        self.timer_canvas.coords(self.timer_bar, 0, 0, TIMER_BAR_WIDTH * remaining / total, TIMER_BAR_HEIGHT)
        self.timer_canvas.itemconfigure(self.timer_bar, fill=STAGE_COLORS[stage])
        text = f"{math.ceil(remaining)}s"
        if stage == timing.GREEN:
            text += "   x2 points"
        self.timer_label.configure(text=text, fg="#333333")

    def stop_timer(self):
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
        if self.timer_plan is None:
            return None
        return timing.stage_at(self.timer_plan, self.timer_elapsed())

    def on_timeout(self):
        if self.answered is True:
            return
        self.round_timed_out += 1
        self.timer_canvas.coords(self.timer_bar, 0, 0, 0, TIMER_BAR_HEIGHT)
        self.timer_label.configure(text="0s", fg="#333333")
        penalty = scoring.points_if_wrong(self.question.kind)
        if self.round_scored is True:
            self.progress.apply_points(self.question.word_id, -penalty)
        self.show_delta(f"-{penalty}", MISS_COLOR)
        self.reveal_answer(show_note=True)
        meaning = self.word_by_id(self.question.word_id).meaning
        self.feedback.configure(text=f"Time's up.  Answer: {meaning}", fg=MISS_COLOR)
        self.finish_question()

    def arabic_prompt_size(self, question):
        if question.kind == scoring.KIND_TYPED:
            return 60
        word_count = len(question.prompt_arabic.split())
        if word_count <= 4:
            return 44
        if word_count <= 7:
            return 38
        if word_count <= 10:
            return 32
        return 28

    def build_flow_prompt(self, screen, question):
        row = tk.Frame(screen, bg=BACKGROUND)
        row.pack(pady=(12, 2))
        self.delta_label = tk.Label(row, text="", width=DELTA_WIDTH, font=(self.ui, 26, "bold"), bg=BACKGROUND)
        self.delta_label.pack(side="left")
        self.flow_container = tk.Frame(row, bg=BACKGROUND)
        self.flow_container.pack(side="left")
        tk.Label(row, text="", width=DELTA_WIDTH, bg=BACKGROUND).pack(side="left")
        self.flow_entries = question.prompt_entries
        self.flow_size = self.arabic_prompt_size(question)
        self.flow_width = 0
        self.refill_flow(self.root.winfo_width() - self.inches(PROMPT_MARGIN_INCHES) - 48)

    def build_prompt(self, screen, question):
        if question.prompt_entries is not None:
            self.build_flow_prompt(screen, question)
            small = tk.Label(screen, text=question.prompt_text, font=(self.ui, 14), bg=BACKGROUND, fg="#333", wraplength=900)
            small.pack(pady=(0, 6))
            self.wrap_targets.append((small, TEXT_MARGIN_INCHES))
        elif question.prompt_arabic != "":
            self.build_prompt_row(screen, question.prompt_arabic, (self.arabic, self.arabic_prompt_size(question)), (12, 2), "#000000")
            small = tk.Label(screen, text=question.prompt_text, font=(self.ui, 14), bg=BACKGROUND, fg="#333", wraplength=900)
            small.pack(pady=(0, 6))
            self.wrap_targets.append((small, TEXT_MARGIN_INCHES))
        else:
            self.build_prompt_row(screen, question.prompt_text, (self.ui, 30, "bold"), (40, 10), "#333333")
        if question.translation != "":
            translation = tk.Label(screen, text=question.translation, font=(self.ui, 15, "italic"), bg=BACKGROUND, fg="#2a6b2a", wraplength=860)
            translation.pack(pady=(0, 8))
            self.wrap_targets.append((translation, TEXT_MARGIN_INCHES))

    def build_prompt_row(self, screen, text, font, pad, color):
        row = tk.Frame(screen, bg=BACKGROUND)
        row.pack(pady=pad)
        self.delta_label = tk.Label(row, text="", width=DELTA_WIDTH, font=(self.ui, 26, "bold"), bg=BACKGROUND)
        self.delta_label.pack(side="left")
        main = tk.Label(row, text=text, font=font, bg=BACKGROUND, fg=color, wraplength=800, justify="center")
        main.pack(side="left")
        self.wrap_targets.append((main, PROMPT_MARGIN_INCHES))
        tk.Label(row, text="", width=DELTA_WIDTH, bg=BACKGROUND).pack(side="left")

    def show_delta(self, text, color):
        if self.round_scored is False:
            return
        self.delta_label.configure(text=text, fg=color)

    def build_choice_buttons(self, screen):
        holder = tk.Frame(screen, bg=BACKGROUND)
        holder.pack(pady=10)
        choice_font = (self.arabic, 24) if self.question.choice_is_arabic else (self.ui, 18)
        choice_height = ARABIC_CHOICE_HEIGHT_INCHES if self.question.choice_is_arabic else ENGLISH_CHOICE_HEIGHT_INCHES
        self.choice_note_labels = []
        self.choice_delta_labels = []
        for index, text in enumerate(self.question.choices):
            cell = tk.Frame(holder, bg=BACKGROUND)
            cell.grid(row=index // 2, column=index % 2, padx=8, pady=2)
            sizer = tk.Frame(cell, width=self.inches(CHOICE_WIDTH_INCHES), height=self.inches(choice_height))
            sizer.pack_propagate(False)
            sizer.pack()
            button = tk.Button(sizer, text=text, font=choice_font, pady=0, bg=CHOICE_COLOR, command=lambda chosen=index: self.on_choice(chosen))
            button.pack(fill="both", expand=True)
            note_row = tk.Frame(cell, bg=BACKGROUND)
            note_row.pack()
            note = tk.Label(note_row, text=" ", font=self.note_font(), bg=BACKGROUND, fg=MISS_COLOR, height=1)
            note.pack(side="left")
            note_delta = tk.Label(note_row, text="", font=(self.ui, 16, "bold"), bg=BACKGROUND, fg=MISS_COLOR)
            note_delta.pack(side="left", padx=6)
            self.choice_buttons.append(button)
            self.choice_note_labels.append(note)
            self.choice_delta_labels.append(note_delta)

    def note_font(self):
        if self.question.choice_is_arabic is True:
            return (self.ui, 14, "bold")
        return (self.arabic, 20)

    def show_wrong_choice_note(self, chosen):
        notes = self.question.choice_notes
        if notes is None:
            return
        self.choice_note_labels[chosen].configure(text=notes[chosen])

    def build_typed_input(self, screen):
        self.typed_entry = tk.Entry(screen, font=(self.ui, 24), width=24, justify="center")
        self.typed_entry.pack(pady=10)
        self.typed_entry.focus_set()
        self.typed_entry.bind("<Return>", self.on_enter_key)

    def build_action_row(self, screen):
        row = tk.Frame(screen, bg=BACKGROUND)
        row.pack(side="bottom", pady=10)
        if self.question.kind == scoring.KIND_TYPED:
            self.submit_button = tk.Button(row, text="Check", command=self.on_submit_typed, font=(self.ui, 14, "bold"), padx=14, pady=6, bg="#4f8cff", fg="white", relief="flat")
            self.submit_button.pack(side="left", padx=8)
        self.continue_button = tk.Button(row, text="Continue", command=self.on_continue, font=(self.ui, 13, "bold"), padx=14, pady=6)
        self.continue_button.pack(side="left", padx=8)

    def on_continue(self):
        if self.answered is True:
            self.next_question()
            return
        self.on_skip()

    def on_enter_key(self, event):
        if self.answered is True:
            self.next_question()
            return
        self.on_submit_typed()

    def reveal_answer(self, show_note):
        if self.question.revealed_entries is not None and self.flow_container is not None:
            self.flow_entries = self.question.revealed_entries
            self.flow_width = 0
            self.refill_flow(self.screen.winfo_width() - self.inches(PROMPT_MARGIN_INCHES))
        if self.question.kind == scoring.KIND_TYPED:
            return
        correct = self.question.answer_index
        self.choice_buttons[correct].configure(bg=CORRECT_COLOR)
        if show_note is True and self.question.choice_notes is not None:
            self.choice_note_labels[correct].configure(text=self.question.choice_notes[correct], fg=RIGHT_COLOR)

    def finish_question(self):
        self.answered = True
        self.continue_button.configure(state="normal")
        if self.typed_entry is not None:
            self.submit_button.configure(state="disabled")
            self.typed_entry.configure(state="disabled")
            self.continue_button.focus_set()

    def apply_result(self, is_correct, multiplier):
        kind = self.question.kind
        if self.round_scored is False:
            if is_correct is True:
                self.round_correct += 1
            else:
                self.round_wrong += 1
            return self.progress.get_score(self.question.word_id)
        if is_correct is True:
            self.round_correct += 1
            return self.progress.apply_points(self.question.word_id, scoring.points_if_right(kind) * multiplier)
        self.round_wrong += 1
        return self.progress.apply_points(self.question.word_id, -scoring.points_if_wrong(kind))

    def on_choice(self, chosen):
        if self.answered is True:
            return
        multiplier = timing.multiplier_for(self.stop_timer())
        correct_index = self.question.answer_index
        is_correct = chosen == correct_index
        self.apply_result(is_correct, multiplier)
        self.reveal_answer(show_note=not is_correct)
        if is_correct is True:
            self.show_delta(f"+{scoring.points_if_right(self.question.kind) * multiplier}", RIGHT_COLOR)
        else:
            self.choice_buttons[chosen].configure(bg=WRONG_COLOR)
            self.show_wrong_choice_note(chosen)
            self.penalise_chosen_word(chosen)
            penalty = scoring.points_if_wrong(self.question.kind)
            self.show_delta(f"-{penalty}", MISS_COLOR)
            if self.round_scored is True:
                self.choice_delta_labels[chosen].configure(text=f"-{penalty}")
        self.finish_question()

    def penalise_chosen_word(self, chosen):
        if self.round_scored is False:
            return
        chosen_word_id = self.question.choice_word_ids[chosen]
        penalty = scoring.points_if_wrong(self.question.kind)
        self.progress.apply_points(chosen_word_id, -penalty)

    def on_submit_typed(self):
        if self.answered is True:
            return
        typed = self.typed_entry.get()
        if typed.strip() == "":
            return
        multiplier = timing.multiplier_for(self.stop_timer())
        word = self.word_by_id(self.question.word_id)
        is_correct = is_typed_answer_correct(typed, word)
        self.apply_result(is_correct, multiplier)
        if is_correct is True:
            self.show_delta(f"+{scoring.points_if_right(self.question.kind) * multiplier}", RIGHT_COLOR)
            self.feedback.configure(text=word.meaning, fg=RIGHT_COLOR)
        else:
            self.show_delta(f"-{scoring.points_if_wrong(self.question.kind)}", MISS_COLOR)
            self.feedback.configure(text=f"Answer: {word.meaning}", fg=MISS_COLOR)
        self.finish_question()

    def on_skip(self):
        if self.answered is True:
            return
        self.stop_timer()
        self.round_skipped += 1
        self.next_question()

    def word_by_id(self, word_id):
        word = find_word(self.words, word_id)
        return word

    def show_round_summary(self):
        screen = self.swap_screen()
        tk.Label(screen, text="Round complete", font=(self.ui, 28, "bold"), bg=BACKGROUND).pack(pady=(80, 10))
        counts = f"{self.round_correct} correct   ·   {self.round_wrong} wrong   ·   {self.round_skipped} skipped   ·   {self.round_timed_out} timed out"
        tk.Label(screen, text=counts, font=(self.ui, 20), bg=BACKGROUND).pack()
        if self.round_scored is True:
            closing = f"Stage mastery is now {self.stage_percent():.0f}%"
        else:
            closing = "Practice only: no points were won or lost"
        tk.Label(screen, text=closing, font=(self.ui, 16), bg=BACKGROUND, fg="#555").pack(pady=10)
        row = tk.Frame(screen, bg=BACKGROUND)
        row.pack(pady=30)
        self.add_button(row, "Play again", self.restart_round)
        if self.round_exit is not None:
            exit_label, exit_command = self.round_exit
            self.add_button(row, exit_label, exit_command)
        self.add_button(row, "Skill tree", self.show_home)


def run():
    App().run()
