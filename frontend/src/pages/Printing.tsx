import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

export default function Printing() {
  const qc = useQueryClient();
  const { data: services } = useQuery({ queryKey: ["printServices"], queryFn: api.printServices });
  const { data: jobs } = useQuery({ queryKey: ["printJobs"], queryFn: () => (window as any).fetch("/api/print-jobs/", { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } }).then((r:any)=>r.json()) });
  const [form, setForm] = useState({ service: "", quantity: "1", unit_price: "", customer_name: "" });
  function selectService(s: any) { setForm({ ...form, service: s.id, unit_price: s.price_per_unit }); }
  async function save(e:any) {
    e.preventDefault();
    const qty = parseInt(form.quantity);
    const up = parseFloat(form.unit_price);
    await (window as any).fetch("/api/print-jobs/", { method:"POST", headers:{"Content-Type":"application/json",Authorization:`Bearer ${localStorage.getItem("token")}`}, body: JSON.stringify({ service: parseInt(form.service), quantity: qty, unit_price: up, total: qty*up }) });
    toast.success("Print job recorded");
    qc.invalidateQueries({ queryKey: ["printJobs"] });
  }
  return (
    <div className="space-y-4">
      <h1 className="text-2xl">Printing & Photocopying</h1>
      <div className="card">
        <h2 className="text-lg mb-3">Services</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
          {(services?.results || services || []).map((s:any) => (
            <button key={s.id} onClick={() => selectService(s)} className={`card text-center ${form.service === s.id ? "bg-indigo-100 border-indigo-500" : ""}`}>
              <div className="font-medium">{s.name}</div>
              <div className="text-sm text-slate-500">KES {s.price_per_unit}</div>
            </button>
          ))}
        </div>
      </div>
      {form.service && (
        <div className="card">
          <form onSubmit={save} className="grid md:grid-cols-4 gap-3">
            <input className="input" type="number" placeholder="Quantity" value={form.quantity} onChange={e=>setForm({...form,quantity:e.target.value})} />
            <input className="input" type="number" placeholder="Unit price" value={form.unit_price} onChange={e=>setForm({...form,unit_price:e.target.value})} />
            <input className="input" placeholder="Customer" value={form.customer_name} onChange={e=>setForm({...form,customer_name:e.target.value})} />
            <button className="btn-primary" type="submit">Record Job</button>
          </form>
        </div>
      )}
      <div className="card overflow-x-auto">
        <table className="table">
          <thead><tr><th>Service</th><th>Qty</th><th>Unit</th><th>Total</th><th>Date</th></tr></thead>
          <tbody>{(jobs?.results||jobs||[]).map((j:any)=><tr key={j.id}><td>{j.service_name}</td><td>{j.quantity}</td><td>{j.unit_price}</td><td>KES {j.total}</td><td>{new Date(j.created_at).toLocaleString()}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}
