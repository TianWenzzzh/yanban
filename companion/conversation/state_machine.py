"""对话状态机：DISCOVER → CLARIFY → FORMULATE → SEARCH → SCREEN → READ → REFINE → DELIVER"""
from __future__ import annotations

from enum import Enum


class State(str, Enum):
    DISCOVER = "DISCOVER"
    CLARIFY = "CLARIFY"
    FORMULATE = "FORMULATE"
    SEARCH = "SEARCH"
    SCREEN = "SCREEN"
    READ = "READ"
    REFINE = "REFINE"
    DELIVER = "DELIVER"


# 合法转移表（防御性设计；dialogue_manager 按业务推进）
TRANSITIONS: dict[State, list[State]] = {
    State.DISCOVER: [State.CLARIFY],
    State.CLARIFY: [State.CLARIFY, State.FORMULATE],
    State.FORMULATE: [State.FORMULATE, State.SEARCH],
    State.SEARCH: [State.SCREEN, State.DELIVER, State.SEARCH],
    State.SCREEN: [State.READ, State.REFINE, State.DELIVER],
    State.READ: [State.REFINE, State.DELIVER],
    State.REFINE: [State.SEARCH, State.CLARIFY, State.DELIVER],
    State.DELIVER: [State.CLARIFY, State.SEARCH, State.REFINE],
}


def can_transition(cur: State, nxt: State) -> bool:
    return nxt in TRANSITIONS.get(cur, [])
