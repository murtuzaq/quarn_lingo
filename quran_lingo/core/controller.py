from quran_lingo.core import actions
from quran_lingo.core.presenters.pairs import PairsPresenter
from quran_lingo.core.presenters.question import QuestionPresenter
from quran_lingo.core.states import (
    ConfirmState,
    GameButton,
    NameEntryState,
    ProfileCard,
    ProfilePageState,
    ProfilePickerState,
    SkillTreeState,
    SummaryState,
    TileState,
    VerseState,
    WordState,
)
from quran_lingo.game import scoring
from quran_lingo.game.games import practice
from quran_lingo.game.registry import GAMES, GameContext
from quran_lingo.game.session import RoundSession
from quran_lingo.game.summary import summarise
from quran_lingo.progress import Progress, validate_name
from quran_lingo.quran.verses import MAX_SHOWN_VERSES, highlight_entries, verses_for_word
from quran_lingo.quran.words import find_word

NAME_CREATE = "create"
NAME_RENAME = "rename"
CONFIRM_RESET = "reset"
CONFIRM_DELETE = "delete"
PRESENTERS = {"question": QuestionPresenter, "pairs": PairsPresenter}


class AppController:
    def __init__(self, renderer, store, words, sentences, spotlight, clock):
        self.renderer = renderer
        self.store = store
        self.words = words
        self.sentences = sentences
        self.spotlight = spotlight
        self.clock = clock
        self.profile_id = None
        self.profile_name = ""
        self.progress = None
        self.session = None
        self.practice_word = None
        self.pending_name = None
        self.pending_confirm = None
        self.presenter = None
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
            actions.Choose: self.on_play,
            actions.SubmitText: self.on_play,
            actions.Pick: self.on_play,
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

    def game_context(self):
        return GameContext(self.words, self.sentences, self.spotlight, self.progress)

    def on_home(self, action):
        self.leave_round()
        if self.profile_id is None:
            self.show_profiles()
            return
        self.show_skill_tree()

    def leave_round(self):
        self.presenter = None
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
            f"Match pairs: +{scoring.PAIRS_RIGHT}% per correct pair, -{scoring.PAIRS_WRONG}% per wrong pair     "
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
        self.start_round(RoundSession(self.progress, make_source, game.title, game.challenges_per_round, True, None, game.presenter))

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
        challenge = self.session.next_question()
        self.presenter = PRESENTERS[self.session.presenter](self.session, self.words, lambda: self.clock(), self.renderer.show)
        self.presenter.start(challenge)

    def finish_round(self):
        if self.session.scored is False:
            self.finish_unscored_round()
            return
        summary = summarise(self.words, self.store.scores_for(self.profile_id))
        session = self.session
        self.presenter = None
        self.renderer.show(SummaryState(session.correct, session.wrong, session.skipped, session.timed_out, summary.mastery_percent))

    def finish_unscored_round(self):
        word = self.practice_word
        self.leave_round()
        if word is None:
            self.show_skill_tree()
            return
        self.on_open_word(actions.OpenWord(word.word_id))

    def on_play(self, action):
        if self.presenter is None:
            return
        self.presenter.handle(action)

    def on_tick(self, action):
        if self.presenter is None:
            return
        self.presenter.tick(self.renderer.update_timer)

    def on_continue(self, action):
        if self.presenter is None:
            return
        if self.presenter.answered is False:
            self.presenter.skip()
        self.next_question()
