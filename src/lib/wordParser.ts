/**
 * Parse a comma-, semicolon-, or newline-separated word list into unique,
 * order-preserved clean vocabulary headwords.
 */
export function parseWordInput(raw: string): string[] {
  if (!raw.trim()) return [];

  const tokens = raw.split(/[\n,;]+/g);
  const seen = new Set<string>();
  const result: string[] = [];

  for (const rawToken of tokens) {
    // Strip leading bullets, numbering (e.g. "1.", "2)", "-", "*", "•")
    const cleaned = rawToken
      .trim()
      .replace(/^(?:\d+[.)]\s*|[-*•–—]\s*)+/, '')
      .replace(/^["'“”‘’]+|["'“”‘’]+$/g, '')
      .trim();

    if (!cleaned) continue;

    const normalizedKey = cleaned.toLowerCase();
    if (seen.has(normalizedKey)) continue;

    seen.add(normalizedKey);
    result.push(cleaned);
  }

  return result;
}
