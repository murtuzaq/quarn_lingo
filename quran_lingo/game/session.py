from quran_lingo.game.outcome import RIGHT, SKIPPED, TIMED_OUT, WRONG


class RoundSession:
    def __init__(self, progress, make_source, title, total, scored, exit_action=None, presenter="question"):
        self.progress = progress
        self.make_source = make_source
        self.source = make_source()
        self.title = title
        self.total = total
        self.scored = scored
        self.exit_action = exit_action
        self.presenter = presenter
        self.number = 0
        self.correct = 0
        self.wrong = 0
        self.skipped = 0
        self.timed_out = 0

    def is_finished(self):
        if self.number == self.total:
            return True
        return False

    def next_question(self):
        self.number += 1
        question = self.source()
        return question

    def restarted(self):
        fresh = RoundSession(self.progress, self.make_source, self.title, self.total, self.scored, self.exit_action, self.presenter)
        return fresh

    def record(self, outcome):
        self.count(outcome)
        if self.scored is False:
            return
        for word_id, points in outcome.word_events:
            self.progress.apply_points(word_id, points)

    def count(self, outcome):
        if outcome.result == RIGHT:
            self.correct += 1
        if outcome.result == WRONG:
            self.wrong += 1
        if outcome.result == SKIPPED:
            self.skipped += 1
        if outcome.result == TIMED_OUT:
            self.timed_out += 1
