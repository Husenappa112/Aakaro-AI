"use client";

import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "../../lib/api";

type AdminUser = {
  id: string;
  email: string;
  full_name: string;
  roles: string[];
  is_active: boolean;
  specialist_verification_status?: string | null;
};

type AdminCase = {
  id: string;
  case_ref: string;
  service_type: string;
  status: string;
  clinical_question?: string | null;
  user_email: string;
  assigned_specialist_user_id?: string | null;
};

export default function AdminPage() {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [cases, setCases] = useState<AdminCase[]>([]);
  const [stats, setStats] = useState<Record<string, number>>({});
  const [selectedSpecialist, setSelectedSpecialist] = useState<Record<string, string>>({});
  const [amountMinor, setAmountMinor] = useState("49900");
  const [currency, setCurrency] = useState("INR");
  const [unit, setUnit] = useState<"case" | "image">("case");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const [u, s, c] = await Promise.all([
        api<AdminUser[]>("/admin/users"),
        api<Record<string, number>>("/admin/stats"),
        api<AdminCase[]>("/admin/cases"),
      ]);
      setUsers(u);
      setStats(s);
      setCases(c);
      setError("");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load admin data.");
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const verifiedSpecialists = users.filter(
    (u) => u.roles.includes("specialist") && u.specialist_verification_status === "verified"
  );

  async function verify(id: string, action: "verify" | "reject" | "suspend") {
    try {
      await api(`/admin/specialists/${id}/verification`, { method: "POST", json: { action } });
      setNotice(`Specialist status updated (${action}).`);
      await loadAll();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not update verification.");
    }
  }

  async function assignCase(caseId: string) {
    const specialistUserId = selectedSpecialist[caseId] || verifiedSpecialists[0]?.id;
    if (!specialistUserId) {
      setError("No verified specialist selected.");
      return;
    }
    try {
      await api(`/admin/cases/${caseId}/assign`, { method: "POST", json: { specialist_user_id: specialistUserId } });
      setNotice("Case assigned to specialist.");
      await loadAll();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not assign case.");
    }
  }

  async function savePrice(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api("/admin/config/paid-opinion-price", {
        method: "POST",
        json: { amount_minor: Number(amountMinor), currency, unit },
      });
      setNotice("Paid opinion price updated.");
      setError("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update price.");
    }
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-10">
      <h1 className="text-3xl font-bold">Administration</h1>
      {error && <p role="alert" className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-red-800">{error}</p>}
      {notice && <p role="status" className="mt-4 rounded border border-emerald-200 bg-emerald-50 p-3 text-emerald-900">{notice}</p>}

      <section className="mt-6 grid grid-cols-3 gap-3">
        {Object.entries(stats).map(([key, value]) => (
          <div key={key} className="rounded border p-4"><span className="text-sm text-slate-600">{key}</span><strong className="block text-2xl">{value}</strong></div>
        ))}
      </section>

      <section className="mt-8 rounded border p-5">
        <h2 className="text-lg font-semibold">Paid Opinion Price Configuration</h2>
        <form onSubmit={savePrice} className="mt-3 flex flex-wrap items-end gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-700" htmlFor="amountMinor">Amount (minor units)</label>
            <input id="amountMinor" type="number" min={1} className="mt-1 rounded border p-2 text-sm" value={amountMinor} onChange={(e) => setAmountMinor(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700" htmlFor="currency">Currency</label>
            <input id="currency" maxLength={3} className="mt-1 w-24 rounded border p-2 text-sm uppercase" value={currency} onChange={(e) => setCurrency(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700" htmlFor="unit">Billing unit</label>
            <select id="unit" className="mt-1 rounded border p-2 text-sm" value={unit} onChange={(e) => setUnit(e.target.value as "case" | "image")}>
              <option value="case">Per case</option>
              <option value="image">Per image</option>
            </select>
          </div>
          <button type="submit" className="rounded bg-slate-900 px-4 py-2 text-sm text-white">Save price</button>
        </form>
      </section>

      <section className="mt-8 overflow-x-auto">
        <h2 className="mb-3 text-lg font-semibold">Cases Queue &amp; Assignment</h2>
        <table className="w-full border-collapse text-left text-sm">
          <thead><tr className="border-b"><th className="p-3">Case</th><th>Patient</th><th>Status</th><th>Assign Specialist</th></tr></thead>
          <tbody>
            {cases.map((c) => (
              <tr key={c.id} className="border-b">
                <td className="p-3"><strong>{c.case_ref}</strong><span className="block text-xs text-slate-600">{c.service_type}</span></td>
                <td>{c.user_email}</td>
                <td>{c.status}</td>
                <td className="p-2">
                  {c.service_type === "paid" && (c.status === "SPECIALIST_QUEUE" || c.status === "ASSIGNED") ? (
                    <div className="flex items-center gap-2">
                      <select
                        className="rounded border p-1.5 text-xs"
                        value={selectedSpecialist[c.id] || c.assigned_specialist_user_id || verifiedSpecialists[0]?.id || ""}
                        onChange={(e) => setSelectedSpecialist((s) => ({ ...s, [c.id]: e.target.value }))}
                      >
                        {verifiedSpecialists.map((sp) => (
                          <option key={sp.id} value={sp.id}>{sp.full_name} ({sp.email})</option>
                        ))}
                      </select>
                      <button className="rounded bg-blue-700 px-3 py-1.5 text-xs text-white" onClick={() => assignCase(c.id)}>Assign</button>
                    </div>
                  ) : <span className="text-xs text-slate-500">—</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="mt-8 overflow-x-auto">
        <h2 className="mb-3 text-lg font-semibold">Users &amp; Specialist Verification</h2>
        <table className="w-full border-collapse text-left">
          <thead><tr className="border-b"><th className="p-3">User</th><th>Roles</th><th>Verification</th><th>Actions</th></tr></thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className="border-b">
                <td className="p-3"><strong>{u.full_name}</strong><span className="block text-sm text-slate-600">{u.email}</span></td>
                <td>{u.roles.join(", ")}</td>
                <td className="text-sm">{u.specialist_verification_status || "—"}</td>
                <td>{u.roles.includes("specialist") && (
                  <span className="space-x-2">
                    <button className="rounded border px-2 py-1 text-sm" onClick={() => verify(u.id, "verify")}>Verify</button>
                    <button className="rounded border px-2 py-1 text-sm" onClick={() => verify(u.id, "reject")}>Reject</button>
                    <button className="rounded border px-2 py-1 text-sm" onClick={() => verify(u.id, "suspend")}>Suspend</button>
                  </span>
                )}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </main>
  );
}
