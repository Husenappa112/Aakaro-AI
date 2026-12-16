import Link from "next/link";

type Props = { href: string; children: React.ReactNode; tone?: "teal" | "amber" | "plain" };

const TONES = {
  teal: "bg-teal text-white hover:bg-teal-dark",
  amber: "bg-amber text-ink hover:brightness-95",
  plain: "border border-ink/30 text-ink hover:bg-white",
};

export function LinkButton({ href, children, tone = "teal" }: Props) {
  return (
    <Link
      href={href}
      className={`inline-block rounded-md px-5 py-3 text-sm font-semibold ${TONES[tone]}`}
    >
      {children}
    </Link>
  );
}
