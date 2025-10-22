
# 收據 → 財務洞察（MVP）

免發票零售的入門版系統：匯入 CSV 或上傳「檔名含金額」的圖片（MVP 假解析），即可看到月度收支概況，並用自然語言提出查詢（極簡 NL→SQL）。

> ⚠️ 這是**可跑的最小雛型**，重點在端到端流程。之後可替換：OCR、智慧分類、真實 NL→SQL、權限、多店等。

## 一、快速開始（開發模式）

### 後端（FastAPI + SQLite）
```bash
cd backend
python -m venv .venv && . .venv/bin/activate  # Windows 用 .venv\\Scripts\\activate
pip install -r requirements.txt
python load_seed.py       # 載入範例資料
./run.sh                  # 或：uvicorn app:app --host 0.0.0.0 --port 8000 --reload
# API 健康檢查：http://localhost:8000/health
```

### 前端（Next.js）
```bash
cd frontend
# 安裝依賴（若在校園機器不能裝，可改用 pnpm/yarn）
npm install
# 開發
NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run dev
# 前端：http://localhost:3000
```

## 二、功能摘要
- 匯入 CSV：`date,vendor,description,amount,direction,account,note`
- 上傳收據：MVP 以檔名抓金額，例如 `電費_8120.jpg`，自動辨識水電/房租/廣告等常見關鍵字。
- 儀表板：近 12 個月 收入/支出/淨利。
- NL 查詢：輸入問題（例如「2025年9月水電多少？」），回傳數字表與 SQL。

## 三、下一步升級（對 Manus 的待辦）
- 接上 OCR（tesseract 或雲端）、影像前處理、真實欄位擷取。
- 智慧分類：句向量 + 最近鄰，低信心進覆核佇列。
- 完整會計科目、毛利率、費用率、Top 5、異常偵測。
- Docker 化 / PostgreSQL / 多店與權限、審計日誌。

## 授權
MIT
