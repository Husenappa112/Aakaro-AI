import Link from "next/link";
import { DISCLAIMER, FOOTER_LINKS } from "@/lib/content";

export function SiteFooter() {
  return (
    <footer className="mt-16 bg-ink text-white">
      <div className="mx-auto max-w-5xl px-5 py-10 text-sm">
        <p className="max-w-prose text-white/80">{DISCLAIMER}</p>
        <nav aria-label="Footer" className="mt-6 flex flex-wrap gap-x-6 gap-y-2">
          {FOOTER_LINKS.map((l) => (
            <Link key={l.href} href={l.href} className="underline-offset-4 hover:underline">
              {l.label}
            </Link>
          ))}
          <Link href="/contact" className="underline-offset-4 hover:underline">
            Contact
          </Link>
        </nav>
        <p className="mt-6 text-white/60">Concept proposed by Dr Abhishek Bhadranna. Under development; not a validated diagnostic product.</p>
      </div>
    </footer>
  );
}
