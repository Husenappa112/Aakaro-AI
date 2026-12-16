export function Page({ title, intro, children }: { title: string; intro?: string; children: React.ReactNode }) {
  return (
    <main id="main" className="mx-auto max-w-3xl px-5 py-12 sm:py-16">
      <h1 className="text-3xl font-semibold sm:text-4xl">{title}</h1>
      {intro && <p className="mt-3 max-w-prose text-lg text-ink/80">{intro}</p>}
      <div className="mt-8 space-y-8">{children}</div>
    </main>
  );
}

export function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h2 className="text-xl font-semibold">{title}</h2>
      <div className="mt-2 max-w-prose space-y-3 text-ink/90">{children}</div>
    </section>
  );
}

export function Draft({ children }: { children: React.ReactNode }) {
  return (
    <p className="rounded-md border border-ink/20 bg-white p-4 text-sm">
      <strong>Draft: </strong>
      {children}
    </p>
  );
}
