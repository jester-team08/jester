// Counts characters as the user sees them, so "ğüşıöç" counts 6 (SDD-ST-SET-02).
export function charCount(value: string): number {
  return [...value].length;
}

// Cuts a text to at most `max` characters (used by maxLength-like inputs).
export function clip(value: string, max: number): string {
  const chars = [...value];
  return chars.length > max ? chars.slice(0, max).join("") : value;
}

export function formatBytes(bytes: number, locale: string): string {
  const fmt = (n: number) => new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(n);
  if (bytes >= 1024 * 1024) return `${fmt(bytes / (1024 * 1024))} MB`;
  if (bytes >= 1024) return `${fmt(bytes / 1024)} KB`;
  return `${bytes} B`;
}
