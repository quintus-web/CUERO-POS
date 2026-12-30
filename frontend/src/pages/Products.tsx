import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

export default function Products() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const { data } = useQuery({ queryKey: ["products", q], queryFn: () => api.products({ search: q }) });
  const { data: cats } = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const [form, setForm] = useState({ name: "", sku: "", barcode: "", category: "", cost_price: "", selling_price: "", quantity: "0", reorder_level: "5", unit: "pcs" });

  async function save(e: any) {
    e.preventDefault();
    try {
      await (window as any).fetch("/api/products/", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("token")}` },
        body: JSON.stringify({ ...form, category: form.category ? parseInt(form.category) : null, cost_price: form.cost_price, selling_price: form.selling_price, quantity: parseInt(form.quantity), reorder_level: parseInt(form.reorder_level) }),
      });
      toast.success("Product created");
      setForm({ name: "", sku: "", barcode: "", category: "", cost_price: "", selling_price: "", quantity: "0", reorder_level: "5", unit: "pcs" });
      qc.invalidateQueries({ queryKey: ["products"] });
    } catch { toast.error("Failed"); }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl">Products</h1>
      <div className="card">
        <h2 className="text-lg mb-3">Add Product</h2>
        <form onSubmit={save} className="grid md:grid-cols-4 gap-3">
          <input className="input" placeholder="Name" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} required />
          <input className="input" placeholder="SKU" value={form.sku} onChange={e=>setForm({...form,sku:e.target.value})} required />
          <input className="input" placeholder="Barcode" value={form.barcode} onChange={e=>setForm({...form,barcode:e.target.value})} />
          <select className="input" value={form.category} onChange={e=>setForm({...form,category:e.target.value})}>
            <option value="">Category</option>
            {(cats?.results || cats || []).map((c:any) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <input className="input" placeholder="Cost" type="number" value={form.cost_price} onChange={e=>setForm({...form,cost_price:e.target.value})} required />
          <input className="input" placeholder="Selling" type="number" value={form.selling_price} onChange={e=>setForm({...form,selling_price:e.target.value})} required />
          <input className="input" placeholder="Qty" type="number" value={form.quantity} onChange={e=>setForm({...form,quantity:e.target.value})} />
          <input className="input" placeholder="Reorder" type="number" value={form.reorder_level} onChange={e=>setForm({...form,reorder_level:e.target.value})} />
          <button className="btn-primary" type="submit">Add</button>
        </form>
      </div>
      <div className="card">
        <input className="input mb-3" placeholder="Search products" value={q} onChange={e=>setQ(e.target.value)} />
        <div className="overflow-x-auto">
          <table className="table">
            <thead><tr><th>Name</th><th>SKU</th><th>Category</th><th>Cost</th><th>Selling</th><th>Qty</th><th>Reorder</th></tr></thead>
            <tbody>
              {(data?.results || data || []).map((p:any) => (
                <tr key={p.id}>
                  <td>{p.name}</td><td>{p.sku}</td><td>{p.category_name}</td>
                  <td>{p.cost_price}</td><td>{p.selling_price}</td>
                  <td className={p.quantity <= p.reorder_level ? "text-red-600 font-semibold" : ""}>{p.quantity}</td>
                  <td>{p.reorder_level}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
