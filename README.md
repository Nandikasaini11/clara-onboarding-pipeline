# Clara Onboarding Pipeline

Automates the full client onboarding flow for Clara Answers — from demo call transcript to production-ready Retell AI agent configuration.

```
Demo transcript       →  Pipeline A  →  v1 memo + agent spec + Asana task
Onboarding transcript →  Pipeline B  →  v2 memo + agent spec + changelog + Asana task
```

---

## Architecture & Data Flow

```
inputs/
  <account_name>/
    demo_transcript.txt         ← or audio file (.mp3/.wav/.m4a etc.)
    onboarding_transcript.txt

        │
        ▼

scripts/run_pipeline.py         ← main orchestrator
  ├── transcribe.py             ← audio → transcript (Whisper, local, free)
  ├── extract_memo.py           ← transcript → account memo JSON (LLM)
  ├── generate_agent.py         ← memo → Retell agent spec + system prompt
  ├── patch_memo.py             ← v1 memo + onboarding transcript → v2 memo
  ├── changelog.py              ← deep diff v1 vs v2, produces changelog
  ├── task_tracker.py           ← creates Asana tasks after each pipeline
  ├── supabase_client.py        ← upsert to Supabase (idempotent)
  └── llm_client.py             ← Groq API with retry + fallback model

        │
        ▼

outputs/
  accounts/<account_id>/
    v1/
      account_memo.json         ← structured data from demo call
      agent_spec.json           ← Retell agent config (v1)
    v2/
      account_memo.json         ← updated with onboarding data
      agent_spec.json           ← Retell agent config (v2)
      changelog.json            ← machine-readable diff
  batch_summary.json            ← batch run metrics

changelog/
  <account_id>_changes.md       ← human-readable changelog

dashboard/
  index.html                    ← auto-generated UI (diff viewer + metrics)
```

**LLM:** Groq free tier (`llama-3.3-70b-versatile` → `llama-3.1-8b-instant` fallback)
**Storage:** Supabase (free tier) + local JSON files
**Task tracker:** Asana (free tier API)
**Orchestrator:** Python `run_pipeline.py` + n8n (Docker, optional UI)
**Zero cost:** Groq free tier — 14,400 requests/day at no charge

---

## Setup

### 1. Install dependencies

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
SUPABASE_URL=your_supabase_project_url
SUPABASE_ANON_KEY=your_supabase_anon_key
ASANA_API_TOKEN=your_asana_personal_access_token
ASANA_PROJECT_GID=your_asana_project_id
```

| Variable | Where to get it |
|---|---|
| `GROQ_API_KEY` | console.groq.com/keys — free |
| `SUPABASE_URL` | Supabase project → Settings → API → Project URL |
| `SUPABASE_ANON_KEY` | Supabase project → Settings → API → anon public key |
| `ASANA_API_TOKEN` | app.asana.com/0/my-apps → Create new token |
| `ASANA_PROJECT_GID` | Open your Asana project → copy number from URL: `app.asana.com/0/<GID>/list` |

> Asana and Supabase are optional — the pipeline saves all outputs locally even if they are not configured.

### 3. Set up Supabase tables

In the Supabase dashboard → SQL Editor, run the contents of `scripts/supabase_schema.sql`.

### 4. Add transcript files

```
inputs/
  <account_name>/
    demo_transcript.txt
    onboarding_transcript.txt
```

Example: `inputs/bens_electric/demo_transcript.txt`

Audio files are also accepted (`.mp3`, `.wav`, `.m4a`, `.flac`, `.ogg`, `.webm`). Whisper will transcribe them automatically.

---

## Running the Pipeline

```bash
source venv/bin/activate

# Full pipeline (A + B) for one account
python scripts/run_pipeline.py --mode full --account bens_electric

# Pipeline A only (demo → v1)
python scripts/run_pipeline.py --mode a --account bens_electric

# Pipeline B only (onboarding → v2 + changelog)
python scripts/run_pipeline.py --mode b --account bens_electric

# Batch — process all accounts in inputs/
python scripts/run_pipeline.py --mode batch
```

After each run the dashboard auto-regenerates. Open `dashboard/index.html` in your browser to view results.

---

## Dashboard

A static HTML dashboard is generated after every pipeline run.

```bash
# Manually regenerate
python dashboard/generate_dashboard.py

# Open
open dashboard/index.html
```

Features:
- Summary metrics (total accounts, v2 complete, v1 only)
- Per-account collapsible cards
- **Diff viewer** — side-by-side v1 vs v2, changed fields highlighted
- **Changelog** — color-coded table (🟡 updated · 🟢 added · 🔴 removed) with reason
- Agent prompt viewer (v1 vs v2 side by side)
- Raw JSON viewer
- Open questions flagged in yellow

---

## Running via n8n (Workflow UI)

```bash
# Start n8n
docker compose up -d

# Open in browser
open http://localhost:5678
```

1. Complete the setup screen (create account)
2. Click **Create workflow** → **Import from file**
3. Select `workflows/clara_pipeline.json`
4. Click **Execute workflow** to run Pipeline A+B for `bens_electric`

To run all accounts, trigger the **Run Batch (All Accounts)** node manually.

---

## Retell Setup (Manual Import)

Retell's free tier does not allow programmatic agent creation via API. Follow these steps to deploy an agent manually.

### Step 1 — Create account

Sign up at app.retellai.com (free tier, no credit card required).

### Step 2 — Create a new agent

1. Go to **Agents** → **Create Agent** → **Blank Agent**
2. Set the **Agent Name** — use the `agent_name` field from `agent_spec.json`

### Step 3 — Paste the system prompt

1. Open `outputs/accounts/<account_id>/v2/agent_spec.json`
2. Copy the value of `"system_prompt"`
3. Paste it into Retell's **System Prompt** field

### Step 4 — Configure key settings

From `agent_spec.json` → `call_transfer_protocol` and `key_variables`:

| Retell Field | Value source |
|---|---|
| Agent name | `agent_name` |
| Language | `voice_style.language` (e.g. `en-US`) |
| Transfer phone number | `call_transfer_protocol.transfer_number` |
| Transfer timeout | `call_transfer_protocol.timeout_seconds` |

### Step 5 — Test and activate

Use Retell's built-in test call feature to verify the agent flows correctly, then set to active.

> **API access:** When on a paid plan, the API key is at app.retellai.com → Settings → API Keys. Add `RETELL_API_KEY` to `.env` to enable programmatic agent creation.

---

## Output Format

### `account_memo.json`

```json
{
  "account_id": "bens_electric_solutions",
  "company_name": "Ben's Electric Solutions",
  "business_hours": { "days": "Mon-Fri", "start": "08:00", "end": "17:00", "timezone": "America/Edmonton" },
  "office_address": "123 Main St, Edmonton, AB",
  "services_supported": ["service calls", "EV charger installation"],
  "emergency_definition": ["power outage", "electrical fire"],
  "emergency_routing_rules": { "primary_contact": "Ben", "primary_phone": "...", "fallback_contact": "..." },
  "non_emergency_routing_rules": { "during_hours": "...", "after_hours": "..." },
  "call_transfer_rules": { "timeout_seconds": 60, "if_transfer_fails": "..." },
  "integration_constraints": ["never create sprinkler jobs in ServiceTrade"],
  "after_hours_flow_summary": "...",
  "office_hours_flow_summary": "...",
  "questions_or_unknowns": [],
  "notes": "...",
  "version": "v1"
}
```

### `agent_spec.json`

```json
{
  "agent_name": "Ben's Electric Solutions - Clara Answering Agent",
  "version": "v1",
  "voice_style": { "gender": "female", "tone": "professional_warm", "language": "en-US" },
  "system_prompt": "...",
  "key_variables": { "company_name": "...", "business_hours": {}, "services_supported": [] },
  "call_transfer_protocol": { "transfer_number": "...", "timeout_seconds": 60, "if_transfer_fails": "..." },
  "emergency_routing": {}
}
```

### `changelog.json`

```json
{
  "account_id": "bens_electric_solutions",
  "from_version": "v1",
  "to_version": "v2",
  "total_changes": 4,
  "changes": [
    {
      "field": "business_hours.timezone",
      "change_type": "updated",
      "old_value": null,
      "new_value": "America/Edmonton",
      "reason": "Updated based on confirmation in onboarding call"
    }
  ]
}
```

### `batch_summary.json`

```json
{
  "run_at": "2026-03-06T10:00:00",
  "total_accounts": 5,
  "succeeded": 5,
  "failed": 0,
  "success_rate": "100%",
  "accounts": [
    { "folder": "bens_electric", "account_id": "bens_electric_solutions", "status": "OK", "total_changes_v1_to_v2": 4 }
  ]
}
```

---

## Asana Integration

After Pipeline A completes, a task is created:
> **[Clara] Review v1 memo — {Company Name}**
> Lists next steps and any open questions flagged by the LLM.

After Pipeline B completes, a second task is created:
> **[Clara] Review v2 + import agent — {Company Name}**
> Lists changelog count and Retell import instructions.

---

## Known Limitations

- `account_id` is LLM-extracted and may differ slightly from the input folder name
- Groq free tier has per-minute rate limits; the pipeline retries automatically
- Retell agent creation requires manual copy-paste (API requires paid plan)
- Dashboard is static HTML — refresh by re-running the pipeline or running `python dashboard/generate_dashboard.py`

---

## What I Would Improve With Production Access

- **Retell API integration** — auto-create and update agents programmatically
- **Webhook trigger** — n8n listens for new transcript uploads and fires automatically
- **Onboarding form support** — accept structured form submissions as Pipeline B input
- **Confidence scoring** — flag low-confidence LLM extractions for human review
- **Live dashboard** — replace static HTML with a proper server and real-time updates
- **Email/Slack notifications** — notify team when pipeline completes per account
