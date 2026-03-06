import os
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()

_client = None

def get_client():
    global _client
    if _client is None:
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_ANON_KEY")
        if not url or not key:
            raise EnvironmentError("SUPABASE_URL and SUPABASE_ANON_KEY must be set in .env")
        _client = create_client(url, key)
    return _client


def save_account_memo(account_id, company_name, version, memo):
    try:
        supabase = get_client()
        supabase.table("account_memos").upsert(
            {"account_id": account_id, "company_name": company_name, "version": version, "memo": memo},
            on_conflict="account_id,version",
        ).execute()
        print(f"[Supabase] ✅ Saved memo: {account_id} {version}")
    except Exception as e:
        print(f"[Supabase] ⚠️  Could not save memo for {account_id} {version}: {e}")


def save_agent_spec(account_id, version, spec):
    try:
        supabase = get_client()
        supabase.table("agent_specs").upsert(
            {"account_id": account_id, "version": version, "spec": spec},
            on_conflict="account_id,version",
        ).execute()
        print(f"[Supabase] ✅ Saved agent spec: {account_id} {version}")
    except Exception as e:
        print(f"[Supabase] ⚠️  Could not save agent spec for {account_id} {version}: {e}")


def save_changelog(account_id, from_version, to_version, changes):
    try:
        supabase = get_client()
        supabase.table("changelogs").upsert(
            {"account_id": account_id, "from_version": from_version, "to_version": to_version, "changes": changes},
            on_conflict="account_id,from_version,to_version",
        ).execute()
        print(f"[Supabase] ✅ Saved changelog: {account_id} {from_version}->{to_version}")
    except Exception as e:
        print(f"[Supabase] ⚠️  Could not save changelog for {account_id}: {e}")


def get_latest_memo(account_id):
    try:
        supabase = get_client()
        result = (
            supabase.table("account_memos")
            .select("*")
            .eq("account_id", account_id)
            .order("id", desc=True)
            .limit(1)
            .execute()
        )
        if result.data:
            return result.data[0]
    except Exception as e:
        print(f"[Supabase] ⚠️  Could not fetch memo for {account_id}: {e}")
    return None
