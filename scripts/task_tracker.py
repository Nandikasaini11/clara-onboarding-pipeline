import os
import requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

ASANA_TOKEN = os.getenv("ASANA_API_TOKEN")
ASANA_PROJECT_GID = os.getenv("ASANA_PROJECT_GID")
BASE_URL = "https://app.asana.com/api/1.0"


def _create_task(title, notes):
    if not ASANA_TOKEN or not ASANA_PROJECT_GID:
        print("[task_tracker] Skipping — ASANA_API_TOKEN or ASANA_PROJECT_GID not set")
        return None

    headers = {
        "Authorization": f"Bearer {ASANA_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "data": {
            "name": title,
            "notes": notes,
            "projects": [ASANA_PROJECT_GID]
        }
    }

    try:
        resp = requests.post(f"{BASE_URL}/tasks", json=payload, headers=headers, timeout=10)
        if resp.status_code == 201:
            task = resp.json()["data"]
            print(f"[task_tracker] ✅ Asana task created: {task['name']} (gid: {task['gid']})")
            return task
        else:
            print(f"[task_tracker] ⚠️  Failed to create task: {resp.status_code} {resp.text}")
    except Exception as e:
        print(f"[task_tracker] ⚠️  Error creating task: {e}")
    return None


def create_pipeline_a_task(account_id, company_name, questions_or_unknowns=None):
    title = f"[Clara] Review v1 memo — {company_name}"
    unknowns = ""
    if questions_or_unknowns:
        unknowns = "\n\nOpen questions flagged by LLM:\n" + "\n".join(f"- {q}" for q in questions_or_unknowns)
    notes = (
        f"Pipeline A completed for {company_name} ({account_id}).\n"
        f"Generated: v1 account memo + Retell agent spec.\n\n"
        f"Next steps:\n"
        f"1. Review v1 memo in outputs/accounts/{account_id}/v1/account_memo.json\n"
        f"2. Resolve any open questions below\n"
        f"3. Schedule onboarding call\n"
        f"4. Run Pipeline B after onboarding transcript is available"
        f"{unknowns}\n\n"
        f"Generated at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
    )
    return _create_task(title, notes)


def create_pipeline_b_task(account_id, company_name, total_changes):
    title = f"[Clara] Review v2 + import agent — {company_name}"
    notes = (
        f"Pipeline B completed for {company_name} ({account_id}).\n"
        f"Generated: v2 account memo + Retell agent spec + changelog ({total_changes} changes).\n\n"
        f"Next steps:\n"
        f"1. Review changelog in outputs/accounts/{account_id}/v2/changelog.json\n"
        f"2. Copy system_prompt from outputs/accounts/{account_id}/v2/agent_spec.json\n"
        f"3. Paste into Retell agent and update transfer number\n"
        f"4. Test agent and mark complete\n\n"
        f"Generated at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
    )
    return _create_task(title, notes)
