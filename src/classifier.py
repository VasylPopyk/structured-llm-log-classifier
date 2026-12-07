# src/classifier.py
import time
from typing import Literal
from google import genai
from google.genai.errors import APIError
from pydantic import BaseModel, Field
from src.config import MODEL, TEMPERATURE
from src.prompts import SYSTEM_PROMPT

_CLIENT: genai.Client | None = None


class LogTriageSchema(BaseModel):
    verdict: Literal["NORMAL", "WARNING", "CRITICAL", "SUSPICIOUS"]
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str


def get_client() -> genai.Client:
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = genai.Client()
    return _CLIENT


def classify_log(
    log_line: str,
    system_prompt: str = SYSTEM_PROMPT,
    model: str = MODEL,
    use_structured_schema: bool = True,
    max_retries: int = 3,
) -> str:
    """Send a single log line with the system prompt and return raw model text."""
    client = get_client()

    config_kwargs: dict = {
        "system_instruction": system_prompt,
        "temperature": TEMPERATURE,
    }
    if use_structured_schema:
        config_kwargs["response_mime_type"] = "application/json"
        config_kwargs["response_schema"] = LogTriageSchema

    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=log_line,
                config=genai.types.GenerateContentConfig(**config_kwargs),
            )
            return response.text or ""
        except APIError as exc:
            is_transient = getattr(exc, "code", None) in {429, 500, 502, 503, 504}
            if not is_transient or attempt == max_retries:
                raise
            backoff = 5 * (2 ** attempt)  # 5s, 10s, 20s
            time.sleep(backoff)

    return ""