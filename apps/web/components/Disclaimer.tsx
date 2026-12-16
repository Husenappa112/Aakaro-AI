import { DISCLAIMER } from "@/lib/content";

export function Disclaimer() {
  return (
    <p role="note" className="rounded-md border-l-4 border-amber bg-amber-soft p-4 text-sm text-ink">
      {DISCLAIMER}
    </p>
  );
}
