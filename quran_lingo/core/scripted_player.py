from quran_lingo.core import actions
from quran_lingo.core.states import PairsState, QuestionState

MAX_PAIR_ATTEMPTS = 100


def play_challenge(controller, renderer):
    state = renderer.current()
    if isinstance(state, QuestionState):
        play_question(controller, state)
    if isinstance(state, PairsState):
        play_pairs(controller, renderer)


def play_question(controller, state):
    if state.input_kind == "typed":
        controller.dispatch(actions.SubmitText("zzzz"))
        return
    controller.dispatch(actions.Choose(0))


def play_pairs(controller, renderer):
    attempts = 0
    while renderer.current().answered is False and attempts < MAX_PAIR_ATTEMPTS:
        attempts += 1
        state = renderer.current()
        left = first_open(state.left)
        for right in range(len(state.right)):
            if state.right[right].status == "matched":
                continue
            controller.dispatch(actions.Pick("left", left))
            controller.dispatch(actions.Pick("right", right))
            if renderer.current().left[left].status == "matched":
                break


def first_open(tiles):
    for position, tile in enumerate(tiles):
        if tile.status != "matched":
            return position
    return 0


def is_challenge_state(state):
    if isinstance(state, QuestionState):
        return True
    if isinstance(state, PairsState):
        return True
    return False
