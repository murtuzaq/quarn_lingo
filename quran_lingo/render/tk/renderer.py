import tkinter as tk

from quran_lingo.core import actions
from quran_lingo.core.renderer import Renderer
from quran_lingo.core.states import (
    ConfirmState,
    NameEntryState,
    ProfilePageState,
    PairsState,
    ProfilePickerState,
    QuestionState,
    SkillTreeState,
    SummaryState,
    WordState,
)
from quran_lingo.render.tk import fonts, theme
from quran_lingo.render.tk.views import pairs, picker, profile, question, summary, tree, word


class TkRenderer(Renderer):
    def __init__(self, root):
        fonts.register_arabic_font()
        self.root = root
        self.dispatch = None
        self.root.title("Quran Lingo")
        self.root.configure(bg=theme.BACKGROUND)
        self.root.geometry(self.default_geometry())
        self.root.minsize(self.inches(theme.MIN_WINDOW_WIDTH_INCHES), self.inches(theme.MIN_WINDOW_HEIGHT_INCHES))
        self.arabic = fonts.resolve_arabic_family()
        self.ui = fonts.UI_FAMILY
        self.screen = None
        self.scroll_canvas = None
        self.question_view = None
        self.tick_job = None
        self.ticking = False
        self.current_state = None
        self.root.bind("<Escape>", self.on_escape)
        self.root.bind_all("<MouseWheel>", self.on_mouse_wheel)
        self.round_views = {QuestionState: question, PairsState: pairs}
        self.views = {
            ProfilePickerState: picker.show_picker,
            NameEntryState: profile.show_name_entry,
            ConfirmState: profile.show_confirm,
            ProfilePageState: profile.show_profile_page,
            SkillTreeState: tree.show_tree,
            WordState: word.show_word,
            SummaryState: summary.show_summary,
        }

    def current(self):
        return self.current_state

    def show(self, state):
        self.current_state = state
        if type(state) in self.round_views:
            self.show_round(state)
        else:
            self.cancel_tick()
            self.question_view = None
            self.views[type(state)](self, state)
        self.ticking = self.is_ticking(state)
        if self.ticking is True and self.tick_job is None:
            self.schedule_tick()

    def show_round(self, state):
        module = self.round_views[type(state)]
        same = self.question_view is not None and self.question_view.key == module.key_for(state)
        if same is True:
            self.question_view.update(state)
            return
        self.cancel_tick()
        module.show_view(self, state)

    def is_ticking(self, state):
        if type(state) not in self.round_views:
            return False
        if state.timer is None:
            return False
        if state.answered is True:
            return False
        return True

    def update_timer(self, timer_state):
        if self.question_view is not None:
            self.question_view.draw_timer(timer_state)

    def schedule_tick(self):
        self.tick_job = self.root.after(theme.TIMER_TICK_MS, self.on_tick)

    def cancel_tick(self):
        if self.tick_job is not None:
            self.root.after_cancel(self.tick_job)
            self.tick_job = None

    def on_tick(self):
        self.tick_job = None
        self.dispatch(actions.Tick())
        if self.ticking is True and self.tick_job is None:
            self.schedule_tick()

    def on_escape(self, event):
        self.dispatch(actions.Home())

    def on_mouse_wheel(self, event):
        if self.scroll_canvas is None:
            return
        self.scroll_canvas.yview_scroll(int(-event.delta / 120), "units")

    def default_geometry(self):
        width = int(self.root.winfo_screenwidth() * theme.WINDOW_SCREEN_FRACTION)
        height = int(self.root.winfo_screenheight() * theme.WINDOW_SCREEN_FRACTION)
        return f"{width}x{height}+20+20"

    def inches(self, amount):
        return int(self.root.winfo_fpixels(f"{amount}i"))

    def swap_screen(self, with_home_button=True):
        self.cancel_tick()
        self.scroll_canvas = None
        self.question_view = None
        if self.screen is not None:
            self.screen.destroy()
        self.screen = tk.Frame(self.root, bg=theme.BACKGROUND)
        self.screen.pack(fill="both", expand=True, padx=24, pady=16)
        if with_home_button is True:
            self.add_home_button(self.screen)
        return self.screen

    def add_home_button(self, screen):
        bar = tk.Frame(screen, bg=theme.BACKGROUND)
        bar.pack(fill="x")
        home = tk.Button(bar, text="⌂  Home", command=lambda: self.dispatch(actions.Home()), font=(self.ui, 12, "bold"), padx=12, pady=4, bg=theme.BUTTON_GREY, relief="flat")
        home.pack(side="right")

    def add_button(self, parent, text, command, side="left"):
        button = tk.Button(parent, text=text, command=command, font=(self.ui, 14, "bold"), padx=16, pady=10, bg=theme.BUTTON_BLUE, fg="white", activebackground="#3b73d9", activeforeground="white", relief="flat")
        button.pack(side=side, padx=10)
        return button

    def small_button(self, parent, text, command):
        return tk.Button(parent, text=text, command=command, font=(self.ui, 11, "bold"), padx=10, pady=3, bg=theme.BUTTON_GREY, relief="flat")
