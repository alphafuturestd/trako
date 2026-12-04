export const campaignKeys = [
  "utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "utm_id",
  "gclid", "gbraid", "wbraid",
];

export function campaignParams(url) {
  const accepted = new URLSearchParams();
  for (const key of campaignKeys) {
    const values = url.searchParams.getAll(key);
    const value = values[0];
    // Accept compact campaign labels and opaque click IDs, not URLs or free text.
    if (values.length === 1 && /^[a-z0-9_~-][a-z0-9_.~-]{0,99}$/i.test(value) &&
        !/\d{7,}/.test(key.startsWith("utm_") ? value : "") && !value.includes("..")) {
      accepted.set(key, value);
    }
  }
  return accepted;
}
