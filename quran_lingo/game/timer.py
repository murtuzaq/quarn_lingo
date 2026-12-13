from quran_lingo.game import timing


class RoundTimer:
    def __init__(self, clock):
        self.clock = clock
        self.plan = None
        self.started_at = 0.0

    def clear(self):
        self.plan = None

    def start(self, plan):
        self.plan = plan
        self.started_at = self.clock()

    def elapsed(self):
        return self.clock() - self.started_at

    def stage(self):
        if self.plan is None:
            return None
        return timing.stage_at(self.plan, self.elapsed())

    def remaining(self):
        return max(0.0, self.plan.total_seconds() - self.elapsed())

    def fraction_remaining(self):
        return self.remaining() / self.plan.total_seconds()
