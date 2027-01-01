/**
 * Product ID: PROD-TRN-UICORE | Service ID: SVC-TRN-BLUEPRINTS
 * Function ID: FN-BLUEPRINT-COMPOSER | Version: 1.0.0 | License: MIT
 */

import { safeUrl } from "./safe-url.js";

const NAME_RE = /^[a-z][a-z0-9-]*$/;
const BLOCKED_TAGS = new Set(["script", "style", "iframe", "object", "embed", "base", "meta", "link"]);
const URL_ATTRS = new Set(["href", "src", "action", "formaction", "poster"]);

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function resolveBinding(expr, data) {
  if (typeof expr !== "string" || !expr.startsWith("{{") || !expr.endsWith("}}")) return expr;
  const path = expr.slice(2, -2).trim().split(".");
  let cur = data;
  for (const key of path) cur = cur?.[key];
  return cur ?? "";
}

export function composeBlueprint(node, data = {}) {
  if (typeof node === "string") return escapeHtml(resolveBinding(node, data));
  if (!node || typeof node.tag !== "string") return "";
  if (!NAME_RE.test(node.tag) || BLOCKED_TAGS.has(node.tag)) return "";

    const attrs = Object.entries(node.attrs || {})
      .map(([k, v]) => {
        if (!NAME_RE.test(k) || k.startsWith("on") || k === "srcdoc") return "";
        const resolved = resolveBinding(v, data);
        if (resolved === false || resolved === null || resolved === undefined) return "";
        if (resolved === true) return ` ${k}`;
        const out = URL_ATTRS.has(k) ? safeUrl(resolved) : resolved;
        return ` ${k}="${escapeHtml(out)}"`;
      })
      .join("");

    const list = Array.isArray(node.children) ? node.children : [node.children ?? ""];
    const children = list.map((c) => composeBlueprint(c, data)).join("");
    return `<${node.tag}${attrs}>${children}</${node.tag}>`;
}
