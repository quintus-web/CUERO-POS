import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

const empty = { name: "", contact_person: "", phone: "", email: "", address: "" };

export default function Suppliers() {
  const qc = useQueryClient();
  const { data, isLoading, isError } = useQuery({ queryKey: ["suppliers"], queryFn: api.suppliers });
  const [form, setForm] = useState(empty);
  const [editing, setEditing] = useState<number | null>(null);
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  let role = "cashier";
  try { role = JSON.parse(localStorage.getItem("user") || "{}").role || "cashier"; } catch { /* keep restricted default */ }
  const canCreate = role === "admin" || role === "manager";
  const canEdit = role === "admin";

  function startEdit(supplier: any) {
    setEditing(supplier.id);
    setForm({ name: supplier.name || "", contact_person: supplier.contact_person || "", phone: supplier.phone || "", email: supplier.email || "", address: supplier.address || "" });
    setReason("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (saving) return;
    if (editing && !reason.trim()) { toast.error("Enter a correction reason."); return; }
    if (editing && !window.confirm("Confirm the supplier correction? The change and reason will be audited.")) return;
    setSaving(true);
    try {
      if (editing) await api.updateSupplier(editing, { ...form, correction_reason: reason.trim() });
      else await api.createSupplier(form);
      toast.success(editing ? "Supplier updated" : "Supplier created");
      setEditing(null); setForm(empty); setReason("");
      await qc.invalidateQueries({ queryKey: ["suppliers"] });
    } catch (error: any) {
      toast.error(error.response?.data?.detail || error.response?.data?.correction_reason || "Could not save supplier.");
    } finally { setSaving(false); }
  }

  return <div className="space-y-4">
    <h1 className="text-2xl">Suppliers</h1>
    {canCreate && <form className="card grid gap-3 md:grid-cols-3" onSubmit={save}>
      <h2 className="text-lg md:col-span-3">{editing ? "Correct supplier" : "Add supplier"}</h2>
      <input className="input" placeholder="Supplier name" required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} />
      <input className="input" placeholder="Contact person" value={form.contact_person} onChange={e => setForm({ ...form, contact_person: e.target.value })} />
      <input className="input" placeholder="Phone" value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} />
      <input className="input" type="email" placeholder="Email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} />
      <input className="input md:col-span-2" placeholder="Address / location" value={form.address} onChange={e => setForm({ ...form, address: e.target.value })} />
      {editing && <textarea className="input md:col-span-3" placeholder="Correction reason (required)" required value={reason} onChange={e => setReason(e.target.value)} />}
      <div className="flex gap-2 md:col-span-3">
        <button className="btn-primary" disabled={saving}>{saving ? "Saving…" : editing ? "Save correction" : "Add supplier"}</button>
        {editing && <button type="button" className="rounded border px-3 py-2 text-sm" onClick={() => { setEditing(null); setForm(empty); setReason(""); }}>Cancel</button>}
      </div>
    </form>}
    <div className="card overflow-x-auto"><table className="table">
      <thead><tr><th>Supplier</th><th>Contact</th><th>Phone</th><th>Email</th><th>Address</th>{canEdit && <th />}</tr></thead>
      <tbody>
        {isLoading && <tr><td colSpan={canEdit ? 6 : 5}>Loading suppliers…</td></tr>}
        {isError && <tr><td colSpan={canEdit ? 6 : 5}>Suppliers could not be loaded.</td></tr>}
        {(data?.results || data || []).map((supplier: any) => <tr key={supplier.id}>
          <td>{supplier.name}</td><td>{supplier.contact_person}</td><td>{supplier.phone}</td><td>{supplier.email}</td><td>{supplier.address}</td>
          {canEdit && <td><button className="rounded border px-3 py-1 text-sm" onClick={() => startEdit(supplier)}>Edit</button></td>}
        </tr>)}
      </tbody>
    </table></div>
  </div>;
}
