from quran_lingo.core import actions
from quran_lingo.core.states import ChoiceView, QuestionState, TimerState
from quran_lingo.game import grading, scoring, timing
from quran_lingo.game.outcome import RIGHT, WRONG
from quran_lingo.game.timer import RoundTimer
from quran_lingo.quran.words import find_word


class QuestionPresenter:
    def __init__(self, session, words, clock, show):
        self.session = session
        self.words = words
        self.show = show
        self.timer = RoundTimer(clock)
        self.question = None
        self.answered = False
        self.outcome = None
        self.chosen_index = None
        self.feedback_text = ""
        self.feedback_good = False
        self.revealed = False
        self.timer_state = None

    def start(self, question):
        self.question = question
        if self.session.scored is True:
            self.timer.start(timing.plan_for(question))
            self.timer_state = self.read_timer()
        self.show(self.build_state())

    def skip(self):
        self.session.record(grading.grade_skip())

    def handle(self, action):
        if self.answered is True:
            return
        if isinstance(action, actions.Choose):
            self.on_choose(action)
        if isinstance(action, actions.SubmitText):
            self.on_submit_text(action)

    def tick(self, update_timer):
        if self.answered is True or self.session.scored is False:
            return
        if self.timer.stage() is None:
            self.time_out()
            return
        self.timer_state = self.read_timer()
        update_timer(self.timer_state)

    def read_timer(self):
        stage = self.timer.stage()
        if stage is None:
            return TimerState(None, 0.0, 0.0, False)
        double = timing.multiplier_for(stage) > 1
        return TimerState(stage, self.timer.remaining(), self.timer.fraction_remaining(), double)

    def time_out(self):
        outcome = grading.grade_timeout(self.question)
        self.session.record(outcome)
        self.timer_state = TimerState(None, 0.0, 0.0, False)
        word = find_word(self.words, self.question.word_id)
        self.finish_answer(outcome, f"Time's up.  Answer: {word.meaning}", False)

    def on_choose(self, action):
        if self.question.kind == scoring.KIND_TYPED:
            return
        multiplier = self.stop_timer_multiplier()
        outcome = grading.grade_choice(self.question, action.index, multiplier)
        self.session.record(outcome)
        self.chosen_index = action.index
        self.finish_answer(outcome, "", outcome.result == RIGHT)

    def on_submit_text(self, action):
        if self.question.kind != scoring.KIND_TYPED:
            return
        if action.text.strip() == "":
            return
        multiplier = self.stop_timer_multiplier()
        word = find_word(self.words, self.question.word_id)
        outcome = grading.grade_typed(self.question, action.text, word, multiplier)
        self.session.record(outcome)
        if outcome.result == RIGHT:
            self.finish_answer(outcome, word.meaning, True)
            return
        self.finish_answer(outcome, f"Answer: {word.meaning}", False)

    def stop_timer_multiplier(self):
        stage = self.timer.stage()
        if self.session.scored is True:
            self.timer_state = self.read_timer()
        multiplier = timing.multiplier_for(stage)
        return multiplier

    def finish_answer(self, outcome, feedback_text, feedback_good):
        self.answered = True
        self.revealed = True
        self.outcome = outcome
        self.feedback_text = feedback_text
        self.feedback_good = feedback_good
        self.show(self.build_state())

    def build_state(self):
        question = self.question
        session = self.session
        entries = question.prompt_entries
        if self.revealed is True and question.revealed_entries is not None:
            entries = question.revealed_entries
        input_kind = "choice"
        if question.kind == scoring.KIND_TYPED:
            input_kind = "typed"
        target_points = None
        if self.answered is True and session.scored is True:
            target_points = self.outcome.target_points
        return QuestionState(
            title=session.title,
            number=session.number,
            total=session.total,
            scored=session.scored,
            input_kind=input_kind,
            prompt_arabic=question.prompt_arabic,
            prompt_text=question.prompt_text,
            prompt_entries=entries,
            translation=question.translation,
            choice_is_arabic=question.choice_is_arabic,
            choices=self.build_choice_views(),
            answered=self.answered,
            target_points=target_points,
            feedback_text=self.feedback_text,
            feedback_good=self.feedback_good,
            timer=self.timer_state,
        )

    def build_choice_views(self):
        views = []
        for index, text in enumerate(self.question.choices):
            views.append(self.build_choice_view(index, text))
        return views

    def build_choice_view(self, index, text):
        question = self.question
        if self.revealed is False:
            return ChoiceView(text)
        note = ""
        if question.choice_notes is not None:
            note = question.choice_notes[index]
        if index == self.chosen_index and self.outcome.result == WRONG:
            points = None
            if self.session.scored is True:
                points = self.outcome.chosen_points
            return ChoiceView(text, "wrong", note, points)
        if index == question.answer_index:
            shown_note = ""
            if self.outcome.result != RIGHT:
                shown_note = note
            return ChoiceView(text, "correct", shown_note)
        return ChoiceView(text)
