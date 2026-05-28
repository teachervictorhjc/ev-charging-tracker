import os
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

_client: Client | None = None


def get_client() -> Client:
    global _client
    if _client is None:
        url = os.environ.get("SUPABASE_URL", "").strip()
        key = os.environ.get("SUPABASE_KEY", "").strip()
        if not url or not key:
            raise RuntimeError(
                "請設定環境變數 SUPABASE_URL 與 SUPABASE_KEY。\n"
                "本機開發：在專案根目錄建立 .env 檔案。\n"
                "HuggingFace Spaces：在 Space Settings → Variables and secrets 新增。"
            )
        _client = create_client(url, key)
    return _client


TABLE = "charging_records"


def insert_record(data: dict) -> int:
    data["created_at"] = datetime.now().isoformat(timespec="seconds")
    resp = get_client().table(TABLE).insert(data).execute()
    return resp.data[0]["id"]


def get_records_by_vehicle(vehicle_id: str) -> list[dict]:
    resp = (
        get_client()
        .table(TABLE)
        .select("*")
        .eq("vehicle_id", vehicle_id)
        .order("charge_start")
        .execute()
    )
    return resp.data
