import json
import re
from pathlib import Path
from llm_client import generate

PATCH_PROMPT = """
You have a v1 account memo and a new onboarding call transcript.
Update the memo with ONLY information explicitly confirmed in the onboarding call.
Do NOT invent or assume anything.
If a field is not mentioned in the onboarding call, keep the v1 value unchanged.
Return the complete updated memo as valid JSON with version set to "v2".

V1 MEMO:
{v1_memo}

ONBOARDING TRANSCRIPT:
{onboarding_transcript}
"""

def patch_memo(v1_memo, onboarding_transcript):
    print("[patch_memo] Generating v2 memo from onboarding transcript...")

    prompt = PATCH_PROMPT\
        .replace("{v1_memo}", json.dumps(v1_memo, indent=2))\
        .replace("{onboarding_transcript}", onboarding_transcript)

    print("[patch_memo] Calling LLM...")
    raw = generate(prompt)

    start = raw.find("{")
    end = raw.rfind("}") + 1
    v2_memo = json.loads(raw[start:end])

    v2_memo["version"] = "v2"
    v2_memo["pipeline"] = "onboarding_call"

    print(f"[patch_memo] ✅ v2 memo generated for: {v2_memo.get('company_name')}")
    return v2_memo

def save_memo(memo, account_id, version):
    output_dir = Path(__file__).parent.parent / "outputs" / "accounts" / account_id / version
    output_dir.mkdir(parents=True, exist_ok=True)

    file_path = output_dir / "account_memo.json"
    file_path.write_text(json.dumps(memo, indent=2))

    print(f"[patch_memo] ✅ Saved to {file_path}")
    return str(file_path)
