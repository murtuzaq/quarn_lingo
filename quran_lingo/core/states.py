from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class ProfileCard:
    profile_id: int
    name: str
    rank: int
    mastery_percent: float
    mastered_count: int
    word_count: int
    recognised_percent: float


@dataclass(frozen=True)
class ProfilePickerState:
    profiles: list


@dataclass(frozen=True)
class NameEntryState:
    title: str
    initial: str
    error: str


@dataclass(frozen=True)
class ConfirmState:
    title: str
    message: str


@dataclass(frozen=True)
class ProfilePageState:
    name: str
    mastery_percent: float
    mastered_count: int
    word_count: int
    recognised_percent: float


@dataclass(frozen=True)
class TileState:
    word_id: int
    arabic: str
    short_meaning: str
    score: int


@dataclass(frozen=True)
class GameButton:
    game_id: str
    title: str


@dataclass(frozen=True)
class SkillTreeState:
    player_name: str
    mastery_percent: float
    mastered_count: int
    word_count: int
    tiles: list
    games: list
    legend: str


@dataclass(frozen=True)
class VerseState:
    title: str
    tier: int
    entries: list
    translation: str


@dataclass(frozen=True)
class WordState:
    word_id: int
    arabic: str
    meaning: str
    translit: str
    word_type: str
    root: str
    frequency: int
    score: int
    verses: list


@dataclass(frozen=True)
class ChoiceView:
    text: str
    mark: Optional[str] = None
    note: str = ""
    points: Optional[int] = None


@dataclass(frozen=True)
class TimerState:
    stage: Optional[str]
    remaining_seconds: float
    fraction: float
    double_points: bool


@dataclass(frozen=True)
class QuestionState:
    title: str
    number: int
    total: int
    scored: bool
    input_kind: str
    prompt_arabic: str
    prompt_text: str
    prompt_entries: Optional[list]
    translation: str
    choice_is_arabic: bool
    choices: list
    answered: bool
    target_points: Optional[int]
    feedback_text: str
    feedback_good: bool
    timer: Optional[TimerState]


@dataclass(frozen=True)
class SummaryState:
    correct: int
    wrong: int
    skipped: int
    timed_out: int
    mastery_percent: float


@dataclass(frozen=True)
class PairTile:
    text: str
    is_arabic: bool
    status: str


@dataclass(frozen=True)
class PairsState:
    title: str
    number: int
    total: int
    scored: bool
    left: list
    right: list
    answered: bool
    last_points: Optional[int]
    feedback_text: str
    timer: Optional[TimerState] = None
