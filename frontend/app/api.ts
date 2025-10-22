
export const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export async function fetchOverview() {
  const res = await fetch(`${API_BASE}/reports/overview`);
  return await res.json();
}

export async function askNLQ(question: string) {
  const res = await fetch(`${API_BASE}/nlq/query`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({question})
  });
  return await res.json();
}

export async function importCSV(file: File) {
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch(`${API_BASE}/import/csv`, { method: "POST", body: fd });
  return await res.json();
}

export async function uploadReceipt(file: File, opts: {vendor?: string, date?: string, note?: string} = {}) {
  const fd = new FormData();
  fd.append("file", file);
  if (opts.vendor) fd.append("vendor", opts.vendor);
  if (opts.date) fd.append("date", opts.date);
  if (opts.note) fd.append("note", opts.note);
  const res = await fetch(`${API_BASE}/receipts/upload`, { method: "POST", body: fd });
  return await res.json();
}
