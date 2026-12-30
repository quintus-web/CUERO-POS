import { useState, useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { offlineStore } from "../offlineStore";
import { toast } from "sonner";

export default function POS() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const [cart, setCart] = useState<any[]>([]);
  const [payment, setPayment] = useState("cash");
  const [cash, setCash] = useState("");
  const [mpesa, setMpesa] = useState("");
  const [ref, setRef] = useState("");
  const [customer, setCustomer] = useState("");
  const [discount, setDiscount] = useState("0");
  const { data: products } = useQuery({ queryKey: ["products", q], queryFn: () => api.products({ search: q, page_size: 50 }), enabled: true });

  function add(product: any) {
    setCart((c) => {
      const ex = c.find((x) => x.product.id === product.id);
      if (ex) return c.map((x) => x.product.id === product.id ? { ...x, quantity: x.quantity + 1 } : x);
      return [...c, { product, quantity: 1, unit_price: parseFloat(product.selling_price) }];
    });
  }
  function updateQty(id: number, qty: number) {
    if (qty <= 0) return remove(id);
    setCart((c) => c.map((x) => x.product.id === id ? { ...x, quantity: qty } : x));
  }
  function remove(id: number) { setCart((c) => c.filter((x) => x.product.id !== id)); }

  const subtotal = cart.reduce((s, x) => s + x.quantity * x.unit_price, 0);
  const disc = parseFloat(discount) || 0;
  const total = subtotal - disc;

  async function checkout() {
    const payload = {
      offline_id: `offline_${Date.now()}`,
      cashier: JSON.parse(localStorage.getItem("user") || "{}")?.id || 1,
      customer_name: customer,
      subtotal, discount: disc, total,
      payment_method: payment,
      cash_amount: parseFloat(cash) || 0,
      mpesa_amount: parseFloat(mpesa) || 0,
      mpesa_reference: ref,
      is_synced: navigator.onLine,
      items: cart.map((x) => ({ product: x.product.id, product_name: x.product.name, quantity: x.quantity, unit_price: x.unit_price, total: x.quantity * x.unit_price })),
    };
    if (navigator.onLine) {
      try {
        const res = await api.createSale(payload);
        toast.success(`Sale completed. Ref: ${res.transaction_id}`);
        setCart([]); setCash(""); setMpesa(""); setRef(""); setCustomer(""); setDiscount("0");
        qc.invalidateQueries({ queryKey: ["summary"] });
      } catch (e: any) {
        const msg = e.response?.data?.detail || "Sale failed";
        toast.error(msg);
      }
    } else {
      await offlineStore.saveSale(payload);
      toast.success("Saved offline. Will sync when online.");
      setCart([]); setCash(""); setMpesa(""); setRef(""); setCustomer(""); setDiscount("0");
    }
  }

  useEffect(() => {
    async function sync() {
      if (!navigator.onLine) return;
      const pending = await offlineStore.listPending();
      for (const s of pending) {
        if (s.synced) continue;
        try {
          await api.createSale(s.payload);
          await offlineStore.markSynced(s.id);
          await offlineStore.clear(s.id);
        } catch (e) { /* keep */ }
      }
    }
    window.addEventListener("online", sync);
    sync();
    return () => window.removeEventListener("online", sync);
  }, []);

  return (
    <div className="grid md:grid-cols-2 gap-4">
      <div className="space-y-3">
        <div className="card">
          <input className="input" placeholder="Search products (name, SKU, barcode)" value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <div className="grid grid-cols-2 gap-2">
          {(products?.results || products || []).map((p: any) => (
            <button key={p.id} onClick={() => add(p)} className="card text-left hover:bg-indigo-50 active:scale-95 transition">
              <div className="font-medium">{p.name}</div>
              <div className="text-xs text-slate-500">{p.sku}</div>
              <div className="flex justify-between mt-1">
                <span className="text-sm font-semibold">KES {p.selling_price}</span>
                <span className="text-xs text-slate-400">Stock: {p.quantity}</span>
              </div>
            </button>
          ))}
        </div>
      </div>
      <div className="space-y-3">
        <div className="card">
          <h2 className="text-lg mb-2">Cart</h2>
          {cart.length === 0 && <p className="text-sm text-slate-500">Empty cart</p>}
          <div className="space-y-2">
            {cart.map((x) => (
              <div key={x.product.id} className="flex items-center gap-2 border-b pb-2">
                <div className="flex-1">
                  <div className="text-sm font-medium">{x.product.name}</div>
                  <div className="text-xs text-slate-500">KES {x.unit_price}</div>
                </div>
                <input type="number" min={1} value={x.quantity} onChange={(e) => updateQty(x.product.id, parseInt(e.target.value))} className="input w-16" />
                <div className="w-20 text-right text-sm">KES {(x.quantity * x.unit_price).toFixed(2)}</div>
                <button onClick={() => remove(x.product.id)} className="text-red-500 text-sm">X</button>
              </div>
            ))}
          </div>
          {cart.length > 0 && (
            <div className="mt-3 space-y-2 border-t pt-3">
              <div className="flex justify-between text-sm"><span>Subtotal</span><span>KES {subtotal.toFixed(2)}</span></div>
              <div className="flex items-center gap-2"><label className="text-sm">Discount</label><input type="number" className="input w-24" value={discount} onChange={e=>setDiscount(e.target.value)} /></div>
              <div className="flex justify-between font-bold"><span>Total</span><span>KES {total.toFixed(2)}</span></div>
            </div>
          )}
        </div>
        {cart.length > 0 && (
          <div className="card space-y-3">
            <h2 className="text-lg">Payment</h2>
            <div><label className="label">Customer</label><input className="input" value={customer} onChange={e=>setCustomer(e.target.value)} /></div>
            <div><label className="label">Method</label>
              <select className="input" value={payment} onChange={e=>setPayment(e.target.value)}>
                <option value="cash">Cash</option>
                <option value="mpesa">M-Pesa</option>
                <option value="split">Split</option>
              </select>
            </div>
            {(payment === "cash" || payment === "split") && (
              <div><label className="label">Cash amount</label><input type="number" className="input" value={cash} onChange={e=>setCash(e.target.value)} /></div>
            )}
            {(payment === "mpesa" || payment === "split") && (
              <>
                <div><label className="label">M-Pesa amount</label><input type="number" className="input" value={mpesa} onChange={e=>setMpesa(e.target.value)} /></div>
                <div><label className="label">M-Pesa reference</label><input className="input" value={ref} onChange={e=>setRef(e.target.value)} /></div>
              </>
            )}
            <button className="btn-success w-full" onClick={checkout}>Complete Sale</button>
          </div>
        )}
      </div>
    </div>
  );
}
