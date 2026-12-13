from dataclasses import dataclass


@dataclass(frozen=True)
class Game:
    game_id: str
    title: str
    make_factory: object
