import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import { toast } from "sonner";

export default function Expenses() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["expenses"], queryFn: () => (window as any).fetch("/api/expenses/", { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } }).then((r:any)=>r.json()) });
  const [form, setForm] = useState({ category: "other", description: "", amount: "", incurred_on: new Date().toISOString().slice(0,10) });
  async function save(e:any) {
    e.preventDefault();
    await (window as any).fetch("/api/expenses/", { method:"POST", headers:{"Content-Type":"application/json",Authorization:`Bearer ${localStorage.getItem("token")}`}, body: JSON.stringify(form) });
    toast.success("Expense saved");
    setForm({ category:"other", description:"", amount:"", incurred_on: new Date().toISOString().slice(0,10) });
    qc.invalidateQueries({ queryKey: ["expenses"] });
  }
  return (
    <div className="space-y-4">
      <h1 className="text-2xl">Expenses</h1>
      <div className="card">
        <form onSubmit={save} className="grid md:grid-cols-5 gap-3">
          <select className="input" value={form.category} onChange={e=>setForm({...form,category:e.target.value})}>
            {["rent","utilities","salaries","supplies","other"].map(c=><option key={c} value={c}>{c}</option>)}
          </select>
          <input className="input md:col-span-2" placeholder="Description" value={form.description} onChange={e=>setForm({...form,description:e.target.value})} required />
          <input className="input" type="number" placeholder="Amount" value={form.amount} onChange={e=>setForm({...form,amount:e.target.value})} required />
          <input className="input" type="date" value={form.incurred_on} onChange={e=>setForm({...form,incurred_on:e.target.value})} required />
          <button className="btn-primary" type="submit">Add</button>
        </form>
      </div>
      <div className="card overflow-x-auto">
        <table className="table">
          <thead><tr><th>Category</th><th>Description</th><th>Amount</th><th>Date</th></tr></thead>
          <tbody>{(data?.results||data||[]).map((e:any)=><tr key={e.id}><td>{e.category}</td><td>{e.description}</td><td>KES {e.amount}</td><td>{e.incurred_on}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}
