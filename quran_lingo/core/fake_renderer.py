from quran_lingo.core.renderer import Renderer


class FakeRenderer(Renderer):
    def __init__(self):
        self.states = []
        self.timer_updates = []

    def show(self, state):
        self.states.append(state)

    def update_timer(self, timer_state):
        self.timer_updates.append(timer_state)

    def current(self):
        return self.states[-1]
