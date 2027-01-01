import { useQuery } from "@tanstack/react-query";
import { api } from "../api";

export default function Inventory() {
  const { data: products, isLoading: productsLoading, isError: productsError } = useQuery({
    queryKey: ["products"], queryFn: () => api.products({ page_size: 200 }),
  });
  const { data: movements, isLoading: movementsLoading, isError: movementsError } = useQuery({
    queryKey: ["movements"], queryFn: api.stockMovements,
  });
  return <div className="space-y-4">
    <h1 className="text-2xl">Inventory</h1>
    <div className="card overflow-x-auto">
      <h2 className="text-lg mb-2">Current stock</h2>
      <table className="table">
        <thead><tr><th>Product</th><th>SKU</th><th>Quantity</th><th>Reorder level</th><th>Status</th></tr></thead>
        <tbody>
          {productsLoading && <tr><td colSpan={5}>Loading inventory…</td></tr>}
          {productsError && <tr><td colSpan={5}>Current stock could not be loaded.</td></tr>}
          {(products?.results || products || []).map((product: any) => <tr key={product.id}>
            <td>{product.name}</td><td>{product.sku}</td><td>{product.quantity}</td><td>{product.reorder_level}</td>
            <td>{product.quantity <= 0 ? "Out of stock" : product.quantity <= product.reorder_level ? "Low stock" : "In stock"}</td>
          </tr>)}
        </tbody>
      </table>
    </div>
    <div className="card overflow-x-auto">
      <h2 className="text-lg mb-2">Stock movement history</h2>
      <table className="table">
        <thead><tr><th>Product</th><th>Type</th><th>Qty</th><th>Reference</th><th>Note</th><th>Date</th></tr></thead>
        <tbody>
          {movementsLoading && <tr><td colSpan={6}>Loading stock movements…</td></tr>}
          {movementsError && <tr><td colSpan={6}>Stock movements could not be loaded.</td></tr>}
          {(movements?.results || movements || []).map((movement: any) => <tr key={movement.id}>
            <td>{movement.product_name}</td><td>{movement.movement_type}</td><td>{movement.quantity}</td>
            <td>{movement.reference}</td><td>{movement.note}</td><td>{new Date(movement.created_at).toLocaleString()}</td>
          </tr>)}
        </tbody>
      </table>
    </div>
  </div>;
}
