from dataclasses import dataclass


@dataclass(frozen=True)
class OpenProfile:
    profile_id: int


@dataclass(frozen=True)
class NewPlayer:
    pass


@dataclass(frozen=True)
class SubmitName:
    text: str


@dataclass(frozen=True)
class CancelName:
    pass


@dataclass(frozen=True)
class SwitchPlayer:
    pass


@dataclass(frozen=True)
class ShowProfilePage:
    pass


@dataclass(frozen=True)
class RequestRename:
    pass


@dataclass(frozen=True)
class RequestReset:
    pass


@dataclass(frozen=True)
class RequestDelete:
    pass


@dataclass(frozen=True)
class Confirm:
    accepted: bool


@dataclass(frozen=True)
class Home:
    pass


@dataclass(frozen=True)
class OpenWord:
    word_id: int


@dataclass(frozen=True)
class StartGame:
    game_id: str


@dataclass(frozen=True)
class StartPractice:
    word_id: int


@dataclass(frozen=True)
class Choose:
    index: int


@dataclass(frozen=True)
class SubmitText:
    text: str


@dataclass(frozen=True)
class Continue:
    pass


@dataclass(frozen=True)
class Tick:
    pass


@dataclass(frozen=True)
class PlayAgain:
    pass


@dataclass(frozen=True)
class ExitRound:
    pass


@dataclass(frozen=True)
class Pick:
    side: str
    index: int
