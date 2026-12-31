import assert from "node:assert/strict";
import test from "node:test";
import { composeBlueprint } from "./compose.js";

test("script URLs are neutralised, ordinary links kept", () => {
  const link = (u) => composeBlueprint({ tag: "a", attrs: { href: "{{u}}" } }, { u });
  for (const bad of ["javascript:alert(1)", " JaVaScRiPt:alert(1)", "java\tscript:alert(1)", "data:text/html,x"]) {
    assert.equal(link(bad), '<a href="#"></a>', bad);
  }
  for (const ok of ["https://trancendos.com/a", "/townhall", "#main", "mailto:a@example.org"]) {
    assert.equal(link(ok), `<a href="${ok}"></a>`, ok);
  }
});

test("injected tags, blocked tags and event handlers are dropped", () => {
  assert.equal(composeBlueprint({ tag: "img src=x onerror=alert(1)" }), "");
  assert.equal(composeBlueprint({ tag: "script", children: ["x"] }), "");
  assert.equal(composeBlueprint({ tag: "p", attrs: { onclick: "x()", "a b": "1" } }), "<p></p>");
});

test("text is escaped", () => {
  assert.equal(composeBlueprint({ tag: "p", children: ["<b>"] }), "<p>&lt;b&gt;</p>");
});

test("a single child that is not in a list is rendered, not a crash", () => {
  assert.equal(composeBlueprint({ tag: "p", children: "x" }), "<p>x</p>");
  assert.equal(composeBlueprint({ tag: "p", children: { tag: "b" } }), "<p><b></b></p>");
});
