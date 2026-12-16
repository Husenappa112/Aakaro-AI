"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api, ApiError, uploadWithProgress } from "@/lib/api";
import { formatMoney } from "@/lib/money";
import type { Checkout, ConsentStatus, Notice, Offer, PaidCase, User } from "@/types/api";

type Step = "consent" | "whatsapp" | "email" | "question" | "images" | "review" | "pay" | "waiting" | "done" | "failed";
type Msg = { from: "bot" | "you"; text: string };
const PHONE = /^\+[1-9]\d{7,14}$/;
const MODALITIES = [
  { value: "oral_photo", label: "Photograph of the mouth" },
  { value: "intraoral_xray", label: "Intraoral dental X-ray" },
  { value: "opg", label: "OPG (panoramic) X-ray" },
];
const btn = "rounded-md bg-amber px-5 py-3 text-sm font-semibold text-ink hover:brightness-95 disabled:cursor-not-allowed disabled:opacity-60";
const field = "mt-1 block w-full rounded-md border border-ink/30 bg-white px-3 py-2";

export function PaidFlow() {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [offer, setOffer] = useState<Offer | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [step, setStep] = useState<Step>("consent");
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [agree, setAgree] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [modality, setModality] = useState(MODALITIES[0].value);
  const [files, setFiles] = useState<File[]>([]);
  const [progress, setProgress] = useState<Record<string, number>>({});
  const [uploaded, setUploaded] = useState(0);
  const [checkout, setCheckout] = useState<Checkout | null>(null);
  const [paidCase, setPaidCase] = useState<PaidCase | null>(null);
  const data = useRef({ whatsapp: "", email: "", question: "" });
  const caseId = useRef<string | null>(null);
  const requestId = useRef(crypto.randomUUID());
  const bottom = useRef<HTMLLIElement>(null);

  const say = (...texts: string[]) => setMsgs((m) => [...m, ...texts.map((text) => ({ from: "bot" as const, text }))]);
  const you = (text: string) => setMsgs((m) => [...m, { from: "you", text }]);
  const fail = (e: unknown) => setError(e instanceof ApiError ? e.message : "Something went wrong. Please try again.");
  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "nearest" });
  }, [msgs, step]);

  useEffect(() => {
    (async () => {
      try {
        const me = await api<User>("/auth/me");
        const [o, notices, consents] = await Promise.all([
          api<Offer>("/paid/offer"), api<Notice[]>("/consent/notices"), api<ConsentStatus[]>("/consent/me"),
        ]);
        setUser(me);
        setOffer(o);
        setNotice(notices.find((n) => n.purpose === "specialist_review") ?? null);
        if (o.available && o.amount_minor && o.currency) {
          const price = `${formatMoney(o.amount_minor, o.currency)}${o.unit === "image" ? " per image" : " per case"}`;
          say("Hello. I'm the AaKaro guided assistant, an automated helper. I collect your details so a qualified specialist can review your images. I cannot diagnose or give medical advice.",
            `The fee is ${price}. You will see the total before you pay.${o.response_time_text ? ` Expected response time: ${o.response_time_text}.` : ""}`);
          if (consents.find((c) => c.purpose === "specialist_review")?.granted) {
            setStep("whatsapp");
            say("What is your WhatsApp number? Please include the country code, e.g. +919876543210.");
          } else say("First, I need your consent to share your case with a specialist.");
        }
      } catch {
        setUser(null);
      }
    })();
  }, []);

  async function consent() {
    setError(null);
    try {
      await api("/consent", { json: { purpose: "specialist_review" } });
      you("I agree.");
      setStep("whatsapp");
      say("Thank you. What is your WhatsApp number? Please include the country code, e.g. +919876543210.");
    } catch (e) { fail(e); }
  }

  async function submitText() {
    const v = input.trim();
    setError(null);
    if (step === "whatsapp") {
      if (!PHONE.test(v)) return setError("Please use international format, e.g. +919876543210.");
      data.current.whatsapp = v; you(v); setInput(""); setStep("email"); say("And your email address?");
    } else if (step === "email") {
      if (!/^\S+@\S+\.\S+$/.test(v)) return setError("That email address does not look right.");
      data.current.email = v; you(v); setInput(""); setStep("question"); say("What would you like to ask the specialist? Please describe your concern (at least 10 characters).");
    } else if (step === "question") {
      if (v.length < 10) return setError("Please write at least 10 characters.");
      data.current.question = v; you(v); setInput("");
      setBusy(true);
      try {
        if (!caseId.current) {
          const c = await api<PaidCase>("/paid/cases", { json: { whatsapp_number: data.current.whatsapp, email: data.current.email,
            clinical_question: v, client_request_id: requestId.current } });
          caseId.current = c.id; setPaidCase(c);
        }
        setStep("images"); say("Now please add your images (JPG or PNG, up to 5).");
      } catch (e) { fail(e); } finally { setBusy(false); }
    }
  }

  async function uploadAll() {
    setBusy(true); setError(null);
    try {
      for (const f of files) {
        const form = new FormData();
        form.append("file", f); form.append("modality", modality);
        await uploadWithProgress(`/cases/${caseId.current}/images`, form, (p) => setProgress((s) => ({ ...s, [f.name]: p })));
      }
      const c = await api<PaidCase>(`/cases/${caseId.current}`);
      setPaidCase(c); setUploaded(c.images.length);
      you(`${files.length} image(s) uploaded.`);
      setStep("review");
      if (offer?.amount_minor && offer.currency) {
        const n = offer.unit === "image" ? c.images.length : 1;
        say(`You have ${c.images.length} image(s). Your total will be ${formatMoney(offer.amount_minor * n, offer.currency)}. Shall I take you to payment?`);
      }
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  async function startPayment() {
    setBusy(true); setError(null);
    try {
      const c = await api<Checkout>(`/paid/cases/${caseId.current}/checkout`, { method: "POST" });
      setCheckout(c); setStep("pay");
      say(c.client_payload.sandbox ? "This is a SANDBOX payment for development. No real money moves." : "This build cannot open the payment provider's checkout yet.");
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  async function simulate(outcome: "paid" | "failed") {
    setBusy(true); setError(null);
    try {
      await api("/paid/dev/simulate-payment", { json: { order_id: checkout?.order_id, outcome } });
      setStep("waiting");
      for (let i = 0; i < 20; i++) {  // the case status, not this button, is the source of truth
        const c = await api<PaidCase>(`/cases/${caseId.current}`);
        setPaidCase(c);
        if (c.status === "SPECIALIST_QUEUE") { setStep("done"); say("Payment confirmed. Your case has been sent to our specialists."); return; }
        if (c.status === "PAYMENT_FAILED") { setStep("failed"); say("The payment did not go through. You can try again."); return; }
        await new Promise((r) => setTimeout(r, 1000));
      }
      fail(new ApiError(0, "timeout", "We are still waiting for payment confirmation. Please check back shortly."));
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  if (user === undefined) return <p role="status">Loading…</p>;
  if (user === null)
    return (
      <p className="rounded-md border border-ink/20 bg-white p-4">
        Please <Link className="underline" href="/login">sign in</Link> or <Link className="underline" href="/register">create an account</Link> to start a specialist case.
      </p>
    );
  if (!offer?.available)
    return <p role="status" className="rounded-md border border-ink/20 bg-white p-4">Not available yet: the specialist opinion fee has not been set.</p>;

  return (
    <section aria-label="Guided assistant" className="rounded-md border border-ink/20 bg-white p-4">
      <ul className="max-h-96 space-y-2 overflow-y-auto" aria-live="polite">
        {msgs.map((m, i) => (
          <li key={i} className={`max-w-[85%] rounded-lg px-3 py-2 text-sm ${m.from === "bot" ? "bg-teal-soft" : "ml-auto bg-amber-soft"}`}>{m.text}</li>
        ))}
        <li ref={bottom} aria-hidden="true" />
      </ul>

      <div className="mt-4 space-y-3">
        {step === "consent" && (
          <>
            <p className="text-sm">{notice?.text}</p>
            <label className="flex items-start gap-2 text-sm"><input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} className="mt-1" />I have read this and I agree.</label>
            <button className={btn} disabled={!agree} onClick={consent}>Give consent</button>
          </>
        )}
        {(step === "whatsapp" || step === "email" || step === "question") && (
          <form onSubmit={(e) => { e.preventDefault(); submitText(); }} className="space-y-2">
            <label className="block text-sm">Your answer
              {step === "question" ? <textarea className={field} rows={4} maxLength={2000} value={input} onChange={(e) => setInput(e.target.value)} />
                : <input className={field} type={step === "email" ? "email" : "tel"} value={input} onChange={(e) => setInput(e.target.value)} />}
            </label>
            <button className={btn} type="submit" disabled={busy || !input.trim()}>Send</button>
          </form>
        )}
        {step === "images" && (
          <>
            <label className="block text-sm font-medium">Image type
              <select className={field} value={modality} disabled={busy} onChange={(e) => setModality(e.target.value)}>
                {MODALITIES.map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}
              </select>
            </label>
            <label className="block text-sm font-medium">Choose JPG or PNG files
              <input type="file" accept="image/jpeg,image/png" multiple disabled={busy} className="mt-1 block w-full text-sm"
                onChange={(e) => setFiles(Array.from(e.target.files ?? []).slice(0, 5))} />
            </label>
            {files.map((f) => <p key={f.name} className="text-sm">{f.name} {progress[f.name] !== undefined && <progress value={progress[f.name]} max={100} />}</p>)}
            <button className={btn} disabled={busy || files.length === 0} onClick={uploadAll}>{busy ? "Uploading…" : uploaded ? "Retry upload" : "Upload images"}</button>
          </>
        )}
        {step === "review" && <button className={btn} disabled={busy} onClick={startPayment}>Continue to payment</button>}
        {step === "pay" && checkout?.client_payload.sandbox && (
          <div className="flex flex-wrap gap-3">
            <button className={btn} disabled={busy} onClick={() => simulate("paid")}>Sandbox: simulate successful payment</button>
            <button className="rounded-md border border-ink/30 px-5 py-3 text-sm" disabled={busy} onClick={() => simulate("failed")}>Sandbox: simulate failed payment</button>
          </div>
        )}
        {step === "waiting" && <p role="status" className="text-sm">Waiting for payment confirmation…</p>}
        {step === "failed" && <button className={btn} disabled={busy} onClick={startPayment}>Try payment again</button>}
        {step === "done" && paidCase && (
          <p className="rounded bg-teal-soft p-3 text-sm">
            <strong>Case {paidCase.case_ref}</strong> is confirmed. Keep this reference.{" "}
            {offer.response_time_text ? `Expected response time: ${offer.response_time_text}.` : "An expected response time has not been set yet."}
          </p>
        )}
        {error && <p role="alert" className="rounded border-l-4 border-red-700 bg-red-50 p-3 text-sm">{error}</p>}
      </div>
    </section>
  );
}
