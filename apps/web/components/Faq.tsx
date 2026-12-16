export function Faq({ items }: { items: { q: string; a: string }[] }) {
  return (
    <div className="divide-y divide-ink/15 rounded-md border border-ink/15 bg-white">
      {items.map((f) => (
        <details key={f.q} className="group p-4">
          <summary className="cursor-pointer font-medium">{f.q}</summary>
          <p className="mt-2 max-w-prose text-ink/80">{f.a}</p>
        </details>
      ))}
    </div>
  );
}
