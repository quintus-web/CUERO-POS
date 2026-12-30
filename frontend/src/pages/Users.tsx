import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

export default function Users() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["users"], queryFn: api.users });
  const [form, setForm] = useState({ username: "", password: "", role: "cashier", first_name: "", last_name: "", email: "" });
  async function save(e:any) {
    e.preventDefault();
    await api.createUser(form);
    toast.success("User created");
    setForm({ username: "", password: "", role: "cashier", first_name: "", last_name: "", email: "" });
    qc.invalidateQueries({ queryKey: ["users"] });
  }
  return (
    <div className="space-y-4">
      <h1 className="text-2xl">Users & Roles</h1>
      <div className="card">
        <form onSubmit={save} className="grid md:grid-cols-4 gap-3">
          <input className="input" placeholder="Username" value={form.username} onChange={e=>setForm({...form,username:e.target.value})} required />
          <input className="input" type="password" placeholder="Password" value={form.password} onChange={e=>setForm({...form,password:e.target.value})} required />
          <select className="input" value={form.role} onChange={e=>setForm({...form,role:e.target.value})}>
            <option value="cashier">Cashier</option><option value="manager">Manager</option><option value="admin">Admin</option>
          </select>
          <input className="input" placeholder="First name" value={form.first_name} onChange={e=>setForm({...form,first_name:e.target.value})} />
          <input className="input" placeholder="Last name" value={form.last_name} onChange={e=>setForm({...form,last_name:e.target.value})} />
          <input className="input" placeholder="Email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})} />
          <button className="btn-primary" type="submit">Create</button>
        </form>
      </div>
      <div className="card overflow-x-auto">
        <table className="table">
          <thead><tr><th>Username</th><th>Name</th><th>Role</th><th>Active</th></tr></thead>
          <tbody>{(data?.results||data||[]).map((u:any)=><tr key={u.id}><td>{u.username}</td><td>{u.first_name} {u.last_name}</td><td>{u.role}</td><td>{u.is_active?"Yes":"No"}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}
