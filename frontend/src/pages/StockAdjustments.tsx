import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

export default function StockAdjustments() {
  const qc = useQueryClient();
  const { data: products } = useQuery({ queryKey: ["products"], queryFn: () => api.products({ page_size: 200 }) });
  const { data: adjustments } = useQuery({ queryKey: ["stockAdjustments"], queryFn: () => (window as any).fetch("/api/stock-adjustments/", { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } }).then((r:any)=>r.json()) });
  const [form, setForm] = useState({ product: "", adjustment_type: "increase", quantity: "1", reason: "" });
  async function save(e:any) {
    e.preventDefault();
    const r = await (window as any).fetch("/api/stock-adjustments/", { method:"POST", headers:{"Content-Type":"application/json",Authorization:`Bearer ${localStorage.getItem("token")}`}, body: JSON.stringify({ product: parseInt(form.product), adjustment_type: form.adjustment_type, quantity: parseInt(form.quantity), reason: form.reason }) });
    if (!r.ok) { toast.error("Failed"); return; }
    toast.success("Adjustment recorded");
    setForm({ product: "", adjustment_type: "increase", quantity: "1", reason: "" });
    qc.invalidateQueries({ queryKey: ["stockAdjustments"] });
    qc.invalidateQueries({ queryKey: ["products"] });
  }
  return (
    <div className="space-y-4">
      <h1 className="text-2xl">Stock Adjustments</h1>
      <div className="card">
        <form onSubmit={save} className="grid md:grid-cols-5 gap-3">
          <select className="input" value={form.product} onChange={e=>setForm({...form,product:e.target.value})} required>
            <option value="">Product</option>
            {(products?.results||products||[]).map((p:any)=><option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
          <select className="input" value={form.adjustment_type} onChange={e=>setForm({...form,adjustment_type:e.target.value})}>
            <option value="increase">Increase</option><option value="decrease">Decrease</option>
          </select>
          <input className="input" type="number" placeholder="Qty" value={form.quantity} onChange={e=>setForm({...form,quantity:e.target.value})} required />
          <input className="input md:col-span-2" placeholder="Reason" value={form.reason} onChange={e=>setForm({...form,reason:e.target.value})} required />
          <button className="btn-primary" type="submit">Adjust</button>
        </form>
      </div>
      <div className="card overflow-x-auto">
        <table className="table">
          <thead><tr><th>Product</th><th>Type</th><th>Qty</th><th>Prev</th><th>New</th><th>Reason</th><th>By</th><th>Date</th></tr></thead>
          <tbody>{(adjustments?.results||adjustments||[]).map((a:any)=><tr key={a.id}><td>{a.product_name}</td><td>{a.adjustment_type}</td><td>{a.quantity}</td><td>{a.previous_quantity}</td><td>{a.resulting_quantity}</td><td>{a.reason}</td><td>{a.adjusted_by_name}</td><td>{new Date(a.created_at).toLocaleString()}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}
