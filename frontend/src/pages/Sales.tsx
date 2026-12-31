import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api";

export default function Sales() {
  const [search, setSearch] = useState("");
  const { data, isLoading, isError } = useQuery({ queryKey: ["sales", search], queryFn: () => api.sales() });
  const sales = (data?.results || data || []).filter((sale: any) =>
    `${sale.transaction_id} ${sale.customer_name} ${sale.mpesa_reference}`.toLowerCase().includes(search.toLowerCase()));

  return <div className="space-y-4">
    <h1 className="text-2xl">Sales</h1>
    <div className="card">
      <input className="input mb-3" placeholder="Search transaction or customer" value={search} onChange={e => setSearch(e.target.value)} />
      <div className="overflow-x-auto"><table className="table">
        <thead><tr><th>Date</th><th>Transaction reference</th><th>Customer</th><th>Payment</th><th>Cash</th><th>M-Pesa</th><th>Total (KES)</th><th>Status</th></tr></thead>
        <tbody>
          {isLoading && <tr><td colSpan={8}>Loading sales…</td></tr>}
          {isError && <tr><td colSpan={8}>Sales could not be loaded.</td></tr>}
          {!isLoading && !isError && sales.map((sale: any) => <tr key={sale.id}>
            <td>{new Date(sale.created_at).toLocaleString()}</td><td>{sale.transaction_id}</td>
            <td>{sale.customer_name || "Walk-in"}</td><td>{sale.payment_method}</td>
            <td>{Number(sale.cash_amount).toLocaleString()}</td><td>{Number(sale.mpesa_amount).toLocaleString()}</td>
            <td>{Number(sale.total).toLocaleString()}</td><td>{sale.status}</td>
          </tr>)}
        </tbody>
      </table></div>
    </div>
  </div>;
}
