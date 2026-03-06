"""
Shared LLM client using Groq with free models.
"""
import os
import time
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
]

_client = None
_last_call_time = 0.0


def get_client() -> OpenAI:
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise EnvironmentError("GROQ_API_KEY not set in .env")
        _client = OpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=api_key,
        )
    return _client


def generate(prompt: str) -> str:
    global _last_call_time
    client = get_client()

    last_err = None
    for model in MODELS:
        print(f"[llm_client] Calling {model}...")
        for attempt in range(5):
            try:
                _last_call_time = time.time()
                response = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                )
                content = response.choices[0].message.content
                if content:
                    print(f"[llm_client] ✅ Success with {model}")
                    return content
            except Exception as e:
                last_err = e
                if "429" in str(e):
                    wait = 10 * (attempt + 1)
                    print(f"[llm_client] 429 on {model} (attempt {attempt+1}), waiting {wait}s...")
                    time.sleep(wait)
                else:
                    print(f"[llm_client] Error on {model}: {e}")
                    break
        print(f"[llm_client] Moving to next model...")

    raise RuntimeError(f"All models failed. Last error: {last_err}")
