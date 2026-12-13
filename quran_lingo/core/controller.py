from quran_lingo.core import actions
from quran_lingo.core.states import (
    ChoiceView,
    ConfirmState,
    GameButton,
    NameEntryState,
    ProfileCard,
    ProfilePageState,
    ProfilePickerState,
    QuestionState,
    SkillTreeState,
    SummaryState,
    TileState,
    TimerState,
    VerseState,
    WordState,
)
from quran_lingo.game import grading, scoring, timing
from quran_lingo.game.games import practice
from quran_lingo.game.outcome import RIGHT, WRONG
from quran_lingo.game.registry import GAMES, QUESTIONS_PER_ROUND, GameContext
from quran_lingo.game.session import RoundSession
from quran_lingo.game.summary import summarise
from quran_lingo.game.timer import RoundTimer
from quran_lingo.progress import Progress, validate_name
from quran_lingo.quran.verses import MAX_SHOWN_VERSES, highlight_entries, verses_for_word
from quran_lingo.quran.words import find_word

NAME_CREATE = "create"
NAME_RENAME = "rename"
CONFIRM_RESET = "reset"
CONFIRM_DELETE = "delete"


class AppController:
    def __init__(self, renderer, store, words, sentences, spotlight, clock):
        self.renderer = renderer
        self.store = store
        self.words = words
        self.sentences = sentences
        self.spotlight = spotlight
        self.clock = clock
        self.timer = RoundTimer(lambda: self.clock())
        self.profile_id = None
        self.profile_name = ""
        self.progress = None
        self.session = None
        self.practice_word = None
        self.pending_name = None
        self.pending_confirm = None
        self.reset_question()
        self.handlers = {
            actions.OpenProfile: self.on_open_profile,
            actions.NewPlayer: self.on_new_player,
            actions.SubmitName: self.on_submit_name,
            actions.CancelName: self.on_cancel_name,
            actions.SwitchPlayer: self.on_switch_player,
            actions.ShowProfilePage: self.on_show_profile_page,
            actions.RequestRename: self.on_request_rename,
            actions.RequestReset: self.on_request_reset,
            actions.RequestDelete: self.on_request_delete,
            actions.Confirm: self.on_confirm,
            actions.Home: self.on_home,
            actions.OpenWord: self.on_open_word,
            actions.StartGame: self.on_start_game,
            actions.StartPractice: self.on_start_practice,
            actions.Choose: self.on_choose,
            actions.SubmitText: self.on_submit_text,
            actions.Continue: self.on_continue,
            actions.Tick: self.on_tick,
            actions.PlayAgain: self.on_play_again,
            actions.ExitRound: self.on_exit_round,
        }

    def start(self):
        self.show_profiles()

    def dispatch(self, action):
        handler = self.handlers[type(action)]
        handler(action)

    def reset_question(self):
        self.question = None
        self.answered = False
        self.outcome = None
        self.chosen_index = None
        self.feedback_text = ""
        self.feedback_good = False
        self.revealed = False
        self.timer_state = None
        self.timer.clear()

    def game_context(self):
        return GameContext(self.words, self.sentences, self.spotlight, self.progress)

    def on_home(self, action):
        self.leave_round()
        if self.profile_id is None:
            self.show_profiles()
            return
        self.show_skill_tree()

    def leave_round(self):
        self.reset_question()
        self.session = None
        self.practice_word = None

    def on_switch_player(self, action):
        self.leave_round()
        self.profile_id = None
        self.profile_name = ""
        self.progress = None
        self.show_profiles()

    def on_open_profile(self, action):
        for profile_id, name, _ in self.store.list_profiles():
            if profile_id == action.profile_id:
                self.select_profile(profile_id, name)
                return

    def select_profile(self, profile_id, name):
        self.profile_id = profile_id
        self.profile_name = name
        self.progress = Progress(self.store, profile_id)
        self.show_skill_tree()

    def show_profiles(self):
        ranked = []
        for profile_id, name, _ in self.store.list_profiles():
            summary = summarise(self.words, self.store.scores_for(profile_id))
            ranked.append((summary, profile_id, name))
        ranked.sort(key=lambda entry: (-entry[0].mastery_percent, -entry[0].recognised_percent, entry[2].lower()))
        cards = []
        for position, (summary, profile_id, name) in enumerate(ranked, start=1):
            cards.append(
                ProfileCard(profile_id, name, position, summary.mastery_percent, summary.mastered_count, summary.word_count, summary.recognised_percent)
            )
        self.renderer.show(ProfilePickerState(cards))

    def on_new_player(self, action):
        self.pending_name = NAME_CREATE
        self.renderer.show(NameEntryState("New player", "", ""))

    def on_request_rename(self, action):
        self.pending_name = NAME_RENAME
        self.renderer.show(NameEntryState("Change name", self.profile_name, ""))

    def on_cancel_name(self, action):
        purpose = self.pending_name
        self.pending_name = None
        if purpose == NAME_RENAME:
            self.show_profile_page()
            return
        self.show_profiles()

    def on_submit_name(self, action):
        if self.pending_name is None:
            return
        except_id = None
        if self.pending_name == NAME_RENAME:
            except_id = self.profile_id
        problem = validate_name(action.text, self.store.profile_names(except_id))
        if problem != "":
            title = "Change name"
            if self.pending_name == NAME_CREATE:
                title = "New player"
            self.renderer.show(NameEntryState(title, action.text, problem))
            return
        self.apply_name(action.text.strip())

    def apply_name(self, name):
        purpose = self.pending_name
        self.pending_name = None
        if purpose == NAME_CREATE:
            profile_id = self.store.create_profile(name)
            self.select_profile(profile_id, name)
            return
        self.store.rename_profile(self.profile_id, name)
        self.profile_name = name
        self.show_profile_page()

    def on_show_profile_page(self, action):
        self.show_profile_page()

    def show_profile_page(self):
        summary = summarise(self.words, self.store.scores_for(self.profile_id))
        self.renderer.show(
            ProfilePageState(self.profile_name, summary.mastery_percent, summary.mastered_count, summary.word_count, summary.recognised_percent)
        )

    def on_request_reset(self, action):
        self.pending_confirm = CONFIRM_RESET
        message = f"Erase all of {self.profile_name}'s mastery scores and start over?"
        self.renderer.show(ConfirmState("Reset progress", message))

    def on_request_delete(self, action):
        self.pending_confirm = CONFIRM_DELETE
        message = f"Permanently delete {self.profile_name} and all of their progress?"
        self.renderer.show(ConfirmState("Delete player", message))

    def on_confirm(self, action):
        pending = self.pending_confirm
        self.pending_confirm = None
        if pending is None:
            return
        if action.accepted is False:
            self.show_profile_page()
            return
        if pending == CONFIRM_RESET:
            self.progress.reset()
            self.show_profile_page()
            return
        self.store.delete_profile(self.profile_id)
        self.on_switch_player(actions.SwitchPlayer())

    def show_skill_tree(self):
        scores = self.store.scores_for(self.profile_id)
        summary = summarise(self.words, scores)
        tiles = []
        for word in self.words:
            tiles.append(TileState(word.word_id, word.arabic, word.meaning.split(";")[0], scores.get(word.word_id, 0)))
        games = []
        for game in GAMES:
            games.append(GameButton(game.game_id, game.title))
        legend = (
            f"Multiple choice: +{scoring.CHOICE_RIGHT}% right, -{scoring.CHOICE_WRONG}% wrong     "
            f"Type the meaning: +{scoring.TYPED_RIGHT}% right, -{scoring.TYPED_WRONG}% wrong     "
            "Continue without answering: no change"
        )
        self.renderer.show(
            SkillTreeState(self.profile_name, summary.mastery_percent, summary.mastered_count, summary.word_count, tiles, games, legend)
        )

    def on_open_word(self, action):
        self.leave_round()
        word = find_word(self.words, action.word_id)
        verses = []
        for verse in verses_for_word(self.spotlight, word.word_id)[:MAX_SHOWN_VERSES]:
            verses.append(VerseState(verse.title(), verse.tier, highlight_entries(verse.words, word.word_id), verse.translation))
        self.renderer.show(
            WordState(word.word_id, word.arabic, word.meaning, word.translit, word.word_type, word.root, word.frequency, self.progress.get_score(word.word_id), verses)
        )

    def on_start_game(self, action):
        for game in GAMES:
            if game.game_id == action.game_id:
                self.begin_game(game)
                return

    def begin_game(self, game):
        context = self.game_context()
        make_source = lambda: game.make_factory(context)
        self.start_round(RoundSession(self.progress, make_source, game.title, QUESTIONS_PER_ROUND, True))

    def on_start_practice(self, action):
        word = find_word(self.words, action.word_id)
        context = self.game_context()
        make_source = practice.make_factory(context, word)
        total = practice.question_count(context, word)
        self.practice_word = word
        self.start_round(RoundSession(self.progress, make_source, f"Practising {word.translit}", total, False))

    def start_round(self, session):
        self.session = session
        self.next_question()

    def on_play_again(self, action):
        self.start_round(self.session.restarted())

    def on_exit_round(self, action):
        self.finish_unscored_round()

    def next_question(self):
        if self.session.is_finished() is True:
            self.finish_round()
            return
        self.reset_question()
        self.question = self.session.next_question()
        if self.session.scored is True:
            self.timer.start(timing.plan_for(self.question))
            self.timer_state = self.read_timer()
        self.show_question()

    def finish_round(self):
        if self.session.scored is False:
            self.finish_unscored_round()
            return
        summary = summarise(self.words, self.store.scores_for(self.profile_id))
        session = self.session
        self.reset_question()
        self.renderer.show(SummaryState(session.correct, session.wrong, session.skipped, session.timed_out, summary.mastery_percent))

    def finish_unscored_round(self):
        word = self.practice_word
        self.leave_round()
        if word is None:
            self.show_skill_tree()
            return
        self.on_open_word(actions.OpenWord(word.word_id))

    def read_timer(self):
        stage = self.timer.stage()
        if stage is None:
            return TimerState(None, 0.0, 0.0, False)
        double = timing.multiplier_for(stage) > 1
        return TimerState(stage, self.timer.remaining(), self.timer.fraction_remaining(), double)

    def on_tick(self, action):
        if self.question is None or self.answered is True or self.session.scored is False:
            return
        if self.timer.stage() is None:
            self.time_out()
            return
        self.timer_state = self.read_timer()
        self.renderer.update_timer(self.timer_state)

    def time_out(self):
        outcome = grading.grade_timeout(self.question)
        self.session.record(outcome)
        self.timer_state = TimerState(None, 0.0, 0.0, False)
        word = find_word(self.words, self.question.word_id)
        self.finish_answer(outcome, f"Time's up.  Answer: {word.meaning}", False)

    def on_choose(self, action):
        if self.question is None or self.answered is True:
            return
        if self.question.kind == scoring.KIND_TYPED:
            return
        multiplier = self.stop_timer_multiplier()
        outcome = grading.grade_choice(self.question, action.index, multiplier)
        self.session.record(outcome)
        self.chosen_index = action.index
        self.finish_answer(outcome, "", outcome.result == RIGHT)

    def on_submit_text(self, action):
        if self.question is None or self.answered is True:
            return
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
        self.show_question()

    def on_continue(self, action):
        if self.question is None:
            return
        if self.answered is False:
            self.session.record(grading.grade_skip())
        self.next_question()

    def show_question(self):
        self.renderer.show(self.build_question_state())

    def build_question_state(self):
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
        question = self.question
        views = []
        for index, text in enumerate(question.choices):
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
