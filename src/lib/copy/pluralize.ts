/** Noun that agrees with a count. The number is shown separately, as on a stat card. */
export function pluralWord(count: number, singular: string, plural = `${singular}s`): string {
  return count === 1 ? singular : plural;
}

/** "1 licensed home" or "2 licensed homes". */
export function pluralize(count: number, singular: string, plural = `${singular}s`): string {
  return `${count} ${pluralWord(count, singular, plural)}`;
}
