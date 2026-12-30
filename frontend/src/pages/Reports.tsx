import { useQuery } from "@tanstack/react-query";
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { api } from "../api";

export default function Reports() {
  const { data: sales } = useQuery({ queryKey: ["salesByDay"], queryFn: () => api.salesByDay({ days: 14 }) });
  const { data: pnl } = useQuery({ queryKey: ["pnl"], queryFn: () => api.pnl({ days: 30 }) });
  return (
    <div className="space-y-6">
      <h1 className="text-2xl">Reports</h1>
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
