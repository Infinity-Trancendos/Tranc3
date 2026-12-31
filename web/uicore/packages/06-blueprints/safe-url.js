/** Allow only link schemes that cannot run script. Relative URLs are allowed. */
const SAFE_SCHEMES = new Set(["http:", "https:", "mailto:", "tel:"]);

export function safeUrl(value) {
  const text = String(value ?? "");
  try {
    return SAFE_SCHEMES.has(new URL(text, "https://relative.invalid/").protocol) ? text : "#";
  } catch {
    return "#";
  }
}
