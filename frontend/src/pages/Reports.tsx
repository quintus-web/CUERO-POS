import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { api } from "../api";
import { toast } from "sonner";

export default function Reports() {
  const [reportDate, setReportDate] = useState(new Date().toLocaleDateString("en-CA"));
  const [downloading, setDownloading] = useState(false);
  const { data: sales } = useQuery({ queryKey: ["salesByDay"], queryFn: () => api.salesByDay({ days: 14 }) });
  const { data: pnl } = useQuery({ queryKey: ["pnl"], queryFn: () => api.pnl({ days: 30 }) });
  async function downloadDailyReport() {
    setDownloading(true);
    try {
      const blob = await api.dailyPdf(reportDate);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `jirani-pay-daily-${reportDate}.pdf`;
      link.click();
      URL.revokeObjectURL(url);
    } catch { toast.error("Could not generate the daily report. Check your connection and try again."); }
    finally { setDownloading(false); }
  }
  return (
    <div className="space-y-6">
      <h1 className="text-2xl">Reports</h1>
      <div className="card flex flex-wrap items-end gap-3">
        <label className="space-y-1"><span className="label">Daily PDF date</span><input className="input" type="date" value={reportDate} onChange={e=>setReportDate(e.target.value)} /></label>
        <button className="btn-primary" disabled={downloading || !reportDate} onClick={downloadDailyReport}>{downloading ? "Preparing report…" : "Download daily PDF"}</button>
      </div>
      <div className="card">
        <h2 className="text-lg mb-3">Sales Last 14 Days</h2>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={sales || []}>
            <XAxis dataKey="day" tickFormatter={(v) => new Date(v).toLocaleDateString()} />
            <YAxis />
            <Tooltip />
            <Line type="monotone" dataKey="total" stroke="#4f46e5" strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="card">
        <h2 className="text-lg mb-3">Profit & Loss (30 days)</h2>
        {pnl && (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            {Object.entries(pnl).map(([k, v]) => (
              <div key={k} className="bg-slate-50 rounded p-3">
                <div className="text-xs text-slate-500 uppercase">{k.replace("_", " ")}</div>
                <div className="text-lg font-bold">KES {Number(v).toLocaleString()}</div>
              </div>
            ))}
          </div>
        )}
      </div>
      <div className="card">
        <h2 className="text-lg mb-3">Transactions by Day</h2>
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={sales || []}>
            <XAxis dataKey="day" tickFormatter={(v) => new Date(v).toLocaleDateString()} />
            <YAxis />
            <Tooltip />
            <Bar dataKey="count" fill="#10b981" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
