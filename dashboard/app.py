import json
import streamlit as st
from pathlib import Path

OUTPUTS_DIR = Path(__file__).parent.parent / "outputs" / "accounts"

st.set_page_config(
    page_title="Clara Onboarding Dashboard",
    page_icon="🤖",
    layout="wide"
)

st.title("Clara Onboarding Pipeline")
st.caption("Account memo viewer · v1 vs v2 diff · Changelog")


def load_json(path):
    if path.exists():
        return json.loads(path.read_text())
    return None


def get_accounts():
    if not OUTPUTS_DIR.exists():
        return []
    return sorted([d.name for d in OUTPUTS_DIR.iterdir() if d.is_dir()])


accounts = get_accounts()

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Accounts")
    if not accounts:
        st.warning("No accounts found in outputs/")
        st.stop()

    selected = st.radio("Select account", accounts)
    st.divider()
    st.metric("Total accounts", len(accounts))

    v2_count = sum(
        1 for a in accounts
        if (OUTPUTS_DIR / a / "v2" / "account_memo.json").exists()
    )
    st.metric("Onboarding complete (v2)", v2_count)
    st.metric("Demo only (v1)", len(accounts) - v2_count)

# ── Load data ─────────────────────────────────────────────────────────────────
account_path = OUTPUTS_DIR / selected
v1_memo = load_json(account_path / "v1" / "account_memo.json")
v2_memo = load_json(account_path / "v2" / "account_memo.json")
v1_spec = load_json(account_path / "v1" / "agent_spec.json")
v2_spec = load_json(account_path / "v2" / "agent_spec.json")
changelog = load_json(account_path / "v2" / "changelog.json")

company = (v1_memo or v2_memo or {}).get("company_name", selected)
st.header(company)

has_v2 = v2_memo is not None
col1, col2, col3 = st.columns(3)
col1.metric("v1 memo", "✅ Ready" if v1_memo else "❌ Missing")
col2.metric("v2 memo", "✅ Ready" if v2_memo else "⏳ Pending")
col3.metric("Changes", changelog["total_changes"] if changelog else "—")

st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tabs = st.tabs(["Diff Viewer", "Changelog", "Memos", "Agent Spec"])

# ── Tab 1: Diff Viewer ────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("v1 vs v2 — Field Comparison")
    if not v1_memo:
        st.warning("No v1 memo available.")
    elif not v2_memo:
        st.info("v2 not yet generated. Run Pipeline B to see the diff.")
    else:
        fields = sorted(set(list(v1_memo.keys()) + list(v2_memo.keys())) - {"version", "pipeline"})

        changed_fields = [
            f for f in fields
            if v1_memo.get(f) != v2_memo.get(f)
        ]
        unchanged_fields = [f for f in fields if f not in changed_fields]

        show_all = st.toggle("Show unchanged fields", value=False)
        display_fields = fields if show_all else changed_fields

        if not changed_fields:
            st.success("No differences between v1 and v2.")
        else:
            st.caption(f"{len(changed_fields)} changed · {len(unchanged_fields)} unchanged")

        for field in display_fields:
            v1_val = v1_memo.get(field)
            v2_val = v2_memo.get(field)
            changed = v1_val != v2_val

            with st.expander(f"{'🟡 ' if changed else '⚪ '}{field}", expanded=changed):
                c1, c2 = st.columns(2)
                with c1:
                    st.caption("v1 — Demo call")
                    if isinstance(v1_val, (dict, list)):
                        st.json(v1_val)
                    else:
                        st.write(v1_val if v1_val is not None else "_not set_")
                with c2:
                    st.caption("v2 — After onboarding")
                    if isinstance(v2_val, (dict, list)):
                        st.json(v2_val)
                    else:
                        st.write(v2_val if v2_val is not None else "_not set_")

# ── Tab 2: Changelog ──────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Changelog — v1 → v2")
    if not changelog:
        st.info("No changelog yet. Run Pipeline B first.")
    else:
        st.caption(f"Generated: {changelog.get('generated_at', '—')}")

        type_colors = {
            "updated": "🟡",
            "added": "🟢",
            "removed": "🔴",
        }

        filter_type = st.multiselect(
            "Filter by change type",
            ["updated", "added", "removed"],
            default=["updated", "added", "removed"]
        )

        changes = [c for c in changelog.get("changes", []) if c["change_type"] in filter_type]

        if not changes:
            st.info("No changes match the filter.")

        for change in changes:
            icon = type_colors.get(change["change_type"], "⚪")
            with st.expander(f"{icon} {change['field']} ({change['change_type']})", expanded=False):
                st.write(f"**Reason:** {change['reason']}")
                c1, c2 = st.columns(2)
                with c1:
                    st.caption("Before (v1)")
                    st.code(str(change["old_value"]), language=None)
                with c2:
                    st.caption("After (v2)")
                    st.code(str(change["new_value"]), language=None)

# ── Tab 3: Raw Memos ──────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Account Memos")
    m1, m2 = st.columns(2)
    with m1:
        st.caption("v1 — Demo call memo")
        if v1_memo:
            st.json(v1_memo)
        else:
            st.warning("Not available")
    with m2:
        st.caption("v2 — Onboarding memo")
        if v2_memo:
            st.json(v2_memo)
        else:
            st.info("Pending Pipeline B")

    if v1_memo and v1_memo.get("questions_or_unknowns"):
        st.divider()
        st.subheader("Open Questions / Unknowns")
        for q in v1_memo["questions_or_unknowns"]:
            st.warning(q)

# ── Tab 4: Agent Spec ─────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("Retell Agent Spec")
    s1, s2 = st.columns(2)
    with s1:
        st.caption("v1 Agent Spec")
        if v1_spec:
            st.text_area("System Prompt (v1)", v1_spec.get("system_prompt", ""), height=300)
            with st.expander("Full spec JSON"):
                st.json({k: v for k, v in v1_spec.items() if k != "system_prompt"})
        else:
            st.warning("Not available")
    with s2:
        st.caption("v2 Agent Spec")
        if v2_spec:
            st.text_area("System Prompt (v2)", v2_spec.get("system_prompt", ""), height=300)
            with st.expander("Full spec JSON"):
                st.json({k: v for k, v in v2_spec.items() if k != "system_prompt"})
        else:
            st.info("Pending Pipeline B")
