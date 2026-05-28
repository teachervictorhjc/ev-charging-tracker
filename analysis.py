import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def records_to_df(records: list[dict]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)
    df["charge_start"] = pd.to_datetime(df["charge_start"], errors="coerce")
    df["charge_end"] = pd.to_datetime(df["charge_end"], errors="coerce")

    # 充電時長（分鐘）
    df["charge_duration_min"] = (
        (df["charge_end"] - df["charge_start"]).dt.total_seconds() / 60
    ).round(1)

    # 充電費用
    df["charge_cost"] = (df["actual_kwh"] * df["charge_rate"]).round(2)

    # 能耗 kWh/100km（以上次充電後里程為分母）
    df["energy_per_100km"] = df.apply(
        lambda r: round(r["actual_kwh"] / r["last_mileage"] * 100, 2)
        if r["last_mileage"] and r["last_mileage"] > 0
        else None,
        axis=1,
    )

    return df


def build_display_df(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    cols = {
        "vehicle_id": "車號",
        "charge_start": "充電開始",
        "charge_end": "充電結束",
        "charge_duration_min": "充電時長(分)",
        "station_brand": "充電站廠牌",
        "charge_type": "超/慢充",
        "station_name": "站點名稱",
        "charge_gun": "充電槍",
        "start_soc": "開始電量(%)",
        "end_soc": "結束電量(%)",
        "display_kwh": "表顯度數",
        "actual_kwh": "實際度數",
        "charge_rate": "費率(元/度)",
        "charge_cost": "充電費用(元)",
        "energy_per_100km": "能耗(kWh/100km)",
        "current_mileage": "當下里程",
        "last_mileage": "上次後里程",
        "payment_method": "充電付費",
        "parking_payment": "停車付費",
        "parking_fee": "停車費(元)",
    }
    existing = {k: v for k, v in cols.items() if k in df.columns}
    return df[list(existing.keys())].rename(columns=existing)


def build_charts(df: pd.DataFrame):
    if df.empty or len(df) < 1:
        return None

    dates = df["charge_start"].dt.strftime("%m/%d %H:%M")

    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=(
            "能耗趨勢 (kWh/100km)",
            "每次充電費用 (元)",
            "每次充電 SOC 變化 (%)",
            "里程累積",
        ),
        vertical_spacing=0.15,
        horizontal_spacing=0.1,
    )

    # 圖1: 能耗趨勢
    valid_energy = df[df["energy_per_100km"].notna()]
    if not valid_energy.empty:
        e_dates = valid_energy["charge_start"].dt.strftime("%m/%d %H:%M")
        fig.add_trace(
            go.Scatter(
                x=e_dates,
                y=valid_energy["energy_per_100km"],
                mode="lines+markers",
                name="能耗",
                line=dict(color="#2196F3"),
                marker=dict(size=8),
            ),
            row=1, col=1,
        )

    # 圖2: 充電費用
    fig.add_trace(
        go.Bar(
            x=dates,
            y=df["charge_cost"],
            name="費用",
            marker_color="#4CAF50",
        ),
        row=1, col=2,
    )

    # 圖3: SOC 開始/結束
    fig.add_trace(
        go.Bar(x=dates, y=df["start_soc"], name="開始電量", marker_color="#FF9800"),
        row=2, col=1,
    )
    fig.add_trace(
        go.Bar(x=dates, y=df["end_soc"], name="結束電量", marker_color="#8BC34A"),
        row=2, col=1,
    )

    # 圖4: 里程累積
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=df["current_mileage"],
            mode="lines+markers",
            name="累積里程",
            line=dict(color="#9C27B0"),
            marker=dict(size=8),
        ),
        row=2, col=2,
    )

    fig.update_layout(
        height=700,
        showlegend=True,
        title_text="充電能耗分析",
        title_font_size=18,
        barmode="group",
    )
    fig.update_xaxes(tickangle=-30)

    return fig
