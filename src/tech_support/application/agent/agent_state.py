from typing import TypedDict


class AgentState(TypedDict):
    question: str
    documents: list[dict]
    answer: str
