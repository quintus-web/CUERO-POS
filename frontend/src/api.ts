import axios from "axios";

const API = axios.create({ baseURL: import.meta.env.VITE_API_URL || "/api" });

API.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

API.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);
export default API;

export type Product = {
  id: number; name: string; sku: string; barcode: string | null; category: number | null;
  supplier: number | null; cost_price: string; selling_price: string; quantity: number;
  reorder_level: number; unit: string; is_active: boolean;
};
export type Sale = { id: number; transaction_id: string; offline_id: string | null; cashier: number; cashier_name?: string; customer_name: string; customer_phone: string; subtotal: string; discount: string; total: string; payment_method: string; cash_amount: string; mpesa_amount: string; mpesa_reference: string; status: string; is_synced: boolean; created_at: string; items: any[] };

export const api = {
  products: (params?: any) => API.get("/products/", { params }).then(r => r.data),
  product: (id: number) => API.get(`/products/${id}/`).then(r => r.data),
  createProduct: (data: any) => API.post("/products/", data).then(r => r.data),
  updateProduct: (id: number, data: any) => API.patch(`/products/${id}/`, data).then(r => r.data),
  categories: () => API.get("/categories/").then(r => r.data),
  suppliers: () => API.get("/suppliers/").then(r => r.data),
  createSupplier: (data: any) => API.post("/suppliers/", data).then(r => r.data),
  updateSupplier: (id: number, data: any) => API.patch(`/suppliers/${id}/`, data).then(r => r.data),
  customers: () => API.get("/customers/").then(r => r.data),
  createCustomer: (data: any) => API.post("/customers/", data).then(r => r.data),
  expenses: () => API.get("/expenses/").then(r => r.data),
  createExpense: (data: any) => API.post("/expenses/", data).then(r => r.data),
  printServices: () => API.get("/print-services/").then(r => r.data),
  sales: (params?: any) => API.get("/sales/", { params }).then(r => r.data),
  sale: (id: number) => API.get(`/sales/${id}/`).then(r => r.data),
  createSale: (data: any) => API.post("/sales/", data).then(r => r.data),
  returns: () => API.get("/sale-returns/").then(r => r.data),
  printJobs: () => API.get("/print-jobs/").then(r => r.data),
  createPrintJob: (data: any) => API.post("/print-jobs/", data).then(r => r.data),
  purchaseOrders: () => API.get("/purchase-orders/").then(r => r.data),
  createPurchaseOrder: (data: any) => API.post("/purchase-orders/", data).then(r => r.data),
  createPurchaseItem: (data: any) => API.post("/purchase-items/", data).then(r => r.data),
  receivePurchaseOrder: (id: number) => API.post(`/purchase-orders/${id}/receive/`).then(r => r.data),
  summary: () => API.get("/reports/summary/").then(r => r.data),
  salesByDay: (params?: any) => API.get("/reports/sales-by-day/", { params }).then(r => r.data),
  pnl: (params?: any) => API.get("/reports/pnl/", { params }).then(r => r.data),
  lowStock: () => API.get("/products/low_stock/").then(r => r.data),
  stockMovements: (params?: any) => API.get("/stock-movements/", { params }).then(r => r.data),
  stockAdjustments: (params?: any) => API.get("/stock-adjustments/", { params }).then(r => r.data),
  createStockAdjustment: (data: any) => API.post("/stock-adjustments/", data).then(r => r.data),
  users: () => API.get("/users/").then(r => r.data),
  auditLogs: () => API.get("/audit-logs/").then(r => r.data),
  createUser: (data: any) => API.post("/users/", data).then(r => r.data),
  login: (data: any) => API.post("/auth/token/", data).then(r => r.data),
  currentUser: () => API.get("/auth/me/").then(r => r.data),
  dailyPdf: (date: string) => API.get("/reports/daily-pdf/", { params: { date }, responseType: "blob" }).then(r => r.data),
  settings: () => API.get("/settings/").then(r => r.data),
  createSetting: (data: any) => API.post("/settings/", data).then(r => r.data),
};
