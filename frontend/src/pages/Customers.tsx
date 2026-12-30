import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

export default function Customers() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["customers"], queryFn: api.customers });
  const [form, setForm] = useState({ name: "", phone: "", email: "" });
  async function save(e:any) {
    e.preventDefault();
    await (window as any).fetch("/api/customers/", { method:"POST", headers:{"Content-Type":"application/json",Authorization:`Bearer ${localStorage.getItem("token")}`}, body: JSON.stringify(form) });
    toast.success("Customer saved");
    setForm({ name:"", phone:"", email:"" });
    qc.invalidateQueries({ queryKey: ["customers"] });
  }
  return (
    <div className="space-y-4">
      <h1 className="text-2xl">Customers</h1>
      <div className="card">
        <form onSubmit={save} className="grid md:grid-cols-4 gap-3">
          <input className="input" placeholder="Name" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} required />
          <input className="input" placeholder="Phone" value={form.phone} onChange={e=>setForm({...form,phone:e.target.value})} />
          <input className="input" placeholder="Email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})} />
          <button className="btn-primary" type="submit">Add</button>
        </form>
      </div>
      <div className="card overflow-x-auto">
        <table className="table">
          <thead><tr><th>Name</th><th>Phone</th><th>Email</th></tr></thead>
          <tbody>{(data?.results||data||[]).map((c:any)=><tr key={c.id}><td>{c.name}</td><td>{c.phone}</td><td>{c.email}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}
