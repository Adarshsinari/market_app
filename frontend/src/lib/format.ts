export function formatDateTime(iso: string) {
  return new Date(iso).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
}

/** "size: M, colour: Black" for a variant's options, or an empty string. */
export function describeOptions(options: Record<string, string | number>) {
  return Object.entries(options)
    .map(([name, value]) => `${name}: ${value}`)
    .join(', ')
}
