import json
import os
from google import genai
from src.prompts import SYSTEM_PROMPT
from src.config import MODEL

def classify_log(
     log_line: str, 
     system_prompt: str, 
     model: str = "gemini-3.5-flash-lite",   
) -> str:
    """Send a single log line with the system prompt and return the raw model text."""
    client = genai.Client()  # reads GEMINI_API_KEY from the environment

    response = client.models.generate_content(
        model=model,
        contents=log_line,
        config=genai.types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.0,
        ),
    )
    return response.text

if __name__ == "__main__":
    with open('data/test_cases.json', 'r', encoding='utf-8') as f:
       test_cases = json.load(f)

    sample = test_cases[3]
    print(f"Input log: {sample['log_line']}")
    print(f"Expected:  {sample['expected_verdict']}\n")

    raw_output = classify_log(sample['log_line'], SYSTEM_PROMPT)
    print("Raw model response:")
    print(raw_output)

    parsed = json.loads(raw_output)
    print("\nParsed JSON:", parsed)