import json
from pathlib import Path
from datetime import datetime

def deep_diff(v1, v2, path=""):
    # Recursively find differences between two dictionaries
    changes = []

    if isinstance(v1, dict) and isinstance(v2, dict):
        all_keys = set(list(v1.keys()) + list(v2.keys()))
        for key in all_keys:
            full_path = f"{path}.{key}" if path else key

            if key not in v1:
                # Field was added in v2
                changes.append({
                    "field": full_path,
                    "change_type": "added",
                    "old_value": None,
                    "new_value": v2[key],
                    "reason": "New information provided in onboarding call"
                })
            elif key not in v2:
                # Field was removed in v2
                changes.append({
                    "field": full_path,
                    "change_type": "removed",
                    "old_value": v1[key],
                    "new_value": None,
                    "reason": "Not confirmed or mentioned in onboarding call"
                })
            elif v1[key] != v2[key]:
                if isinstance(v1[key], dict) and isinstance(v2[key], dict):
                    # Go deeper if both values are dicts
                    changes.extend(deep_diff(v1[key], v2[key], full_path))
                else:
                    # Field was updated
                    changes.append({
                        "field": full_path,
                        "change_type": "updated",
                        "old_value": v1[key],
                        "new_value": v2[key],
                        "reason": "Updated based on confirmation in onboarding call"
                    })
    return changes

def generate_changelog(v1_memo, v2_memo):
    # Find all differences and build changelog
    changes = deep_diff(v1_memo, v2_memo)

    # Skip version and pipeline fields - not meaningful changes
    skip = {"version", "pipeline"}
    meaningful = [c for c in changes if c["field"] not in skip]

    changelog = {
        "account_id": v2_memo.get("account_id"),
        "company_name": v2_memo.get("company_name"),
        "from_version": "v1",
        "to_version": "v2",
        "generated_at": datetime.utcnow().isoformat(),
        "total_changes": len(meaningful),
        "changes": meaningful
    }
    return changelog

def save_changelog(changelog, account_id):
    # Save changelog as JSON
    output_dir = Path(__file__).parent.parent / "outputs" / "accounts" / account_id / "v2"
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "changelog.json"
    json_path.write_text(json.dumps(changelog, indent=2))
    print(f"[changelog] ✅ Saved to {json_path}")

    # Save changelog as readable markdown
    md_path = Path(__file__).parent.parent / "changelog" / f"{account_id}_changes.md"
    md_path.parent.mkdir(parents=True, exist_ok=True)

    with open(md_path, "w") as f:
        f.write(f"# Changelog: {changelog['company_name']}\n\n")
        f.write(f"**From:** v1 → **To:** v2\n")
        f.write(f"**Total changes:** {changelog['total_changes']}\n\n")
        for c in changelog["changes"]:
            f.write(f"### {c['field']}\n")
            f.write(f"- **Change:** {c['change_type']}\n")
            f.write(f"- **Reason:** {c['reason']}\n")
            f.write(f"- **Before:** `{c['old_value']}`\n")
            f.write(f"- **After:** `{c['new_value']}`\n\n")

    print(f"[changelog] ✅ Saved to {md_path}")