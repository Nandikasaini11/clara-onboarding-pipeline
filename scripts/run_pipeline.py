"""
Main pipeline runner.

Usage (run from project root):
    python scripts/run_pipeline.py --mode batch
    python scripts/run_pipeline.py --mode full --account bens_electric
    python scripts/run_pipeline.py --mode a --account bens_electric
    python scripts/run_pipeline.py --mode b --account bens_electric

Input structure expected:
    inputs/<account_name>/demo_transcript.txt
    inputs/<account_name>/onboarding_transcript.txt
"""

import os
import sys
import json
import argparse
import logging
from pathlib import Path

# Make scripts/ importable regardless of where the runner is called from
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

from transcribe import is_audio_file, transcribe_and_save, AUDIO_EXTENSIONS
from extract_memo import extract_memo, save_memo
from generate_agent import generate_agent_spec, save_agent_spec
from patch_memo import patch_memo, save_memo as save_memo_v2
from changelog import generate_changelog, save_changelog
from supabase_client import save_account_memo, save_agent_spec as db_save_agent, save_changelog as db_save_changelog
from task_tracker import create_pipeline_a_task, create_pipeline_b_task
import importlib.util as _ilu

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
log = logging.getLogger(__name__)

INPUT_DIR = Path(__file__).parent.parent / "inputs"
OUTPUT_DIR = Path(__file__).parent.parent / "outputs" / "accounts"


def resolve_transcript(folder: Path, base_name: str) -> Path:
    """Find transcript .txt or audio file and return a .txt path (transcribing if needed)."""
    txt = folder / f"{base_name}.txt"
    if txt.exists():
        return txt
    for ext in AUDIO_EXTENSIONS:
        audio = folder / f"{base_name}{ext}"
        if audio.exists():
            print(f"[pipeline] Audio file detected: {audio.name} — transcribing with Whisper...")
            return transcribe_and_save(audio)
    raise FileNotFoundError(
        f"No transcript or audio file found for '{base_name}' in {folder}. "
        f"Expected {base_name}.txt or {base_name}.<audio_ext>"
    )


def pipeline_a(account_name: str) -> str:
    """Demo transcript -> v1 memo + v1 agent spec"""
    log.info("=" * 50)
    log.info("PIPELINE A: %s", account_name)
    log.info("=" * 50)

    transcript_path = resolve_transcript(INPUT_DIR / account_name, "demo_transcript")
    transcript = transcript_path.read_text(encoding="utf-8")

    memo = extract_memo(transcript, version="v1")
    account_id = memo.get("account_id") or account_name
    memo["account_id"] = account_id
    save_memo(memo, account_id, "v1")

    spec = generate_agent_spec(memo, "v1")
    save_agent_spec(spec, account_id, "v1")

    save_account_memo(account_id, memo.get("company_name"), "v1", memo)
    db_save_agent(account_id, "v1", spec)

    create_pipeline_a_task(account_id, memo.get("company_name"), memo.get("questions_or_unknowns"))

    log.info("Pipeline A complete for %s", account_id)
    return account_id


def pipeline_b(account_id: str, folder_name: str = None):
    """Onboarding transcript -> v2 memo + v2 agent spec + changelog"""
    log.info("=" * 50)
    log.info("PIPELINE B: %s", account_id)
    log.info("=" * 50)

    v1_path = OUTPUT_DIR / account_id / "v1" / "account_memo.json"
    if not v1_path.exists():
        raise FileNotFoundError(
            f"v1 memo not found at {v1_path}. Run pipeline A first."
        )
    v1_memo = json.loads(v1_path.read_text())

    onboarding_path = resolve_transcript(INPUT_DIR / (folder_name or account_id), "onboarding_transcript")
    onboarding_transcript = onboarding_path.read_text(encoding="utf-8")

    v2_memo = patch_memo(v1_memo, onboarding_transcript)
    v2_memo["account_id"] = account_id
    save_memo_v2(v2_memo, account_id, "v2")

    v2_spec = generate_agent_spec(v2_memo, "v2")
    save_agent_spec(v2_spec, account_id, "v2")

    changelog = generate_changelog(v1_memo, v2_memo)
    save_changelog(changelog, account_id)

    save_account_memo(account_id, v2_memo.get("company_name"), "v2", v2_memo)
    db_save_agent(account_id, "v2", v2_spec)
    db_save_changelog(account_id, "v1", "v2", changelog)

    create_pipeline_b_task(account_id, v2_memo.get("company_name"), changelog.get("total_changes", 0))

    log.info("Pipeline B complete for %s", account_id)


def refresh_dashboard():
    spec = _ilu.spec_from_file_location(
        "generate_dashboard",
        Path(__file__).parent.parent / "dashboard" / "generate_dashboard.py"
    )
    if spec:
        mod = _ilu.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.generate()


def run_full(account_name: str):
    account_id = pipeline_a(account_name)
    import time; time.sleep(5)
    pipeline_b(account_id, folder_name=account_name)
    refresh_dashboard()


def run_batch():
    from datetime import datetime

    accounts = [d.name for d in INPUT_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")]
    log.info("Batch mode: found %d account(s): %s", len(accounts), accounts)

    results = {}
    for account in sorted(accounts):
        try:
            run_full(account)
            results[account] = "OK"
        except Exception as e:
            log.error("Failed for %s: %s", account, e)
            results[account] = f"FAILED: {e}"

    ok = [a for a, s in results.items() if s == "OK"]
    failed = [a for a, s in results.items() if s != "OK"]

    # Collect per-account change counts
    account_details = []
    for folder_name, status in results.items():
        # Try to find the account_id from v1 memo (may differ from folder name)
        account_id = folder_name
        for d in OUTPUT_DIR.iterdir():
            memo_path = d / "v1" / "account_memo.json"
            if memo_path.exists():
                try:
                    m = json.loads(memo_path.read_text())
                    # Match by folder name heuristic
                    if folder_name.replace("_", "") in (m.get("account_id") or "").replace("_", ""):
                        account_id = m.get("account_id", folder_name)
                except Exception:
                    pass

        changelog_path = OUTPUT_DIR / account_id / "v2" / "changelog.json"
        changes = 0
        if changelog_path.exists():
            try:
                changes = json.loads(changelog_path.read_text()).get("total_changes", 0)
            except Exception:
                pass

        account_details.append({
            "folder": folder_name,
            "account_id": account_id,
            "status": status,
            "total_changes_v1_to_v2": changes,
        })

    summary = {
        "run_at": datetime.utcnow().isoformat(),
        "total_accounts": len(accounts),
        "succeeded": len(ok),
        "failed": len(failed),
        "success_rate": f"{round(len(ok)/len(accounts)*100)}%" if accounts else "0%",
        "accounts": account_details,
    }

    summary_path = Path(__file__).parent.parent / "outputs" / "batch_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2))

    log.info("\n=== BATCH SUMMARY ===")
    log.info("  Total:     %d", len(accounts))
    log.info("  Succeeded: %d", len(ok))
    log.info("  Failed:    %d", len(failed))
    for acc, status in results.items():
        log.info("  %-30s %s", acc, status)
    log.info("  Summary saved to %s", summary_path)

    refresh_dashboard()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clara Onboarding Pipeline")
    parser.add_argument(
        "--mode",
        choices=["a", "b", "full", "batch"],
        default="full",
        help="a=demo only, b=onboarding only, full=both, batch=all accounts",
    )
    parser.add_argument("--account", type=str, help="Account folder name (required for a/b/full)")
    args = parser.parse_args()

    if args.mode in ("a", "b", "full") and not args.account:
        parser.error("--account is required for modes a, b, full")

    try:
        if args.mode == "a":
            pipeline_a(args.account)
        elif args.mode == "b":
            pipeline_b(args.account)
        elif args.mode == "full":
            run_full(args.account)
        elif args.mode == "batch":
            run_batch()
    except Exception as e:
        log.error("Pipeline failed: %s", e)
        sys.exit(1)
