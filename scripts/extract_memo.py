import json
import re
from pathlib import Path
from llm_client import generate

def extract_memo(transcript_text, version="v1"):
    print(f"[extract_memo] Starting extraction (version={version})...")

    prompt_path = Path(__file__).parent.parent / "prompts" / "extraction_prompt.txt"
    prompt = prompt_path.read_text().replace("{transcript}", transcript_text)

    print("[extract_memo] Calling LLM...")
    raw = generate(prompt)

    start = raw.find("{")
    end = raw.rfind("}") + 1
    memo = json.loads(raw[start:end])
    memo["version"] = version
    memo["pipeline"] = "demo_call" if version == "v1" else "onboarding_call"

    print(f"[extract_memo] ✅ Extracted memo for: {memo.get('company_name')}")
    return memo

def save_memo(memo, account_id, version):
    output_dir = Path(__file__).parent.parent / "outputs" / "accounts" / account_id / version
    output_dir.mkdir(parents=True, exist_ok=True)

    file_path = output_dir / "account_memo.json"
    file_path.write_text(json.dumps(memo, indent=2))

    print(f"[extract_memo] ✅ Saved to {file_path}")
    return str(file_path)
