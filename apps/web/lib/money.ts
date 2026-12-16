/** Amounts are integers in the smallest currency unit (e.g. paise). */
export function formatMoney(minor: number, currency: string): string {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency }).format(minor / 100);
}
