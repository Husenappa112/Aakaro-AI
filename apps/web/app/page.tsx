import Link from "next/link";
import { LinkButton } from "@/components/LinkButton";
import { Disclaimer } from "@/components/Disclaimer";
import { Faq } from "@/components/Faq";
import { FAQS, IMAGE_TYPES } from "@/lib/content";

export default function Home() {
  return (
    <main id="main">
      <section className="mx-auto max-w-5xl px-5 py-14 sm:py-20">
        <h1 className="max-w-2xl text-4xl font-semibold leading-tight sm:text-5xl">
          Send an oral image. Get clear next steps.
        </h1>
        <p className="mt-4 max-w-prose text-lg text-ink/80">
          AaKaro AI gives you quick, preliminary AI information about mouth photographs and dental X-rays, and lets you
          ask a qualified specialist for their opinion.
        </p>
        <div className="mt-6 max-w-prose">
          <Disclaimer />
        </div>
      </section>

      <section className="mx-auto grid max-w-5xl gap-5 px-5 md:grid-cols-2" aria-label="Services">
        <article className="rounded-lg border-l-8 border-teal bg-white p-6">
          <h2 className="text-2xl font-semibold">Free AI opinion</h2>
          <p className="mt-2 text-ink/80">
            Upload your images and receive AI-generated preliminary information. No specialist is involved.
          </p>
          <div className="mt-5">
            <LinkButton href="/free-ai-opinion">Get a free AI opinion</LinkButton>
          </div>
        </article>
        <article className="rounded-lg border-l-8 border-amber bg-white p-6">
          <h2 className="text-2xl font-semibold">Paid specialist opinion</h2>
          <p className="mt-2 text-ink/80">
            Submit your images and a question. A qualified specialist reviews your case and writes the opinion.
          </p>
          <div className="mt-5">
            <LinkButton href="/paid-specialist-opinion" tone="amber">
              Ask a specialist
            </LinkButton>
          </div>
        </article>
      </section>

      <section className="mx-auto mt-16 max-w-5xl px-5">
        <h2 className="text-2xl font-semibold">What you can upload</h2>
        <ul className="mt-3 list-disc space-y-1 pl-5">
          {IMAGE_TYPES.map((t) => (
            <li key={t}>{t}</li>
          ))}
        </ul>
        <p className="mt-2 text-sm text-ink/70">JPG and PNG files only.</p>
        <div className="mt-4">
          <LinkButton href="/how-it-works" tone="plain">
            See how it works
          </LinkButton>
        </div>
      </section>

      <section className="mx-auto mt-16 max-w-5xl px-5">
        <h2 className="text-2xl font-semibold">AI information and specialist opinion are different</h2>
        <p className="mt-2 max-w-prose text-ink/80">
          Every result is labelled. AI output is preliminary information. Only a qualified specialist can give a
          specialist opinion, and neither replaces an in-person examination. Read the{" "}
          <Link className="underline" href="/medical-limitations">
            medical limitations
          </Link>
          .
        </p>
      </section>

      <section className="mx-auto mt-16 max-w-3xl px-5">
        <h2 className="mb-4 text-2xl font-semibold">Common questions</h2>
        <Faq items={FAQS.slice(0, 4)} />
      </section>
    </main>
  );
}
