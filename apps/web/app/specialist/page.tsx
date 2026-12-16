"use client";

import { useCallback, useEffect, useState } from "react";
import { API_BASE, api, ApiError } from "../../lib/api";

type Opinion = {
  id: string;
  case_id: string;
  version: number;
  status: string;
  provisional_opinion?: string | null;
  limitations?: string | null;
  further_examination_required?: boolean | null;
  biopsy_consideration?: string | null;
  referral_recommendation?: string | null;
};

type SpecialistImage = {
  id: string;
  modality: string;
  original_filename?: string | null;
  content_type: string;
};

type SpecialistCase = {
  id: string;
  case_ref: string;
  status: string;
  clinical_question?: string | null;
  image_count: number;
  images: SpecialistImage[];
  opinion?: Opinion | null;
};

type ReportItem = { id: string; report_type: string; version: number; created_at: string };

export default function SpecialistPage() {
  const [cases, setCases] = useState<SpecialistCase[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [selected, setSelected] = useState<SpecialistCase | null>(null);
  const [opinion, setOpinion] = useState("");
  const [limitations, setLimitations] = useState("");
  const [furtherExam, setFurtherExam] = useState<boolean>(false);
  const [biopsy, setBiopsy] = useState("not_indicated");
  const [referral, setReferral] = useState("");
  const [reports, setReports] = useState<ReportItem[]>([]);

  const loadCases = useCallback(async (keepSelectedId?: string) => {
    try {
      const list = await api<SpecialistCase[]>("/specialist/cases");
      setCases(list);
      if (keepSelectedId) {
        const match = list.find((c) => c.id === keepSelectedId) ?? null;
        setSelected(match);
      }
      setError("");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load specialist inbox.");
    }
  }, []);

  useEffect(() => {
    loadCases();
  }, [loadCases]);

  function selectCase(item: SpecialistCase) {
    setSelected(item);
    setOpinion(item.opinion?.provisional_opinion || "");
    setLimitations(item.opinion?.limitations || "");
    setFurtherExam(Boolean(item.opinion?.further_examination_required));
    setBiopsy(item.opinion?.biopsy_consideration || "not_indicated");
    setReferral(item.opinion?.referral_recommendation || "");
    setNotice("");
    api<ReportItem[]>(`/reports/cases/${item.id}`).then(setReports).catch(() => setReports([]));
  }

  async function startReview() {
    if (!selected) return;
    try {
      await api(`/specialist/cases/${selected.id}/start`, { method: "POST" });
      setNotice("Case moved to IN_REVIEW.");
      await loadCases(selected.id);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start review.");
    }
  }

  async function requestInfo() {
    if (!selected) return;
    try {
      await api(`/specialist/cases/${selected.id}/request-info`, { method: "POST" });
      setNotice("Patient notified that more information is needed.");
      await loadCases(selected.id);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not request information.");
    }
  }

  async function save() {
    if (!selected || opinion.trim().length < 10) {
      setError("Provisional opinion must be at least 10 characters.");
      return;
    }
    try {
      await api(`/specialist/cases/${selected.id}/opinion`, {
        method: "PUT",
        json: {
          provisional_opinion: opinion,
          limitations: limitations || null,
          further_examination_required: furtherExam,
          biopsy_consideration: biopsy || null,
          referral_recommendation: referral || null,
        },
      });
      setError("");
      setNotice("Draft opinion saved.");
      await loadCases(selected.id);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save the opinion.");
    }
  }

  async function submit() {
    if (!selected) return;
    try {
      await api(`/specialist/cases/${selected.id}/submit`, { method: "POST" });
      setError("");
      setNotice("Opinion submitted (immutable) and case completed.");
      await loadCases(selected.id);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not submit the opinion.");
    }
  }

  async function generateReport() {
    if (!selected) return;
    try {
      await api(`/reports/cases/${selected.id}/specialist`, { method: "POST" });
      const list = await api<ReportItem[]>(`/reports/cases/${selected.id}`);
      setReports(list);
      setNotice("Specialist PDF report generated.");
      setError("");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not generate report.");
    }
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-10">
      <h1 className="text-3xl font-bold">Specialist Corner</h1>
      <p className="mt-2 text-slate-600">Verified specialists can review assigned paid cases, record versioned opinions, and generate PDF reports.</p>
      {error && <p role="alert" className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-red-800">{error}</p>}
      {notice && <p role="status" className="mt-4 rounded border border-emerald-200 bg-emerald-50 p-3 text-emerald-900">{notice}</p>}
      <div className="mt-8 grid gap-6 md:grid-cols-[300px_1fr]">
        <div className="space-y-2">
          {cases.length === 0 && <p className="text-sm text-slate-600">No assigned cases in your inbox.</p>}
          {cases.map((item) => (
            <button
              key={item.id}
              className={`w-full rounded border p-3 text-left hover:bg-slate-50 ${selected?.id === item.id ? "border-blue-600 bg-blue-50/40" : ""}`}
              onClick={() => selectCase(item)}
            >
              <strong>{item.case_ref}</strong>
              <span className="block text-sm text-slate-600">{item.status} · {item.image_count} image(s)</span>
            </button>
          ))}
        </div>
        {selected ? (
          <section className="space-y-5 rounded border p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-xl font-semibold">{selected.case_ref}</h2>
                <span className="text-sm text-slate-600">Status: {selected.status}</span>
              </div>
              <div className="flex gap-2">
                {selected.status === "ASSIGNED" && (
                  <button className="rounded border px-3 py-1.5 text-sm hover:bg-slate-50" onClick={startReview}>Start review</button>
                )}
                {(selected.status === "ASSIGNED" || selected.status === "IN_REVIEW") && (
                  <button className="rounded border px-3 py-1.5 text-sm hover:bg-slate-50" onClick={requestInfo}>Request more info</button>
                )}
              </div>
            </div>

            <div>
              <h3 className="text-sm font-medium text-slate-700">Clinical question</h3>
              <p className="mt-1 whitespace-pre-wrap rounded bg-slate-50 p-3 text-sm">{selected.clinical_question || "No clinical question."}</p>
            </div>

            {selected.images.length > 0 && (
              <div>
                <h3 className="text-sm font-medium text-slate-700">Case images</h3>
                <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-3">
                  {selected.images.map((img) => (
                    <a
                      key={img.id}
                      href={`${API_BASE}/specialist/cases/${selected.id}/images/${img.id}/file`}
                      target="_blank"
                      rel="noreferrer"
                      className="block overflow-hidden rounded border p-2 text-xs hover:bg-slate-50"
                    >
                      <span className="block font-medium">{img.modality}</span>
                      <span className="block truncate text-slate-600">{img.original_filename || img.id}</span>
                    </a>
                  ))}
                </div>
              </div>
            )}

            <div className="space-y-3">
              <label className="block text-sm font-medium" htmlFor="opinion">Provisional opinion</label>
              <textarea id="opinion" className="min-h-32 w-full rounded border p-3" value={opinion} onChange={(e) => setOpinion(e.target.value)} />

              <label className="block text-sm font-medium" htmlFor="limitations">Limitations</label>
              <textarea id="limitations" className="min-h-20 w-full rounded border p-2 text-sm" value={limitations} onChange={(e) => setLimitations(e.target.value)} />

              <div className="grid gap-3 sm:grid-cols-2">
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={furtherExam} onChange={(e) => setFurtherExam(e.target.checked)} />
                  Further clinical examination required
                </label>
                <div>
                  <label className="block text-xs font-medium text-slate-700" htmlFor="biopsy">Biopsy consideration</label>
                  <select id="biopsy" className="mt-1 w-full rounded border p-2 text-sm" value={biopsy} onChange={(e) => setBiopsy(e.target.value)}>
                    <option value="not_indicated">Not indicated</option>
                    <option value="consider">Consider</option>
                    <option value="recommended">Recommended</option>
                  </select>
                </div>
              </div>

              <label className="block text-sm font-medium" htmlFor="referral">Referral recommendation</label>
              <input id="referral" className="w-full rounded border p-2 text-sm" value={referral} onChange={(e) => setReferral(e.target.value)} />
            </div>

            <div className="flex flex-wrap gap-3">
              <button className="rounded bg-slate-800 px-4 py-2 text-white" onClick={save}>Save draft</button>
              <button className="rounded bg-blue-700 px-4 py-2 text-white" onClick={submit}>Submit immutable opinion</button>
              {selected.opinion?.status === "submitted" && (
                <button className="rounded bg-emerald-700 px-4 py-2 text-white" onClick={generateReport}>Generate PDF Report</button>
              )}
            </div>

            {reports.length > 0 && (
              <div className="border-t pt-4">
                <h3 className="text-sm font-medium text-slate-700">Generated reports</h3>
                <ul className="mt-2 space-y-1 text-sm">
                  {reports.map((r) => (
                    <li key={r.id}>
                      <a className="text-blue-700 underline" href={`${API_BASE}/reports/${r.id}/file`} target="_blank" rel="noreferrer">
                        Download {r.report_type} report (v{r.version}) PDF
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        ) : <p className="text-slate-600">Select an assigned case.</p>}
      </div>
    </main>
  );
}
