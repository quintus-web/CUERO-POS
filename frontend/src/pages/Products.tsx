import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

export default function Products() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const { data, isLoading, isError } = useQuery({ queryKey: ["products", q], queryFn: () => api.products({ search: q }) });
  const { data: cats, isLoading: catsLoading, isError: catsError } = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const [saving, setSaving] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [correctionReason, setCorrectionReason] = useState("");
  let role = "cashier";
  try { role = JSON.parse(localStorage.getItem("user") || "{}").role || "cashier"; } catch { /* safest default is cashier */ }
  const [form, setForm] = useState({ name: "", sku: "", barcode: "", category: "", cost_price: "", selling_price: "", quantity: "0", reorder_level: "5", unit: "pcs" });

  async function save(e: any) {
    e.preventDefault();
    if (saving) return;
    if (editingId && !correctionReason.trim()) { toast.error("Enter a correction reason."); return; }
    if (editingId && !window.confirm("Confirm this product correction? The reason and changes will be audited.")) return;
    setSaving(true);
    try {
      const payload = { ...form, category: parseInt(form.category), cost_price: form.cost_price, selling_price: form.selling_price, reorder_level: parseInt(form.reorder_level) };
      if (editingId) await api.updateProduct(editingId, { ...payload, correction_reason: correctionReason.trim() });
      else await api.createProduct({ ...payload, quantity: parseInt(form.quantity) });
      toast.success(editingId ? "Product corrected" : "Product created");
      setForm({ name: "", sku: "", barcode: "", category: "", cost_price: "", selling_price: "", quantity: "0", reorder_level: "5", unit: "pcs" });
      setEditingId(null); setCorrectionReason("");
      qc.invalidateQueries({ queryKey: ["products"] });
    } catch (err: any) { toast.error(err.response?.data?.detail || "Could not save product. Check the fields and try again."); }
    finally { setSaving(false); }
  }

  function editProduct(product: any) {
    setEditingId(product.id);
    setForm({ name: product.name, sku: product.sku, barcode: product.barcode || "", category: String(product.category), cost_price: product.cost_price, selling_price: product.selling_price, quantity: String(product.quantity), reorder_level: String(product.reorder_level), unit: product.unit });
    setCorrectionReason("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl">Products</h1>
      {(role === "admin" || role === "manager") && <div className="card">
        <h2 className="text-lg mb-3">{editingId ? "Correct Product" : "Add Product"}</h2>
        <form onSubmit={save} className="grid md:grid-cols-4 gap-3">
          <input className="input" placeholder="Name" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} required />
          <input className="input" placeholder="SKU (generated if blank)" value={form.sku} onChange={e=>setForm({...form,sku:e.target.value})} />
          <input className="input" placeholder="Barcode (optional)" value={form.barcode} onChange={e=>setForm({...form,barcode:e.target.value})} />
          <select className="input" value={form.category} onChange={e=>setForm({...form,category:e.target.value})} required>
            <option value="">{catsLoading ? "Loading categories…" : catsError ? "Categories unavailable" : "Category"}</option>
            {(cats?.results || cats || []).map((c:any) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <input className="input" placeholder="Cost" type="number" value={form.cost_price} onChange={e=>setForm({...form,cost_price:e.target.value})} required />
          <input className="input" placeholder="Selling" type="number" value={form.selling_price} onChange={e=>setForm({...form,selling_price:e.target.value})} required />
          {!editingId && <input className="input" placeholder="Opening quantity" type="number" min="0" step="1" value={form.quantity} onChange={e=>setForm({...form,quantity:e.target.value})} required />}
          <input className="input" placeholder="Reorder" type="number" value={form.reorder_level} onChange={e=>setForm({...form,reorder_level:e.target.value})} />
          {editingId && <textarea className="input md:col-span-2" placeholder="Correction reason (required)" value={correctionReason} onChange={e=>setCorrectionReason(e.target.value)} required />}
          <button className="btn-primary" type="submit" disabled={saving || catsLoading || catsError || !(cats?.results || cats || []).length}>{saving ? "Saving…" : editingId ? "Save correction" : "Add product"}</button>
          {editingId && <button type="button" className="rounded border px-3 py-2" onClick={() => { setEditingId(null); setCorrectionReason(""); setForm({ name: "", sku: "", barcode: "", category: "", cost_price: "", selling_price: "", quantity: "0", reorder_level: "5", unit: "pcs" }); }}>Cancel</button>}
        </form>
      </div>}
      <div className="card">
        <input className="input mb-3" placeholder="Search products" value={q} onChange={e=>setQ(e.target.value)} />
        <div className="overflow-x-auto">
          <table className="table">
            <thead><tr><th>Name</th><th>SKU</th><th>Category</th><th>Cost</th><th>Selling</th><th>Qty</th><th>Reorder</th>{role === "admin" && <th>Actions</th>}</tr></thead>
            <tbody>
              {isLoading && <tr><td colSpan={7}>Loading products…</td></tr>}
              {isError && <tr><td colSpan={7}>Products could not be loaded. Check your connection and try again.</td></tr>}
              {(data?.results || data || []).map((p:any) => (
                <tr key={p.id}>
                  <td>{p.name}</td><td>{p.sku}</td><td>{p.category_name}</td>
                  <td>{p.cost_price}</td><td>{p.selling_price}</td>
                  <td className={p.quantity <= p.reorder_level ? "text-red-600 font-semibold" : ""}>{p.quantity}</td>
                  <td>{p.reorder_level}</td>
                  {role === "admin" && <td><button className="rounded border px-3 py-1 text-sm" onClick={() => editProduct(p)}>Edit</button></td>}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
