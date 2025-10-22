
# 雲端部署指南（取得可分享網址）

你可以用兩種簡單方式把本專案部署為公開網址：

---

## 方案 A：Render 後端 + Vercel 前端（免費層）

### 步驟 1：把專案上傳到 GitHub
1. 建立一個 GitHub repo（Public）。
2. 將整個 `receipt-finance-mvp/` push 上去。

### 步驟 2：Render 部署後端
1. 到 https://render.com → New + → Web Service → 連結你的 GitHub。
2. 選擇 **rootDir = backend**（如果有 `render.yaml` 會自動帶出）。
3. 建置命令：`pip install -r requirements.txt`
4. 啟動命令：`uvicorn app:app --host 0.0.0.0 --port $PORT`
5. 建置完成後，Render 會給你一個網址，像 `https://receipt-backend.onrender.com`。把它複製起來。

### 步驟 3：Vercel 部署前端
1. 到 https://vercel.com → Add New… → Project → Import 你的 GitHub 專案。
2. 在「Environment Variables」新增：
   - `NEXT_PUBLIC_API_BASE` = **（貼上剛剛的 Render 後端 URL）**
3. 直接 Deploy。完成後你會得到一個前端網址，例如 `https://receipt-finance-web.vercel.app`。

> 若你有 `frontend/vercel.json`，也可以在本地先改好 `NEXT_PUBLIC_API_BASE` 再上傳。

---

## 方案 B：全部交給 Render（前後端各一個 Service）

1. 在專案根目錄已有 `render.yaml`。到 Render → New → Blueprint，選擇你的 repo 的 `render.yaml`。
2. Render 會同時建立兩個服務：
   - **receipt-backend**（Python/FastAPI）
   - **receipt-frontend**（Node/Next.js）
3. 先讓後端完成部署並取得 URL，然後到 **receipt-frontend → Environment**，把 `NEXT_PUBLIC_API_BASE` 改成後端的 URL，重新部署。
4. 完成後，Frontend 服務會提供公開網址，複製並分享即可。

---

## 方案 C：臨時分享（免部署）— 本機穿透連線
若只是短期 Demo，可使用 Cloudflare Tunnel / ngrok 將本機 3000 與 8000 對外：
- ngrok：`ngrok http 3000` 與 `ngrok http 8000`，把 `NEXT_PUBLIC_API_BASE` 改成後端的公開轉址 URL。
- Cloudflare Tunnel：`cloudflared tunnel --url http://localhost:3000`。

---

## 常見問題
- **前端空白或 404**：確定 `NEXT_PUBLIC_API_BASE` 指向可連線的後端 URL，且支援 CORS（MVP 已開放）。
- **CORS 錯誤**：MVP 後端 `CORSMiddleware` 已放行，如果你自定網域仍有問題，請在 `app.py` 中調整 `allow_origins`。

祝上線順利！
