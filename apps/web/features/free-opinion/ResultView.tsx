import type { Result } from "@/types/api";

function List({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <section className="mt-5">
      <h3 className="text-lg font-semibold">{title}</h3>
      <ul className="mt-1 list-disc space-y-1 pl-5">{items.map((t) => <li key={t}>{t}</li>)}</ul>
    </section>
  );
}

export function ResultView({ r }: { r: Result }) {
  return (
    <article className="rounded-lg border border-ink/15 bg-white p-5" aria-label="AI preliminary result">
      <p className="text-sm font-semibold uppercase tracking-wide text-teal-dark">AI-generated preliminary information</p>
      <h2 className="mt-1 text-2xl font-semibold">Case {r.case_ref}</h2>
      {r.mock_notice && (
        <p role="alert" className="mt-3 rounded border-l-4 border-red-700 bg-red-50 p-3 text-sm font-semibold">{r.mock_notice}</p>
      )}
      {r.escalation_message && (
        <p role="alert" className="mt-3 rounded border-l-4 border-amber bg-amber-soft p-3 text-sm">{r.escalation_message}</p>
      )}
      {r.outcome === "insufficient_quality" && (
        <p className="mt-3">The image was not clear enough, so no result is given.</p>
      )}
      <List title="What the AI noted" items={r.observations.map((o) => o.text)} />
      <List title="Things a clinician may want to check" items={r.considerations.map((o) => o.text)} />
      <List title="Recommended next steps" items={r.next_steps} />
      <List title="Limitations" items={r.limitations} />
      <p className="mt-5 text-sm text-ink/70">
        Processed {new Date(r.processed_at).toLocaleString()} ·{" "}
        {r.providers.map((p) => `${p.provider} (${p.model_version})`).join(", ") || "no provider"}
      </p>
      <p className="mt-3 rounded bg-amber-soft p-3 text-sm">{r.disclaimer}</p>
    </article>
  );
}
