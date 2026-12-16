"use client";

import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "../../lib/api";

type Notification = {
  id: string;
  case_id: string | null;
  event_type: string;
  channel: string;
  status: string;
  created_at: string;
};

export default function NotificationsPage() {
  const [items, setItems] = useState<Notification[]>([]);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const list = await api<Notification[]>("/notifications");
      setItems(list);
      setError("");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load notifications.");
      setItems([]);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function ack(id: string) {
    try {
      await api(`/notifications/${id}/delivered`, { method: "POST" });
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not update notification.");
    }
  }

  return (
    <main className="mx-auto max-w-3xl px-4 py-10">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Notifications</h1>
        <button className="rounded border px-3 py-1.5 text-sm hover:bg-slate-50" onClick={load}>Refresh</button>
      </div>
      {error && <p role="alert" className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-red-800">{error}</p>}
      <div className="mt-6 space-y-3">
        {items.map((item) => (
          <article key={item.id} className="flex items-center justify-between rounded border p-4">
            <div>
              <strong>{item.event_type}</strong>
              <p className="text-sm text-slate-600">{item.channel} · {item.status}</p>
            </div>
            {item.status !== "delivered" && (
              <button className="rounded border px-3 py-1 text-xs hover:bg-slate-50" onClick={() => ack(item.id)}>
                Mark read
              </button>
            )}
          </article>
        ))}
        {items.length === 0 && !error && <p className="text-slate-600">No notifications yet.</p>}
      </div>
    </main>
  );
}
