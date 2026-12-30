import { useQuery } from "@tanstack/react-query";
import { api } from "../api";

export default function Dashboard() {
  const { data } = useQuery({ queryKey: ["summary"], queryFn: api.summary, refetchInterval: 30000 });
  const { data: low } = useQuery({ queryKey: ["lowstock"], queryFn: api.lowStock });
  if (!data) return <div>Loading...</div>;
  const cards = [
    { label: "Today Sales", value: `KES ${data.today_sales.toLocaleString()}` },
    { label: "Today Transactions", value: data.today_transactions },
    { label: "Total Sales", value: `KES ${data.total_sales.toLocaleString()}` },
    { label: "Low Stock", value: data.low_stock },
    { label: "Stock Value", value: `KES ${data.stock_value.toLocaleString()}` },
    { label: "Today Expenses", value: `KES ${data.today_expenses.toLocaleString()}` },
  ];
  return (
    <div className="space-y-6">
      <h1 className="text-2xl">Dashboard</h1>
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
        {cards.map((c) => (
          <div key={c.label} className="card">
            <div className="text-xs text-slate-500 uppercase tracking-wider">{c.label}</div>
            <div className="text-2xl font-bold mt-1">{c.value}</div>
          </div>
        ))}
      </div>
      {low && low.length > 0 && (
        <div className="card">
          <h2 className="text-lg mb-3">Low Stock Products</h2>
          <table className="table">
            <thead><tr><th>Name</th><th>SKU</th><th>Qty</th><th>Reorder</th></tr></thead>
            <tbody>{low.map((p: any) => <tr key={p.id}><td>{p.name}</td><td>{p.sku}</td><td className="text-red-600 font-medium">{p.quantity}</td><td>{p.reorder_level}</td></tr>)}</tbody>
          </table>
        </div>
      )}
    </div>
  );
}
