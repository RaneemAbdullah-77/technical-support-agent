from typing import Protocol, TypedDict


class EmotionAnalysis(TypedDict):
    emotion: str
    intent: str
    response_style: str


class EmotionAnalysisService(Protocol):

    def analyze(self, question: str) -> EmotionAnalysis: ...
