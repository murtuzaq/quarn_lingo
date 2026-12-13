from dataclasses import dataclass

from quran_lingo.game import scoring

GREEN = "green"
YELLOW = "yellow"
RED = "red"
RED_SECONDS = 5
DOUBLE_POINTS = 2
NORMAL_POINTS = 1


@dataclass(frozen=True)
class TimerPlan:
    green_seconds: float
    yellow_seconds: float
    red_seconds: float

    def total_seconds(self):
        return self.green_seconds + self.yellow_seconds + self.red_seconds


CHOICE_PLAN = TimerPlan(5, 10, RED_SECONDS)
VERSE_PLAN = TimerPlan(10, 15, RED_SECONDS)
TYPED_PLAN = TimerPlan(10, 15, RED_SECONDS)


def plan_for(question):
    if question.kind == scoring.KIND_TYPED:
        return TYPED_PLAN
    if question.translation != "":
        return VERSE_PLAN
    return CHOICE_PLAN


def stage_at(plan, elapsed):
    if elapsed < plan.green_seconds:
        return GREEN
    if elapsed < plan.green_seconds + plan.yellow_seconds:
        return YELLOW
    if elapsed < plan.total_seconds():
        return RED
    return None


def multiplier_for(stage):
    if stage == GREEN:
        return DOUBLE_POINTS
    return NORMAL_POINTS
