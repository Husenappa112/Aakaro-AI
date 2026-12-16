import Link from "next/link";
import { NAV } from "@/lib/content";

export function SiteHeader() {
  return (
    <header className="border-b border-ink/10 bg-white">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:bg-white focus:p-2">
        Skip to content
      </a>
      <div className="mx-auto flex max-w-5xl items-center justify-between px-5 py-4">
        <Link href="/" className="font-display text-xl font-semibold">
          AaKaro AI
        </Link>
        <nav aria-label="Main" className="hidden gap-6 text-sm md:flex">
          {NAV.map((n) => (
            <Link key={n.href} href={n.href} className="hover:text-teal-dark">
              {n.label}
            </Link>
          ))}
        </nav>
        <details className="relative md:hidden">
          <summary className="cursor-pointer list-none rounded-md border border-ink/30 px-3 py-2 text-sm">Menu</summary>
          <nav aria-label="Mobile" className="absolute right-0 z-10 mt-2 w-56 rounded-md border border-ink/15 bg-white p-2 shadow">
            {NAV.map((n) => (
              <Link key={n.href} href={n.href} className="block rounded px-3 py-2 text-sm hover:bg-teal-soft">
                {n.label}
              </Link>
            ))}
          </nav>
        </details>
      </div>
    </header>
  );
}
