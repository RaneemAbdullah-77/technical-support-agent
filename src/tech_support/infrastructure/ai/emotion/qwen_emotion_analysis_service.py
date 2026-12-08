import json

from tech_support.application.agent.emotion_analysis_service import (
    EmotionAnalysis,
)
from tech_support.infrastructure.ai.llm.qwen_llm_service import QwenLLMService


class QwenEmotionAnalysisService:

    ANALYSIS_INSTRUCTION = """
You are an emotion and intent classification component
for a customer support AI assistant.

Analyze the user's message and return a JSON object only.

Supported emotions:
- frustrated
- confused
- worried
- happy
- neutral

Detect the user's primary intent using a short descriptive label.

Choose a response style appropriate for the detected emotion:
- frustrated: empathetic_and_solution_focused
- confused: simple_and_step_by_step
- worried: reassuring_and_honest
- happy: positive_and_encouraging
- neutral: friendly_and_direct

Rules:
- Do not assume emotions that are not expressed or clearly implied.
- Use neutral when the emotional context is unclear.
- Focus on the user's actual request when detecting intent.
- Do not include explanations or Markdown.
- Return valid JSON only.

Expected format:
{
    "emotion": "neutral",
    "intent": "general_question",
    "response_style": "friendly_and_direct"
}
"""

    def __init__(self, llm_service: QwenLLMService):
        self.llm_service = llm_service

    def analyze(self, question: str) -> EmotionAnalysis:
        try:
            response = self.llm_service.generate_response(
                prompt=f"Analyze this user message:\n{question}",
                system_instruction=self.ANALYSIS_INSTRUCTION,
                max_output_tokens=100,
            )

            result = json.loads(response)

            valid_emotions = {
                "frustrated",
                "confused",
                "worried",
                "happy",
                "neutral",
            }

            emotion = result.get("emotion", "neutral")

            if emotion not in valid_emotions:
                emotion = "neutral"

            return {
                "emotion": emotion,
                "intent": result.get("intent", "general_question"),
                "response_style": result.get(
                    "response_style",
                    "friendly_and_direct",
                ),
            }

        except (ValueError, TypeError, AttributeError):
            return {
                "emotion": "neutral",
                "intent": "general_question",
                "response_style": "friendly_and_direct",
            }
