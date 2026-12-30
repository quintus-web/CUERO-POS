import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { toast } from "sonner";

export default function SettingsPage() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["settings"], queryFn: api.settings });
  const [key, setKey] = useState("");
  const [value, setValue] = useState("");
  async function save(e:any) {
    e.preventDefault();
    await (window as any).fetch("/api/settings/", { method:"POST", headers:{"Content-Type":"application/json",Authorization:`Bearer ${localStorage.getItem("token")}`}, body: JSON.stringify({ key, value }) });
    toast.success("Saved");
    setKey(""); setValue("");
    qc.invalidateQueries({ queryKey: ["settings"] });
  }
  return (
    <div className="space-y-4">
      <h1 className="text-2xl">System Settings</h1>
      <div className="card">
        <form onSubmit={save} className="grid md:grid-cols-3 gap-3">
          <input className="input" placeholder="Key" value={key} onChange={e=>setKey(e.target.value)} required />
          <input className="input" placeholder="Value" value={value} onChange={e=>setValue(e.target.value)} required />
          <button className="btn-primary" type="submit">Save</button>
        </form>
      </div>
      <div className="card">
        <table className="table">
          <thead><tr><th>Key</th><th>Value</th></tr></thead>
          <tbody>{(data?.results||data||[]).map((s:any)=><tr key={s.id}><td>{s.key}</td><td>{s.value}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}
