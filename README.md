---
title: EV Charging Tracker 電動車充電紀錄
emoji: ⚡
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.15.0
app_file: app.py
pinned: false
---

# ⚡ 電動車充電紀錄系統

追蹤電動車充電紀錄，分析能耗與充電費用。資料永久儲存於 [Supabase](https://supabase.com)。

## 功能

- **新增充電紀錄**：記錄每次充電的完整資訊（時間、電量、費用、里程）
- **能耗紀錄查詢**：依車號查看所有充電紀錄明細（含自動計算的充電費用與能耗）
- **充電能耗分析**：能耗趨勢、費用統計、SOC 變化、里程累積圖表

## 輸入欄位

| 欄位 | 說明 |
|------|------|
| 車號 | 車牌號碼（主鍵） |
| 充電開始/結束時間 | 充電時段 |
| 充電站廠牌 | Tesla、中油 EV+ 等 |
| 超/慢充 | 充電類型 |
| 開始/結束電量(%) | SOC 變化 |
| 表顯/實際充電度數 | kWh |
| 充電費率 | 元/度 |
| 充電當下里程 | km |
| 付費方式 | 充電與停車 |
| 上次充電後里程 | 用於計算能耗 |

## Supabase 資料庫設定

### 1. 建立 Supabase 專案

前往 [supabase.com](https://supabase.com) 建立免費專案。

### 2. 建立資料表

在 Supabase Dashboard → SQL Editor 執行以下 SQL：

```sql
CREATE TABLE charging_records (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vehicle_id      TEXT    NOT NULL,
    charge_start    TEXT,
    charge_end      TEXT,
    station_brand   TEXT,
    charge_type     TEXT,
    station_name    TEXT,
    charge_gun      TEXT,
    start_soc       FLOAT,
    end_soc         FLOAT,
    display_kwh     FLOAT,
    actual_kwh      FLOAT,
    charge_rate     FLOAT,
    current_mileage FLOAT,
    payment_method  TEXT,
    parking_payment TEXT,
    parking_fee     FLOAT,
    last_mileage    FLOAT,
    last_kwh        FLOAT,
    created_at      TEXT    NOT NULL
);

-- 啟用 Row Level Security（建議）
ALTER TABLE charging_records ENABLE ROW LEVEL SECURITY;

-- 允許所有操作（使用 service_role key 時不需要，使用 anon key 時需要此規則）
CREATE POLICY "allow_all" ON charging_records FOR ALL USING (true) WITH CHECK (true);
```

### 3. 取得 API 金鑰

Supabase Dashboard → Project Settings → API：
- **Project URL**：複製 `https://xxxx.supabase.co`
- **API Keys**：複製 `anon public` 金鑰（或 `service_role` 金鑰，權限更高）

### 4. 設定環境變數

**本機開發**：複製 `.env.example` 為 `.env` 並填入金鑰：
```
SUPABASE_URL=https://xxxxxxxxxxxxxxxxxxxx.supabase.co
SUPABASE_KEY=your_key_here
```

**HuggingFace Spaces**：在 Space → Settings → Variables and secrets 新增：
- `SUPABASE_URL`
- `SUPABASE_KEY`

## 本機執行

```bash
# 複製並填入 .env 後執行
uv run python app.py
# 開啟 http://127.0.0.1:7860
```

## 技術架構

- **UI**: Gradio 6.x (Blocks)
- **資料庫**: Supabase (PostgreSQL)
- **分析**: pandas + plotly
- **環境**: uv + Python 3.12
