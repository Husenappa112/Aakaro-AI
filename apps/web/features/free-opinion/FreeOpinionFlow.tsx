"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, uploadWithProgress } from "@/lib/api";
import type { CaseInfo, ConsentStatus, Notice, Result, User } from "@/types/api";
import { ResultView } from "./ResultView";

const MODALITIES = [
  { value: "oral_photo", label: "Photograph of the mouth" },
  { value: "intraoral_xray", label: "Intraoral dental X-ray" },
  { value: "opg", label: "OPG (panoramic) X-ray" },
];
const btn = "rounded-md bg-teal px-5 py-3 text-sm font-semibold text-white hover:bg-teal-dark disabled:cursor-not-allowed disabled:opacity-60";

export function FreeOpinionFlow() {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [consented, setConsented] = useState(false);
  const [agree, setAgree] = useState(false);
  const [modality, setModality] = useState(MODALITIES[0].value);
  const [files, setFiles] = useState<File[]>([]);
  const [progress, setProgress] = useState<Record<string, number>>({});
  const [phase, setPhase] = useState<"idle" | "uploading" | "analysing" | "done">("idle");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Result | null>(null);
  const [caseInfo, setCaseInfo] = useState<CaseInfo | null>(null);
  const requestId = useRef(crypto.randomUUID());
  const caseId = useRef<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const me = await api<User>("/auth/me");
        setUser(me);
        const [notices, status] = await Promise.all([api<Notice[]>("/consent/notices"), api<ConsentStatus[]>("/consent/me")]);
        setNotice(notices.find((n) => n.purpose === "image_processing") ?? null);
        setConsented(!!status.find((s) => s.purpose === "image_processing")?.granted);
      } catch {
        setUser(null);
      }
    })();
  }, []);

  const fail = (e: unknown) => {
    setError(e instanceof ApiError ? e.message : "Something went wrong. Please try again.");
    setPhase("idle");
  };

  async function giveConsent() {
    try {
      await api("/consent", { json: { purpose: "image_processing" } });
      setConsented(true);
    } catch (e) {
      fail(e);
    }
  }

  const poll = useCallback(async (id: string) => {
    for (let i = 0; i < 60; i++) {
      const c = await api<CaseInfo>(`/cases/${id}`);
      setCaseInfo(c);
      if (c.status === "AI_COMPLETED") {
        setResult(await api<Result>(`/cases/${id}/result`));
        setPhase("done");
        return;
      }
      if (c.status === "AI_FAILED") throw new ApiError(0, "ai_failed", "The analysis could not be completed. You can try again.");
      await new Promise((r) => setTimeout(r, 1500));
    }
    throw new ApiError(0, "timeout", "This is taking longer than expected. Please check back shortly.");
  }, []);

  async function submit() {
    setError(null);
    setPhase("uploading");
    try {
      if (!caseId.current) {
        const c = await api<CaseInfo>("/cases/free", { json: { client_request_id: requestId.current } });
        caseId.current = c.id;
      }
      const id = caseId.current;
      for (const f of files) {
        const form = new FormData();
        form.append("file", f);
        form.append("modality", modality);
        await uploadWithProgress(`/cases/${id}/images`, form, (p) => setProgress((s) => ({ ...s, [f.name]: p })));
      }
      setPhase("analysing");
      await api(`/cases/${id}/analyze`, { method: "POST" });
      await poll(id);
    } catch (e) {
      fail(e);
    }
  }

  if (user === undefined) return <p role="status">Loading…</p>;
  if (user === null)
    return (
      <p className="rounded-md border border-ink/20 bg-white p-4">
        Please <Link className="underline" href="/login">sign in</Link> or{" "}
        <Link className="underline" href="/register">create an account</Link> to upload images.
      </p>
    );
  if (result) return <ResultView r={result} />;

  if (!consented)
    return (
      <section className="rounded-md border border-ink/20 bg-white p-4">
        <h2 className="text-lg font-semibold">{notice?.title ?? "Consent"}</h2>
        <p className="mt-2 text-sm">{notice?.text}</p>
        <label className="mt-3 flex items-start gap-2 text-sm">
          <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} className="mt-1" />
          I have read this and I agree.
        </label>
        {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
        <button className={`${btn} mt-3`} disabled={!agree} onClick={giveConsent}>Give consent</button>
      </section>
    );

  const busy = phase === "uploading" || phase === "analysing";
  return (
    <section className="space-y-4 rounded-md border border-ink/20 bg-white p-4">
      <label className="block text-sm font-medium">Image type
        <select value={modality} onChange={(e) => setModality(e.target.value)} disabled={busy}
          className="mt-1 block w-full rounded-md border border-ink/30 bg-white px-3 py-2">
          {MODALITIES.map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}
        </select>
      </label>
      <label className="block text-sm font-medium">Choose JPG or PNG files (up to 5, 10 MB each)
        <input type="file" accept="image/jpeg,image/png" multiple disabled={busy} className="mt-1 block w-full text-sm"
          onChange={(e) => setFiles(Array.from(e.target.files ?? []).slice(0, 5))} />
      </label>
      {files.length > 0 && (
        <ul className="space-y-1 text-sm">
          {files.map((f) => (
            <li key={f.name}>{f.name} {progress[f.name] !== undefined && <progress value={progress[f.name]} max={100} className="ml-2 align-middle" />}</li>
          ))}
        </ul>
      )}
      {caseInfo?.images.some((i) => i.quality_status === "poor") && (
        <p role="status" className="text-sm text-amber-dark">Some images may be unclear. Clearer images give a better result.</p>
      )}
      {error && <p role="alert" className="rounded border-l-4 border-red-700 bg-red-50 p-3 text-sm">{error}</p>}
      <button className={btn} disabled={busy || files.length === 0} onClick={submit}>
        {phase === "uploading" ? "Uploading…" : phase === "analysing" ? "Analysing…" : caseId.current ? "Retry" : "Upload and analyse"}
      </button>
    </section>
  );
}
