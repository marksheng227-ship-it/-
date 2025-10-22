
"use client";

import React, { useEffect, useState } from "react";
import { fetchOverview, askNLQ, importCSV, uploadReceipt } from "./api";

function Card({title, children}:{title:string, children:React.ReactNode}){
  return <div style={{border:"1px solid #ddd", borderRadius:12, padding:16, background:"#fff"}}>
    <h3 style={{marginTop:0}}>{title}</h3>
    {children}
  </div>
}

export default function Home(){
  const [trend, setTrend] = useState<any[]>([]);
  const [q, setQ] = useState("2025年9月水電多少？比8月多幾%？");
  const [ans, setAns] = useState<any>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    (async () => {
      const data = await fetchOverview();
      setTrend(data.trend || []);
    })();
  }, []);

  async function onAsk(){
    setBusy(true);
    try {
      const data = await askNLQ(q);
      setAns(data);
    } finally {
      setBusy(false);
    }
  }

  async function onImportCSV(e: React.ChangeEvent<HTMLInputElement>){
    const f = e.target.files?.[0];
    if (!f) return;
    const resp = await importCSV(f);
    alert(`匯入 ${resp.imported} 筆`);
    const data = await fetchOverview();
    setTrend(data.trend || []);
  }

  async function onUploadReceipt(e: React.ChangeEvent<HTMLInputElement>){
    const f = e.target.files?.[0];
    if (!f) return;
    const resp = await uploadReceipt(f);
    alert(`已建立收據 #${resp.receipt_id}（猜測金額 ${resp.guess_amount}）`);
    const data = await fetchOverview();
    setTrend(data.trend || []);
  }

  return (
    <div style={{maxWidth:1000, margin:"40px auto", padding:"0 16px", fontFamily:"ui-sans-serif"}}>
      <h1>收據 → 財務洞察（MVP）</h1>
      <p>先匯入範例 CSV，或上傳檔名含金額的圖片（如 <code>電費_8120.jpg</code>），再嘗試自然語言查詢。</p>
      <div style={{display:"grid", gridTemplateColumns:"1fr 1fr", gap:16}}>
        <Card title="動作">
          <div style={{display:"flex", gap:12, alignItems:"center", flexWrap:"wrap"}}>
            <label>匯入 CSV：<input type="file" accept=".csv" onChange={onImportCSV}/></label>
            <label>上傳收據（MVP 假解析）：<input type="file" accept="image/*" onChange={onUploadReceipt}/></label>
          </div>
        </Card>
        <Card title="自然語言查詢">
          <div style={{display:"flex", gap:8}}>
            <input value={q} onChange={e=>setQ(e.target.value)} style={{flex:1, padding:8, borderRadius:8, border:"1px solid #ccc"}}/>
            <button onClick={onAsk} disabled={busy} style={{padding:"8px 12px", borderRadius:8}}>{busy?"分析中...":"送出"}</button>
          </div>
          {ans && <div style={{marginTop:12}}>
            <div><b>答案：</b>{ans.answer}</div>
            {ans.rows && ans.rows.length>0 && (
              <table style={{marginTop:8, width:"100%", borderCollapse:"collapse"}}>
                <thead><tr><th style={{textAlign:"left"}}>月份</th><th style={{textAlign:"right"}}>金額</th></tr></thead>
                <tbody>
                  {ans.rows.map((r:any)=>(
                    <tr key={r.month}>
                      <td>{r.month}</td>
                      <td style={{textAlign:"right"}}>{Math.round(r.amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            <div style={{marginTop:8, fontSize:12, color:"#888"}}>SQL: {ans.sql}</div>
          </div>}
        </Card>
      </div>

      <div style={{marginTop:16}}>
        <Card title="近 12 個月收支概況">
          {trend.length===0 ? <div>尚無資料，請先匯入或上傳。</div> :
            <table style={{width:"100%", borderCollapse:"collapse"}}>
              <thead><tr><th style={{textAlign:"left"}}>月份</th><th style={{textAlign:"right"}}>收入</th><th style={{textAlign:"right"}}>支出</th><th style={{textAlign:"right"}}>淨利</th></tr></thead>
              <tbody>
                {trend.map((t:any)=>(
                  <tr key={t.ym}>
                    <td>{t.ym}</td>
                    <td style={{textAlign:"right"}}>{Math.round(t.revenue)}</td>
                    <td style={{textAlign:"right"}}>{Math.round(t.expense)}</td>
                    <td style={{textAlign:"right"}}>{Math.round(t.profit)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          }
        </Card>
      </div>
    </div>
  );
}
