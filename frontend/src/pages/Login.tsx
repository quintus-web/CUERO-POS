import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";

export default function Login() {
  const [u, setU] = useState("");
  const [p, setP] = useState("");
  const [err, setErr] = useState("");
  const nav = useNavigate();
  async function submit(e: any) {
    e.preventDefault();
    try {
      const r = await api.login({ username: u, password: p });
      localStorage.setItem("token", r.access);
      const currentUser = await api.currentUser();
      localStorage.setItem("user", JSON.stringify(currentUser));
      (window as any).__setUserRole?.(String(currentUser.role || "cashier").toLowerCase());
      (window as any).__setToken?.(r.access);
      nav("/");
    } catch (e: any) {
      setErr(e.response?.data?.detail || "Invalid credentials or server error");
    }
  }
  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-900">
      <form onSubmit={submit} className="bg-white p-8 rounded-lg shadow-lg w-full max-w-sm space-y-4">
        <h1 className="text-2xl font-bold text-center">Jirani Pay</h1>
        <p className="text-sm text-slate-500 text-center">Bookshop POS Login</p>
        <div><label className="label">Username</label><input className="input" value={u} onChange={e=>setU(e.target.value)} required /></div>
        <div><label className="label">Password</label><input type="password" className="input" value={p} onChange={e=>setP(e.target.value)} required /></div>
        {err && <p className="text-sm text-red-600">{err}</p>}
        <button className="btn-primary w-full" type="submit">Sign in</button>
      </form>
    </div>
  );
}
