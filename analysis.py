import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def records_to_df(records: list[dict]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)
    df["charge_start"] = pd.to_datetime(df["charge_start"], errors="coerce")
    df["charge_end"] = pd.to_datetime(df["charge_end"], errors="coerce")

    df["charge_duration_min"] = (
        (df["charge_end"] - df["charge_start"]).dt.total_seconds() / 60
    ).round(1)
    df["charge_duration_h"] = (df["charge_duration_min"] / 60).round(2)

    df["charge_cost"] = (df["actual_kwh"] * df["charge_rate"]).round(1)

    df["energy_per_100km"] = df.apply(
        lambda r: round(r["actual_kwh"] / r["last_mileage"] * 100, 2)
        if r["last_mileage"] and r["last_mileage"] > 0
        else None,
        axis=1,
    )

    # 站點全名（廠牌 + 站點名）
    df["station_full"] = df.apply(
        lambda r: f"{r.get('station_brand','') or ''} {r.get('station_name','') or ''}".strip(),
        axis=1,
    )

    # SOC 範圍欄位
    df["soc_range"] = df.apply(
        lambda r: f"{int(r['start_soc'])}% → {int(r['end_soc'])}%"
        if pd.notna(r.get("start_soc")) and pd.notna(r.get("end_soc"))
        else "",
        axis=1,
    )

    return df


def build_display_df(df: pd.DataFrame) -> pd.DataFrame:
    """仿 admin 頁面的表格格式：最新排前、欄位精簡、SOC 合併顯示"""
    if df.empty:
        return df

    out = df.copy()

    # 日期格式
    out["日期時間"] = out["charge_start"].dt.strftime("%Y-%m-%d %H:%M")

    col_map = {
        "日期時間":        "日期時間",
        "station_full":    "充電站",
        "charge_type":     "型態",
        "vehicle_id":      "車號",
        "charge_gun":      "充電槍",
        "soc_range":       "SOC",
        "actual_kwh":      "實際度數(kWh)",
        "charge_cost":     "費用(元)",
        "energy_per_100km":"能耗(kWh/100km)",
        "current_mileage": "里程(km)",
        "last_mileage":    "行駛(km)",
        "charge_rate":     "費率(元/度)",
        "charge_duration_h":"充電時長(h)",
        "payment_method":  "充電付費",
        "parking_fee":     "停車費(元)",
    }

    existing = [c for c in col_map if c in out.columns or c == "日期時間"]
    result = out[existing].rename(columns=col_map)

    # 最新排前
    result = result.sort_values("日期時間", ascending=False).reset_index(drop=True)
    return result


def build_charts(df: pd.DataFrame):
    """仿 charging 頁面：超慢充比例、站點排行、能耗趨勢、每月費用"""
    if df.empty or len(df) < 1:
        return None

    # ── 圖1：超充 vs 慢充（圓餅）────────────────────────────
    type_group = df.groupby("charge_type").agg(
        count=("actual_kwh", "count"),
        kwh=("actual_kwh", "sum"),
        cost=("charge_cost", "sum"),
    ).reset_index()

    colors_pie = {"超充": "#E53935", "慢充": "#1E88E5"}
    pie_colors = [colors_pie.get(t, "#78909C") for t in type_group["charge_type"]]
    pie_labels = [
        f"{row['charge_type']} ({int(row['count'])}次)<br>{row['kwh']:.1f} kWh・NT${row['cost']:.0f}"
        for _, row in type_group.iterrows()
    ]

    # ── 圖2：站點排行 kWh（橫條）────────────────────────────
    station_group = (
        df.groupby("station_full")
        .agg(total_kwh=("actual_kwh", "sum"), count=("actual_kwh", "count"))
        .reset_index()
        .sort_values("total_kwh", ascending=True)
        .tail(10)
    )

    # ── 圖3：能耗趨勢 kWh/100km（折線）────────────────────────
    # 過濾離群值：行駛里程 < 15km 的資料能耗計算不具代表性
    valid_e = (
        df[df["energy_per_100km"].notna() & (df["last_mileage"] >= 15)]
        .sort_values("charge_start")
    )
    e_dates = valid_e["charge_start"].dt.strftime("%m/%d")

    # ── 圖4：每月充電費用（長條）────────────────────────────
    df_month = df.copy()
    df_month["month"] = df_month["charge_start"].dt.strftime("%Y-%m")
    month_group = (
        df_month.groupby("month")
        .agg(cost=("charge_cost", "sum"), kwh=("actual_kwh", "sum"))
        .reset_index()
        .sort_values("month")
    )

    # ── 組合成 2×2 子圖 ──────────────────────────────────────
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            "超充 vs 慢充",
            "站點排行 (kWh)",
            "能耗趨勢 (kWh/100km)",
            "每月充電費用 (元)",
        ),
        specs=[
            [{"type": "pie"}, {"type": "bar"}],
            [{"type": "scatter"}, {"type": "bar"}],
        ],
        vertical_spacing=0.18,
        horizontal_spacing=0.12,
    )

    # 圖1: 圓餅
    fig.add_trace(
        go.Pie(
            labels=pie_labels,
            values=type_group["kwh"],
            hole=0.55,
            marker=dict(colors=pie_colors),
            textinfo="percent",
            showlegend=True,
        ),
        row=1, col=1,
    )

    # 圖2: 站點橫條
    fig.add_trace(
        go.Bar(
            x=station_group["total_kwh"],
            y=station_group["station_full"],
            orientation="h",
            marker_color="#E53935",
            text=station_group.apply(
                lambda r: f"{r['total_kwh']:.1f} kWh ({int(r['count'])}次)", axis=1
            ),
            textposition="outside",
            showlegend=False,
        ),
        row=1, col=2,
    )

    # 圖3: 能耗折線
    if not valid_e.empty:
        fig.add_trace(
            go.Scatter(
                x=e_dates,
                y=valid_e["energy_per_100km"],
                mode="lines+markers",
                name="能耗",
                line=dict(color="#1E88E5", width=2),
                marker=dict(size=7),
                showlegend=False,
            ),
            row=2, col=1,
        )

    # 圖4: 月費用長條
    fig.add_trace(
        go.Bar(
            x=month_group["month"],
            y=month_group["cost"],
            marker_color="#43A047",
            text=month_group["cost"].apply(lambda v: f"NT${v:.0f}"),
            textposition="outside",
            showlegend=False,
        ),
        row=2, col=2,
    )

    fig.update_layout(
        height=750,
        showlegend=True,
        title_text="充電能耗分析",
        title_font_size=18,
        legend=dict(orientation="v", x=0.48, y=0.95),
        margin=dict(t=80, b=40),
    )
    # 資料多時能耗折線只顯示月份刻度，避免 X 軸擠滿
    if len(valid_e) > 30:
        fig.update_xaxes(row=2, col=1, nticks=12, tickangle=-30)
    else:
        fig.update_xaxes(tickangle=-20)
    fig.update_yaxes(row=1, col=2, tickfont=dict(size=11))

    return fig
