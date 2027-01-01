import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

const PENDING_KEY = "jirani-pay-pending-stock-adjustment";

export default function StockAdjustments() {
  const qc = useQueryClient();
  const { data: products } = useQuery({ queryKey: ["products"], queryFn: () => api.products({ page_size: 200 }) });
  const { data: adjustments, isLoading, isError } = useQuery({ queryKey: ["stockAdjustments"], queryFn: api.stockAdjustments });
  const [form, setForm] = useState({ product: "", adjustment_type: "increase", quantity: "1", reason: "" });
  const [saving, setSaving] = useState(false);

  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (saving) return;
    const payload = {
      product: Number(form.product),
      adjustment_type: form.adjustment_type,
      quantity: Number(form.quantity),
      reason: form.reason.trim(),
    };
    const signature = JSON.stringify(payload);
    let requestId = "";
    try {
      const pending = JSON.parse(sessionStorage.getItem(PENDING_KEY) || "null");
      requestId = pending?.signature === signature ? pending.requestId : crypto.randomUUID();
    } catch { requestId = crypto.randomUUID(); }
    sessionStorage.setItem(PENDING_KEY, JSON.stringify({ signature, requestId }));

    setSaving(true);
    try {
      await api.createStockAdjustment({ ...payload, request_id: requestId });
      sessionStorage.removeItem(PENDING_KEY);
      toast.success("Stock adjustment recorded");
      setForm({ product: "", adjustment_type: "increase", quantity: "1", reason: "" });
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["stockAdjustments"] }),
        qc.invalidateQueries({ queryKey: ["products"] }),
        qc.invalidateQueries({ queryKey: ["movements"] }),
      ]);
    } catch (error: any) {
      // Keep the same key for network/server failures so a retry is idempotent.
      // A 4xx means the request was rejected before applying the stock change.
      if (error.response?.status >= 400 && error.response.status < 500) sessionStorage.removeItem(PENDING_KEY);
      const detail = error.response?.data?.detail || error.response?.data?.quantity || error.response?.data?.request_id;
      toast.error(detail || "Could not confirm the adjustment. Retry safely; the request is protected from duplicates.");
    } finally { setSaving(false); }
  }

  return <div className="space-y-4">
    <h1 className="text-2xl">Stock Adjustments</h1>
    <div className="card">
      <form onSubmit={save} className="grid md:grid-cols-5 gap-3">
        <select className="input" value={form.product} onChange={e => setForm({ ...form, product: e.target.value })} required>
          <option value="">Product</option>
          {(products?.results || products || []).map((product: any) => <option key={product.id} value={product.id}>{product.name} — {product.quantity} in stock</option>)}
        </select>
        <select className="input" value={form.adjustment_type} onChange={e => setForm({ ...form, adjustment_type: e.target.value })}>
          <option value="increase">Increase</option><option value="decrease">Decrease</option>
        </select>
        <input className="input" type="number" min="1" step="1" placeholder="Qty" value={form.quantity} onChange={e => setForm({ ...form, quantity: e.target.value })} required />
        <input className="input md:col-span-2" placeholder="Reason" value={form.reason} onChange={e => setForm({ ...form, reason: e.target.value })} required />
        <button className="btn-primary" type="submit" disabled={saving}>{saving ? "Saving…" : "Adjust stock"}</button>
      </form>
    </div>
    <div className="card overflow-x-auto">
      <h2 className="text-lg mb-2">Current stock</h2>
      <table className="table"><thead><tr><th>Product</th><th>SKU</th><th>Current quantity</th><th>Reorder level</th></tr></thead>
        <tbody>{(products?.results || products || []).map((product: any) => <tr key={product.id}>
          <td>{product.name}</td><td>{product.sku}</td><td>{product.quantity}</td><td>{product.reorder_level}</td>
        </tr>)}</tbody>
      </table>
    </div>
    <div className="card overflow-x-auto">
      <h2 className="text-lg mb-2">Adjustment history</h2>
      <table className="table">
        <thead><tr><th>Product</th><th>Type</th><th>Qty</th><th>Previous</th><th>Result</th><th>Reason</th><th>By</th><th>Date</th></tr></thead>
        <tbody>
          {isLoading && <tr><td colSpan={8}>Loading adjustments…</td></tr>}
          {isError && <tr><td colSpan={8}>Adjustment history could not be loaded.</td></tr>}
          {(adjustments?.results || adjustments || []).map((adjustment: any) => <tr key={adjustment.id}>
            <td>{adjustment.product_name}</td><td>{adjustment.adjustment_type}</td><td>{adjustment.quantity}</td>
            <td>{adjustment.previous_quantity}</td><td>{adjustment.resulting_quantity}</td><td>{adjustment.reason}</td>
            <td>{adjustment.adjusted_by_name}</td><td>{new Date(adjustment.created_at).toLocaleString()}</td>
          </tr>)}
        </tbody>
      </table>
    </div>
  </div>;
}
