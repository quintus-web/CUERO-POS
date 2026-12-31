import { useState, useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate, Link, useLocation } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "sonner";
import { Home, ShoppingCart, Package, BarChart3, Settings, LogOut, Menu, X, Receipt, Truck, ScrollText } from "lucide-react";
import { api } from "./api";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import POS from "./pages/POS";
import Products from "./pages/Products";
import Inventory from "./pages/Inventory";
import StockAdjustments from "./pages/StockAdjustments";
import Reports from "./pages/Reports";
import Expenses from "./pages/Expenses";
import Printing from "./pages/Printing";
import Purchasing from "./pages/Purchasing";
import Customers from "./pages/Customers";
import Sales from "./pages/Sales";
import Suppliers from "./pages/Suppliers";
import AuditReports from "./pages/AuditReports";
import Users from "./pages/Users";
import SettingsPage from "./pages/Settings";

const qc = new QueryClient();

function Layout({ children, role }: { children: React.ReactNode; role: string }) {
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  const nav = [
    { to: "/", label: "Dashboard", icon: Home },
    { to: "/pos", label: "POS", icon: ShoppingCart },
    { to: "/sales", label: "Sales", icon: Receipt },
    { to: "/products", label: "Products", icon: Package },
    { to: "/inventory", label: "Inventory", icon: Package },
    { to: "/purchasing", label: "Purchasing", icon: Package },
    { to: "/suppliers", label: "Suppliers", icon: Truck },
    { to: "/stock-adjustments", label: "Stock Adjustments", icon: Package },
    { to: "/printing", label: "Printing", icon: Package },
    { to: "/expenses", label: "Expenses", icon: Package },
    { to: "/customers", label: "Customers", icon: Package },
    { to: "/reports", label: "Reports", icon: BarChart3 },
    { to: "/audit-reports", label: "Audit Reports", icon: ScrollText },
    { to: "/users", label: "Users", icon: Package },
    { to: "/settings", label: "Settings", icon: Settings },
  ].filter((item) => {
    if (role === "admin") return true;
    if (role === "manager") return !["/users", "/settings", "/audit-reports"].includes(item.to);
    return ["/", "/pos", "/sales", "/products", "/printing", "/customers"].includes(item.to);
  });
  return (
    <div className="flex min-h-screen bg-slate-100 text-slate-900">
      <aside className={`fixed inset-y-0 left-0 z-40 w-64 bg-slate-900 text-white transform transition-transform md:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"} md:static md:translate-x-0`}>
        <div className="p-4 border-b border-slate-700 flex items-center justify-between">
          <span className="font-bold text-lg">Jirani Pay</span>
          <button className="md:hidden" onClick={() => setOpen(false)}><X size={20}/></button>
        </div>
        <nav className="p-2 space-y-1">
          {nav.map((n) => {
            const Icon = n.icon;
            const active = loc.pathname === n.to;
            return (
              <Link key={n.to} to={n.to} onClick={() => setOpen(false)} className={`flex items-center gap-3 px-3 py-2 rounded text-sm ${active ? "bg-indigo-600 text-white" : "text-slate-300 hover:bg-slate-800"}`}>
                <Icon size={18} /> {n.label}
              </Link>
            );
          })}
        </nav>
        <div className="p-4 mt-auto">
          <button onClick={() => { localStorage.clear(); window.location.href = "/login"; }} className="flex items-center gap-2 text-slate-400 text-sm hover:text-white">
            <LogOut size={16} /> Logout
          </button>
        </div>
      </aside>
      {open && <div className="fixed inset-0 bg-black/50 z-30 md:hidden" onClick={() => setOpen(false)} />}
      <main className="flex-1 min-w-0">
        <header className="md:hidden sticky top-0 bg-white border-b px-4 py-3 flex items-center gap-3">
          <button onClick={() => setOpen(true)}><Menu size={20}/></button>
          <span className="font-semibold">Jirani Pay</span>
        </header>
        <div className="p-4 md:p-6 max-w-7xl mx-auto">{children}</div>
      </main>
    </div>
  );
}

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("token"));
  const [currentRole, setCurrentRole] = useState<string | null>(null);
  const [checkingRole, setCheckingRole] = useState(Boolean(localStorage.getItem("token")));
  useEffect(() => {
    const sync = () => setToken(localStorage.getItem("token"));
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);
  useEffect(() => {
    if (!token) {
      setCurrentRole(null);
      setCheckingRole(false);
      return;
    }
    let active = true;
    setCheckingRole(true);
    api.currentUser().then((user) => {
      if (!active) return;
      const role = String(user.role || "cashier").toLowerCase();
      localStorage.setItem("user", JSON.stringify({ ...user, role }));
      setCurrentRole(role);
      setCheckingRole(false);
    }).catch(() => {
      if (active) {
        setCurrentRole(null);
        setCheckingRole(false);
      }
    });
    return () => { active = false; };
  }, [token]);
  // allow login to update token without storage event
  (window as any).__setToken = setToken;
  (window as any).__setUserRole = setCurrentRole;
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Toaster richColors position="top-right" />
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/*" element={token && currentRole ? <Layout role={currentRole}><Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/pos" element={<POS />} />
            <Route path="/sales" element={<Sales />} />
            <Route path="/products" element={<Products />} />
            <Route path="/inventory" element={<Inventory />} />
            <Route path="/stock-adjustments" element={<StockAdjustments />} />
            <Route path="/printing" element={<Printing />} />
            <Route path="/expenses" element={<Expenses />} />
            <Route path="/purchasing" element={<Purchasing />} />
            {(currentRole === "admin" || currentRole === "manager") && <Route path="/suppliers" element={<Suppliers />} />}
            <Route path="/customers" element={<Customers />} />
            <Route path="/reports" element={<Reports />} />
            {currentRole === "admin" && <Route path="/audit-reports" element={<AuditReports />} />}
            {currentRole === "admin" && <Route path="/users" element={<Users />} />}
            {currentRole === "admin" && <Route path="/settings" element={<SettingsPage />} />}
            <Route path="*" element={<Navigate to="/" />} />
          </Routes></Layout> : token && checkingRole ? <div className="min-h-screen grid place-items-center">Loading account permissions…</div> : <Navigate to="/login" />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
