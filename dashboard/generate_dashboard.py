"""
Generates a static HTML dashboard from pipeline outputs.
Run: python dashboard/generate_dashboard.py
Then open: dashboard/index.html
"""
import json
from pathlib import Path

OUTPUTS_DIR = Path(__file__).parent.parent / "outputs" / "accounts"
OUT_FILE = Path(__file__).parent / "index.html"


def load_json(path):
    if path.exists():
        return json.loads(path.read_text())
    return None


def get_accounts():
    if not OUTPUTS_DIR.exists():
        return []
    return sorted([d.name for d in OUTPUTS_DIR.iterdir() if d.is_dir()])


def badge(text, color):
    colors = {
        "green": "#22c55e", "yellow": "#eab308",
        "red": "#ef4444", "gray": "#6b7280", "blue": "#3b82f6"
    }
    bg = colors.get(color, "#6b7280")
    return f'<span style="background:{bg};color:#fff;padding:2px 8px;border-radius:12px;font-size:12px;font-weight:600">{text}</span>'


def render_value(val):
    if val is None:
        return '<span style="color:#6b7280;font-style:italic">not set</span>'
    if isinstance(val, (dict, list)):
        return f'<pre style="background:#1e293b;color:#e2e8f0;padding:8px;border-radius:6px;font-size:12px;overflow:auto;max-height:200px">{json.dumps(val, indent=2)}</pre>'
    return f'<span>{val}</span>'


def render_account(account_id):
    path = OUTPUTS_DIR / account_id
    v1 = load_json(path / "v1" / "account_memo.json")
    v2 = load_json(path / "v2" / "account_memo.json")
    v1_spec = load_json(path / "v1" / "agent_spec.json")
    v2_spec = load_json(path / "v2" / "agent_spec.json")
    changelog = load_json(path / "v2" / "changelog.json")

    company = (v1 or v2 or {}).get("company_name", account_id)
    has_v2 = v2 is not None
    total_changes = changelog["total_changes"] if changelog else 0

    # Diff rows
    diff_rows = ""
    if v1 and v2:
        all_fields = sorted(set(list(v1.keys()) + list(v2.keys())) - {"version", "pipeline"})
        for field in all_fields:
            v1_val = v1.get(field)
            v2_val = v2.get(field)
            changed = v1_val != v2_val
            row_bg = "#1e3a2f" if changed else "transparent"
            indicator = "🟡" if changed else "⚪"
            diff_rows += f"""
            <tr style="background:{row_bg};border-bottom:1px solid #334155">
              <td style="padding:8px 12px;font-weight:500;color:#cbd5e1;white-space:nowrap">{indicator} {field}</td>
              <td style="padding:8px 12px;font-size:13px">{render_value(v1_val)}</td>
              <td style="padding:8px 12px;font-size:13px">{render_value(v2_val)}</td>
            </tr>"""

    # Changelog rows
    changelog_rows = ""
    if changelog:
        type_colors = {"updated": "yellow", "added": "green", "removed": "red"}
        type_icons = {"updated": "🟡", "added": "🟢", "removed": "🔴"}
        for c in changelog.get("changes", []):
            ct = c["change_type"]
            changelog_rows += f"""
            <tr style="border-bottom:1px solid #334155">
              <td style="padding:8px 12px">{type_icons.get(ct,'⚪')} {badge(ct, type_colors.get(ct,'gray'))}</td>
              <td style="padding:8px 12px;color:#94a3b8;font-family:monospace;font-size:13px">{c['field']}</td>
              <td style="padding:8px 12px;font-size:12px;color:#94a3b8">{c['reason']}</td>
              <td style="padding:8px 12px;font-size:12px"><del style="color:#ef4444">{c['old_value']}</del></td>
              <td style="padding:8px 12px;font-size:12px;color:#22c55e">{c['new_value']}</td>
            </tr>"""

    # Questions
    questions_html = ""
    if v1 and v1.get("questions_or_unknowns"):
        qs = "".join(f'<li style="color:#fbbf24;margin:4px 0">{q}</li>' for q in v1["questions_or_unknowns"])
        questions_html = f'<div style="background:#1c1a0a;border-left:4px solid #eab308;padding:12px 16px;border-radius:6px;margin-top:12px"><strong style="color:#eab308">⚠️ Open Questions</strong><ul style="margin:8px 0 0 16px;padding:0">{qs}</ul></div>'

    v1_prompt = (v1_spec or {}).get("system_prompt", "Not available")
    v2_prompt = (v2_spec or {}).get("system_prompt", "Not available")

    return f"""
    <div class="account-card" id="{account_id}" style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;margin-bottom:24px;overflow:hidden">
      <div style="background:#1e293b;padding:16px 24px;display:flex;align-items:center;gap:12px;cursor:pointer" onclick="toggleCard('{account_id}')">
        <span style="font-size:20px">🤖</span>
        <div style="flex:1">
          <div style="font-size:18px;font-weight:700;color:#f1f5f9">{company}</div>
          <div style="font-size:12px;color:#64748b;font-family:monospace">{account_id}</div>
        </div>
        <div style="display:flex;gap:8px;align-items:center">
          {badge('v1 ✅', 'green') if v1 else badge('v1 ❌', 'red')}
          {badge('v2 ✅', 'green') if has_v2 else badge('v2 pending', 'gray')}
          {badge(f'{total_changes} changes', 'blue') if total_changes else ''}
        </div>
        <span class="chevron" id="chevron-{account_id}" style="color:#64748b;font-size:18px">▼</span>
      </div>

      <div class="card-body" id="body-{account_id}" style="display:none;padding:24px">
        {questions_html}

        <!-- Tabs -->
        <div style="display:flex;gap:0;border-bottom:2px solid #1e293b;margin-bottom:16px;margin-top:16px">
          <button class="tab-btn active" onclick="showTab('{account_id}','diff')" id="tab-{account_id}-diff" style="padding:8px 20px;background:none;border:none;color:#38bdf8;font-weight:600;cursor:pointer;border-bottom:2px solid #38bdf8;margin-bottom:-2px">Diff Viewer</button>
          <button class="tab-btn" onclick="showTab('{account_id}','changelog')" id="tab-{account_id}-changelog" style="padding:8px 20px;background:none;border:none;color:#64748b;cursor:pointer">Changelog</button>
          <button class="tab-btn" onclick="showTab('{account_id}','prompts')" id="tab-{account_id}-prompts" style="padding:8px 20px;background:none;border:none;color:#64748b;cursor:pointer">Agent Prompts</button>
          <button class="tab-btn" onclick="showTab('{account_id}','raw')" id="tab-{account_id}-raw" style="padding:8px 20px;background:none;border:none;color:#64748b;cursor:pointer">Raw JSON</button>
        </div>

        <!-- Diff Tab -->
        <div id="panel-{account_id}-diff">
          {"<p style='color:#64748b'>Run Pipeline B to see the diff.</p>" if not has_v2 else f'''
          <table style="width:100%;border-collapse:collapse">
            <thead>
              <tr style="border-bottom:2px solid #334155">
                <th style="text-align:left;padding:8px 12px;color:#94a3b8;width:180px">Field</th>
                <th style="text-align:left;padding:8px 12px;color:#94a3b8">v1 — Demo call</th>
                <th style="text-align:left;padding:8px 12px;color:#94a3b8">v2 — After onboarding</th>
              </tr>
            </thead>
            <tbody>{diff_rows}</tbody>
          </table>'''}
        </div>

        <!-- Changelog Tab -->
        <div id="panel-{account_id}-changelog" style="display:none">
          {"<p style='color:#64748b'>No changelog yet.</p>" if not changelog else f'''
          <p style="color:#94a3b8;margin-bottom:12px">Generated: {changelog.get("generated_at","—")} · {total_changes} total changes</p>
          <table style="width:100%;border-collapse:collapse">
            <thead>
              <tr style="border-bottom:2px solid #334155">
                <th style="text-align:left;padding:8px 12px;color:#94a3b8">Type</th>
                <th style="text-align:left;padding:8px 12px;color:#94a3b8">Field</th>
                <th style="text-align:left;padding:8px 12px;color:#94a3b8">Reason</th>
                <th style="text-align:left;padding:8px 12px;color:#94a3b8">Before</th>
                <th style="text-align:left;padding:8px 12px;color:#94a3b8">After</th>
              </tr>
            </thead>
            <tbody>{changelog_rows}</tbody>
          </table>'''}
        </div>

        <!-- Prompts Tab -->
        <div id="panel-{account_id}-prompts" style="display:none">
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
            <div>
              <div style="font-weight:600;color:#94a3b8;margin-bottom:8px">v1 System Prompt</div>
              <textarea readonly style="width:100%;height:400px;background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:8px;padding:12px;font-size:12px;font-family:monospace;resize:vertical">{v1_prompt}</textarea>
            </div>
            <div>
              <div style="font-weight:600;color:#94a3b8;margin-bottom:8px">v2 System Prompt</div>
              <textarea readonly style="width:100%;height:400px;background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:8px;padding:12px;font-size:12px;font-family:monospace;resize:vertical">{"Not generated yet — run Pipeline B" if not v2_spec else v2_prompt}</textarea>
            </div>
          </div>
        </div>

        <!-- Raw JSON Tab -->
        <div id="panel-{account_id}-raw" style="display:none">
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
            <div>
              <div style="font-weight:600;color:#94a3b8;margin-bottom:8px">v1 Memo</div>
              <pre style="background:#1e293b;color:#e2e8f0;padding:12px;border-radius:8px;font-size:12px;overflow:auto;max-height:500px">{json.dumps(v1, indent=2) if v1 else "Not available"}</pre>
            </div>
            <div>
              <div style="font-weight:600;color:#94a3b8;margin-bottom:8px">v2 Memo</div>
              <pre style="background:#1e293b;color:#e2e8f0;padding:12px;border-radius:8px;font-size:12px;overflow:auto;max-height:500px">{json.dumps(v2, indent=2) if v2 else "Not generated yet"}</pre>
            </div>
          </div>
        </div>
      </div>
    </div>"""


def generate():
    accounts = get_accounts()
    total = len(accounts)
    v2_count = sum(1 for a in accounts if (OUTPUTS_DIR / a / "v2" / "account_memo.json").exists())

    accounts_html = "\n".join(render_account(a) for a in accounts) if accounts else \
        '<p style="color:#64748b;text-align:center;padding:40px">No accounts found. Run the pipeline first.</p>'

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Clara Onboarding Dashboard</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #020617; color: #e2e8f0; min-height: 100vh; }}
    .tab-btn:hover {{ color: #e2e8f0 !important; }}
  </style>
</head>
<body>
  <div style="max-width:1400px;margin:0 auto;padding:32px 24px">

    <!-- Header -->
    <div style="margin-bottom:32px">
      <h1 style="font-size:28px;font-weight:800;color:#f1f5f9">🤖 Clara Onboarding Dashboard</h1>
      <p style="color:#64748b;margin-top:4px">Account memo viewer · v1 vs v2 diff · Changelog</p>
    </div>

    <!-- Summary metrics -->
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:32px">
      <div style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:20px">
        <div style="font-size:32px;font-weight:800;color:#38bdf8">{total}</div>
        <div style="color:#64748b;font-size:14px;margin-top:4px">Total Accounts</div>
      </div>
      <div style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:20px">
        <div style="font-size:32px;font-weight:800;color:#22c55e">{v2_count}</div>
        <div style="color:#64748b;font-size:14px;margin-top:4px">Onboarding Complete (v2)</div>
      </div>
      <div style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:20px">
        <div style="font-size:32px;font-weight:800;color:#eab308">{total - v2_count}</div>
        <div style="color:#64748b;font-size:14px;margin-top:4px">Demo Only (v1)</div>
      </div>
    </div>

    <!-- Accounts -->
    {accounts_html}

  </div>

  <script>
    function toggleCard(id) {{
      const body = document.getElementById('body-' + id);
      const chevron = document.getElementById('chevron-' + id);
      const open = body.style.display !== 'none';
      body.style.display = open ? 'none' : 'block';
      chevron.textContent = open ? '▼' : '▲';
    }}

    function showTab(accountId, tabName) {{
      const panels = ['diff', 'changelog', 'prompts', 'raw'];
      panels.forEach(p => {{
        const panel = document.getElementById('panel-' + accountId + '-' + p);
        const btn = document.getElementById('tab-' + accountId + '-' + p);
        if (panel) panel.style.display = p === tabName ? 'block' : 'none';
        if (btn) {{
          btn.style.color = p === tabName ? '#38bdf8' : '#64748b';
          btn.style.borderBottom = p === tabName ? '2px solid #38bdf8' : 'none';
          btn.style.marginBottom = p === tabName ? '-2px' : '0';
        }}
      }});
    }}

    // Auto-open first account
    const firstCard = document.querySelector('.account-card');
    if (firstCard) toggleCard(firstCard.id);
  </script>
</body>
</html>"""

    OUT_FILE.write_text(html)
    print(f"✅ Dashboard generated: {OUT_FILE}")
    print(f"   Open in browser: open {OUT_FILE}")


if __name__ == "__main__":
    generate()
