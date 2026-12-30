import { openDB } from "idb";
import type { DBSchema, IDBPDatabase } from "idb";

interface JiraniDB extends DBSchema {
  sales: {
    key: string;
    value: { id: string; payload: any; synced: boolean; createdAt: number };
    indexes: { "by-created": number };
  };
}

let dbPromise: Promise<IDBPDatabase<JiraniDB>> | null = null;
function getDB() {
  if (!dbPromise) {
    dbPromise = openDB<JiraniDB>("jirani-pay", 1, {
      upgrade(db) {
        const store = db.createObjectStore("sales", { keyPath: "id" });
        store.createIndex("by-created", "createdAt");
      },
    });
  }
  return dbPromise;
}

export const offlineStore = {
  async saveSale(payload: any) {
    const db = await getDB();
    const id = payload.offline_id || `offline_${Date.now()}_${Math.random().toString(36).slice(2)}`;
    await db.put("sales", { id, payload, synced: false, createdAt: Date.now() });
    return id;
  },
  async listPending() {
    const db = await getDB();
    return db.getAllFromIndex("sales", "by-created");
  },
  async markSynced(id: string) {
    const db = await getDB();
    const sale = await db.get("sales", id);
    if (sale) { sale.synced = true; await db.put("sales", sale); }
  },
  async clear(id: string) {
    const db = await getDB();
    await db.delete("sales", id);
  },
};
