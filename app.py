import os
import gradio as gr
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from database import insert_record, get_records_by_vehicle
from analysis import records_to_df, build_display_df, build_charts


def _db_status() -> str:
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_KEY", "").strip()
    if url and key:
        return "🟢 Supabase 已設定"
    return "🔴 尚未設定 Supabase（請建立 .env 檔案或在 HF Spaces 設定 Secrets）"

CHARGE_BRANDS = ["特斯拉 Tesla", "中油 EV+", "台電 TBSC", "UPOWER", "eTreego", "Aultra",
                 "NewMi", "U-POWER", "EVOASIS", "其他"]
CHARGE_TYPES = ["超充", "慢充"]
PAYMENT_METHODS = ["信用卡", "APP扣款", "LINE Pay", "街口支付", "現金", "其他"]
PARKING_METHODS = ["免費", "信用卡", "APP扣款", "現金", "月租", "其他"]


def save_record(
    vehicle_id, charge_start, charge_end,
    station_brand, charge_type, station_name, charge_gun,
    start_soc, end_soc, display_kwh, actual_kwh, charge_rate,
    current_mileage, payment_method, parking_payment, parking_fee,
    last_mileage, last_kwh,
):
    if not vehicle_id or not vehicle_id.strip():
        return "❌ 請輸入車號"

    data = {
        "vehicle_id": vehicle_id.strip().upper(),
        "charge_start": charge_start,
        "charge_end": charge_end,
        "station_brand": station_brand,
        "charge_type": charge_type,
        "station_name": station_name,
        "charge_gun": charge_gun,
        "start_soc": start_soc,
        "end_soc": end_soc,
        "display_kwh": display_kwh,
        "actual_kwh": actual_kwh,
        "charge_rate": charge_rate,
        "current_mileage": current_mileage,
        "payment_method": payment_method,
        "parking_payment": parking_payment,
        "parking_fee": parking_fee,
        "last_mileage": last_mileage,
        "last_kwh": last_kwh,
    }

    try:
        row_id = insert_record(data)
        return f"✅ 紀錄儲存成功（ID: {row_id}，車號: {data['vehicle_id']}）"
    except Exception as e:
        return f"❌ 儲存失敗：{e}"


def query_records(vehicle_id):
    if not vehicle_id or not vehicle_id.strip():
        return None, "請輸入車號"

    vid = vehicle_id.strip().upper()
    records = get_records_by_vehicle(vid)
    if not records:
        return None, f"查無車號 {vid} 的充電紀錄"

    df = records_to_df(records)
    display = build_display_df(df)
    return display, f"共找到 {len(records)} 筆紀錄（車號：{vid}）"


def query_analysis(vehicle_id):
    if not vehicle_id or not vehicle_id.strip():
        return None, "請輸入車號"

    vid = vehicle_id.strip().upper()
    records = get_records_by_vehicle(vid)
    if not records:
        return None, f"查無車號 {vid} 的充電紀錄"

    df = records_to_df(records)
    fig = build_charts(df)

    total_kwh = df["actual_kwh"].sum()
    total_cost = df["charge_cost"].sum()
    avg_energy = df["energy_per_100km"].dropna().mean()
    count = len(df)

    summary = (
        f"📊 車號 **{vid}** 統計摘要（共 {count} 次充電）\n"
        f"- 總充電量：{total_kwh:.2f} kWh\n"
        f"- 總充電費用：{total_cost:.0f} 元\n"
        f"- 平均能耗：{avg_energy:.2f} kWh/100km" if avg_energy == avg_energy
        else f"📊 車號 **{vid}** 共 {count} 次充電，請確認里程資料以計算能耗"
    )

    return fig, summary


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


with gr.Blocks(title="EV 充電紀錄") as demo:
    gr.Markdown("# ⚡ 電動車充電紀錄系統")
    gr.Markdown(_db_status())

    with gr.Tabs():
        # ── Tab 1: 新增充電紀錄 ──────────────────────────────
        with gr.Tab("📝 新增充電紀錄"):
            gr.Markdown("### 充電資訊")
            with gr.Row():
                inp_vehicle = gr.Textbox(label="車號 *", placeholder="例：ABC-1234")
                inp_charge_type = gr.Radio(CHARGE_TYPES, label="超/慢充", value="慢充")

            with gr.Row():
                inp_start = gr.Textbox(
                    label="充電開始時間", placeholder="YYYY-MM-DD HH:MM",
                    value=now_str,
                )
                inp_end = gr.Textbox(
                    label="充電結束時間", placeholder="YYYY-MM-DD HH:MM",
                )

            with gr.Row():
                inp_brand = gr.Dropdown(CHARGE_BRANDS, label="充電站廠牌", allow_custom_value=True)
                inp_station = gr.Textbox(label="站點名稱", placeholder="例：信義威秀")
                inp_gun = gr.Textbox(label="充電槍", placeholder="例：01、A2")

            gr.Markdown("### 電量資訊")
            with gr.Row():
                inp_start_soc = gr.Number(label="開始電量 (%)", minimum=0, maximum=100)
                inp_end_soc = gr.Number(label="結束電量 (%)", minimum=0, maximum=100)
                inp_display_kwh = gr.Number(label="表顯充電度數 (kWh)")
                inp_actual_kwh = gr.Number(label="實際充電度數 (kWh)")

            gr.Markdown("### 費用資訊")
            with gr.Row():
                inp_rate = gr.Number(label="充電費率 (元/度)")
                inp_payment = gr.Dropdown(PAYMENT_METHODS, label="充電付費方式", allow_custom_value=True)
                inp_parking_pay = gr.Dropdown(PARKING_METHODS, label="停車付費方式", allow_custom_value=True)
                inp_parking_fee = gr.Number(label="停車費用 (元)", value=0)

            gr.Markdown("### 里程資訊")
            with gr.Row():
                inp_mileage = gr.Number(label="充電當下里程 (km)")
                inp_last_mileage = gr.Number(label="上次充電後行駛里程 (km)")
                inp_last_kwh = gr.Number(label="上次充電後累積度數 (kWh)")

            btn_save = gr.Button("💾 儲存紀錄", variant="primary", size="lg")
            out_msg = gr.Markdown()

            btn_save.click(
                fn=save_record,
                inputs=[
                    inp_vehicle, inp_start, inp_end,
                    inp_brand, inp_charge_type, inp_station, inp_gun,
                    inp_start_soc, inp_end_soc, inp_display_kwh, inp_actual_kwh, inp_rate,
                    inp_mileage, inp_payment, inp_parking_pay, inp_parking_fee,
                    inp_last_mileage, inp_last_kwh,
                ],
                outputs=out_msg,
            )

        # ── Tab 2: 能耗紀錄 ──────────────────────────────────
        with gr.Tab("📋 能耗紀錄"):
            gr.Markdown("### 查詢充電紀錄")
            with gr.Row():
                q_vehicle = gr.Textbox(label="車號", placeholder="例：ABC-1234", scale=3)
                btn_query = gr.Button("🔍 查詢", variant="primary", scale=1)
            q_msg = gr.Markdown()
            q_table = gr.DataFrame(label="充電紀錄明細", interactive=False)

            btn_query.click(
                fn=query_records,
                inputs=q_vehicle,
                outputs=[q_table, q_msg],
            )

        # ── Tab 3: 充電能耗分析 ──────────────────────────────
        with gr.Tab("📈 充電能耗分析"):
            gr.Markdown("### 能耗統計分析")
            with gr.Row():
                a_vehicle = gr.Textbox(label="車號", placeholder="例：ABC-1234", scale=3)
                btn_analyze = gr.Button("📊 分析", variant="primary", scale=1)
            a_summary = gr.Markdown()
            a_chart = gr.Plot(label="能耗分析圖表")

            btn_analyze.click(
                fn=query_analysis,
                inputs=a_vehicle,
                outputs=[a_chart, a_summary],
            )

    gr.Markdown(
        "---\n"
        "*資料永久儲存於 Supabase（PostgreSQL）。"
        "部署至 HuggingFace Spaces 時請在 Space Settings → Secrets 設定 `SUPABASE_URL` 與 `SUPABASE_KEY`。*"
    )


if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft(), server_port=7860)
