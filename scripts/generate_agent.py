import json
from pathlib import Path
from llm_client import generate

def generate_agent_spec(memo, version):
    print(f"[generate_agent] Generating spec for: {memo.get('company_name')} ({version})...")

    prompt_path = Path(__file__).parent.parent / "prompts" / "agent_gen_prompt.txt"
    prompt = prompt_path.read_text().replace("{memo}", json.dumps(memo, indent=2))

    print("[generate_agent] Calling LLM...")
    system_prompt = generate(prompt).strip()

    spec = {
        "agent_name": f"{memo.get('company_name')} - Clara Answering Agent",
        "version": version,
        "voice_style": {
            "gender": "female",
            "tone": "professional_warm",
            "language": "en-US"
        },
        "system_prompt": system_prompt,
        "key_variables": {
            "company_name": memo.get("company_name"),
            "business_hours": memo.get("business_hours"),
            "contact_phone": memo.get("contact_phone"),
            "services_supported": memo.get("services_supported"),
            "services_not_supported": memo.get("services_not_supported"),
            "pricing_info": memo.get("pricing_info")
        },
        "call_transfer_protocol": {
            "transfer_to": memo.get("call_transfer_rules", {}).get("transfer_to"),
            "transfer_number": memo.get("call_transfer_rules", {}).get("transfer_number"),
            "timeout_seconds": memo.get("call_transfer_rules", {}).get("timeout_seconds") or 60,
            "if_transfer_fails": memo.get("call_transfer_rules", {}).get("if_transfer_fails")
        },
        "emergency_routing": memo.get("emergency_routing_rules"),
        "notification_preferences": memo.get("notification_preferences")
    }

    print(f"[generate_agent] ✅ Agent spec generated")
    return spec

def save_agent_spec(spec, account_id, version):
    output_dir = Path(__file__).parent.parent / "outputs" / "accounts" / account_id / version
    output_dir.mkdir(parents=True, exist_ok=True)

    file_path = output_dir / "agent_spec.json"
    file_path.write_text(json.dumps(spec, indent=2))

    print(f"[generate_agent] ✅ Saved to {file_path}")
    return str(file_path)
