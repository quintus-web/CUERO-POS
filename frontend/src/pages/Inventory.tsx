import { useQuery } from "@tanstack/react-query";


export default function Inventory() {
  const { data } = useQuery({ queryKey: ["movements"], queryFn: () => (window as any).fetch("/api/stock-movements/", { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } }).then((r:any)=>r.json()) });
  return (
    <div className="space-y-4">
      <h1 className="text-2xl">Inventory Movements</h1>
      <div className="card overflow-x-auto">
        <table className="table">
          <thead><tr><th>Product</th><th>Type</th><th>Qty</th><th>Reference</th><th>Note</th><th>Date</th></tr></thead>
          <tbody>
            {(data?.results || data || []).map((m:any) => (
              <tr key={m.id}><td>{m.product_name}</td><td>{m.movement_type}</td><td>{m.quantity}</td><td>{m.reference}</td><td>{m.note}</td><td>{new Date(m.created_at).toLocaleString()}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
