from dataclasses import dataclass

RIGHT = "right"
WRONG = "wrong"
SKIPPED = "skipped"
TIMED_OUT = "timed_out"


@dataclass(frozen=True)
class Outcome:
    result: str
    word_events: list
    target_points: int = 0
    chosen_points: int = 0
