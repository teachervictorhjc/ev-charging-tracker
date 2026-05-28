"""
將 EBC-0289_20250820.xlsx 的 EBC-0289 工作表批量匯入 Supabase。
執行一次即可，重複執行會重複插入。
"""
import openpyxl
from dotenv import load_dotenv
from database import insert_record

load_dotenv()


def safe_float(val):
    try:
        v = float(val)
        return v if v == v else None  # NaN check
    except (TypeError, ValueError):
        return None


def safe_soc(val):
    """SOC 在 Excel 中為小數（0.27 = 27%），轉回整數百分比。"""
    v = safe_float(val)
    if v is None:
        return None
    return round(v * 100, 1) if v <= 1.5 else round(v, 1)


def parse_row(row) -> dict | None:
    # Col 0: charge_start（datetime）
    charge_start = row[0]
    if charge_start is None:
        return None

    # charge_start 轉字串
    if hasattr(charge_start, "strftime"):
        charge_start_str = charge_start.strftime("%Y-%m-%d %H:%M")
    else:
        charge_start_str = str(charge_start)[:16]

    # charge_end: col 1
    charge_end = row[1]
    if hasattr(charge_end, "strftime"):
        charge_end_str = charge_end.strftime("%Y-%m-%d %H:%M")
    elif charge_end is not None:
        charge_end_str = str(charge_end)[:16]
    else:
        charge_end_str = None

    actual_kwh = safe_float(row[12])
    charge_rate = safe_float(row[13])

    return {
        "vehicle_id":      "EBC-0289",
        "charge_start":    charge_start_str,
        "charge_end":      charge_end_str,
        "station_brand":   str(row[4]).strip() if row[4] else None,
        "charge_type":     str(row[5]).strip() if row[5] else None,
        "station_name":    str(row[7]).strip() if row[7] else None,
        "charge_gun":      str(row[8]).strip() if row[8] else None,
        "start_soc":       safe_soc(row[9]),
        "end_soc":         safe_soc(row[10]),
        "display_kwh":     safe_float(row[11]),
        "actual_kwh":      actual_kwh,
        "charge_rate":     charge_rate,
        "current_mileage": safe_float(row[15]),
        "payment_method":  str(row[16]).strip() if row[16] else None,
        "parking_payment": str(row[18]).strip() if row[18] else None,
        "parking_fee":     safe_float(row[19]),
        "last_mileage":    safe_float(row[22]),
        "last_kwh":        safe_float(row[23]),
    }


def main():
    wb = openpyxl.load_workbook("EBC-0289_20250820.xlsx", data_only=True)
    ws = wb["EBC-0289"]

    success = 0
    failed = 0
    for i, row in enumerate(ws.iter_rows(min_row=5, values_only=True), start=5):
        if row[0] is None:
            continue
        data = parse_row(row)
        if data is None:
            continue
        try:
            row_id = insert_record(data)
            success += 1
            if success % 20 == 0:
                print(f"  已匯入 {success} 筆...")
        except Exception as e:
            failed += 1
            print(f"  Row {i} 失敗：{e}")

    print(f"\n匯入完成：成功 {success} 筆，失敗 {failed} 筆")


if __name__ == "__main__":
    main()
