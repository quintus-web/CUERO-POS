import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

export default function Purchasing() {
  const qc = useQueryClient();
  const { data: pos } = useQuery({ queryKey: ["purchaseOrders"], queryFn: api.purchaseOrders });
  const { data: suppliers } = useQuery({ queryKey: ["suppliers"], queryFn: api.suppliers });
  const { data: products } = useQuery({ queryKey: ["products"], queryFn: () => api.products({ page_size: 200 }) });
  const [form, setForm] = useState({ supplier: "", product: "", quantity: "1", unit_cost: "" });
  async function createPO() {
    try {
      const po = await api.createPurchaseOrder({ supplier: parseInt(form.supplier), status:"draft", total_cost: 0 });
      await api.createPurchaseItem({ purchase_order: po.id, product: parseInt(form.product), quantity: parseInt(form.quantity), unit_cost: form.unit_cost, total_cost: parseInt(form.quantity)*parseFloat(form.unit_cost) });
      toast.success("PO created");
      qc.invalidateQueries({ queryKey: ["purchaseOrders"] });
    } catch (error: any) { toast.error(error.response?.data?.detail || "Could not create purchase order."); }
  }
  async function receive(id: number) {
    try {
      await api.receivePurchaseOrder(id);
      toast.success("Received");
      qc.invalidateQueries({ queryKey: ["purchaseOrders"] });
      qc.invalidateQueries({ queryKey: ["products"] });
    } catch (error: any) { toast.error(error.response?.data?.detail || "Could not receive purchase order."); }
  }
  return (
    <div className="space-y-4">
      <h1 className="text-2xl">Purchasing</h1>
      <div className="card grid md:grid-cols-5 gap-3">
        <select className="input" value={form.supplier} onChange={e=>setForm({...form,supplier:e.target.value})}>
          <option value="">Supplier</option>
          {(suppliers?.results||suppliers||[]).map((s:any)=><option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
        <select className="input" value={form.product} onChange={e=>setForm({...form,product:e.target.value})}>
          <option value="">Product</option>
          {(products?.results||products||[]).map((p:any)=><option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <input className="input" type="number" placeholder="Qty" value={form.quantity} onChange={e=>setForm({...form,quantity:e.target.value})} />
        <input className="input" type="number" placeholder="Unit cost" value={form.unit_cost} onChange={e=>setForm({...form,unit_cost:e.target.value})} />
        <button className="btn-primary" onClick={createPO}>Create PO</button>
      </div>
      <div className="card overflow-x-auto">
        <table className="table">
          <thead><tr><th>ID</th><th>Supplier</th><th>Status</th><th>Cost</th><th>Action</th></tr></thead>
          <tbody>{(pos?.results||pos||[]).map((po:any)=><tr key={po.id}><td>{po.id}</td><td>{po.supplier}</td><td>{po.status}</td><td>{po.total_cost}</td><td>{po.status==="draft" && <button className="btn-success" onClick={()=>receive(po.id)}>Receive</button>}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}
