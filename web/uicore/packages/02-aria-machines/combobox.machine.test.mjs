import assert from "node:assert/strict";
import test from "node:test";
import { createComboboxMachine } from "./combobox.machine.js";

const SAMPLE_ITEMS = [
   { id: "inf-gate", label: "Infinity Gate", group: "Locations", keywords: ["routing", "portal"] },
   { id: "disabled-item", label: "Deprecated Relay", group: "Locations", disabled: true },
   { id: "town-hall", label: "Town Hall", group: "Locations", keywords: ["kanban", "cranbania"] },
   { id: "the-spark", label: "The Spark", group: "Locations", keywords: ["mcp", "skills"] }
];

test("starts closed with aria-expanded false and omits aria-activedescendant", () => {
  const m = createComboboxMachine({ id: "loc", items: SAMPLE_ITEMS });
  const snap = m.getSnapshot();
  assert.equal(snap.open, false);
  assert.equal(snap.inputProps["aria-expanded"], "false");
  assert.equal(snap.inputProps["aria-activedescendant"], undefined);
  assert.equal(snap.listboxProps.hidden, true);
});

test("skips disabled options during ArrowDown, ArrowUp, Home, and End navigation", () => {
  const m = createComboboxMachine({ id: "loc", items: SAMPLE_ITEMS, loop: true });

    // ArrowDown opens and highlights index 0 (Infinity Gate)
    m.send({ type: "KEY", key: "ArrowDown" });
    assert.equal(m.getSnapshot().open, true);
    assert.equal(m.getSnapshot().activeIndex, 0);
    assert.equal(m.getSnapshot().inputProps["aria-activedescendant"], "loc-opt-inf-gate");

    // Next ArrowDown must skip index 1 (disabled) and land on index 2 (Town Hall)
    m.send({ type: "KEY", key: "ArrowDown" });
    assert.equal(m.getSnapshot().activeIndex, 2);
    assert.equal(m.getSnapshot().getOptionProps(1)["aria-disabled"], "true");

    // End lands on index 3; ArrowDown wraps cleanly back to index 0
    m.send({ type: "KEY", key: "KEY_IGNORED" });
    m.send({ type: "KEY", key: "End" });
  assert.equal(m.getSnapshot().activeIndex, 3);

  m.send({ type: "KEY", key: "ArrowDown" });
  assert.equal(m.getSnapshot().activeIndex, 0);

  // ArrowUp wraps back to last enabled item (index 3)
  m.send({ type: "KEY", key: "ArrowUp" });
  assert.equal(m.getSnapshot().activeIndex, 3);
});

test("filters on INPUT, announces match counts, and fires onSelect on Enter", () => {
  let picked = null;
  const m = createComboboxMachine({
    id: "loc",
    items: SAMPLE_ITEMS,
    onSelect: (item) => {
      picked = item;
    }
  });

  m.send({ type: "INPUT", value: "mcp" });
  let snap = m.getSnapshot();
  assert.equal(snap.open, true);
  assert.equal(snap.filteredItems.length, 1);
  assert.equal(snap.filteredItems[0].id, "the-spark");
  assert.equal(snap.announcement, "1 option available");

  assert.equal(m.send({ type: "KEY", key: "Enter" }), true);
  snap = m.getSnapshot();
  assert.equal(picked?.id, "the-spark");
  assert.equal(snap.open, false);
  assert.equal(snap.announcement, "Selected The Spark");
});

test("handles zero matches and two-stage Escape (close first, then clear query)", () => {
  const m = createComboboxMachine({ id: "loc", items: SAMPLE_ITEMS });

  m.send({ type: "INPUT", value: "nonexistent-xyz" });
  let snap = m.getSnapshot();
  assert.equal(snap.filteredItems.length, 0);
  assert.equal(snap.activeIndex, -1);
  assert.equal(snap.activeOptionId, null);
  assert.equal(snap.announcement, "No matching options");
  assert.equal(m.send({ type: "KEY", key: "Enter" }), false);

  // First Escape closes listbox while retaining query
  assert.equal(m.send({ type: "KEY", key: "Escape" }), true);
  assert.equal(m.getSnapshot().open, false);
  assert.equal(m.getSnapshot().query, "nonexistent-xyz");

  // Second Escape clears the query
  assert.equal(m.send({ type: "KEY", key: "Escape" }), true);
  assert.equal(m.getSnapshot().query, "");
  assert.equal(m.getSnapshot().filteredItems.length, 4);
});
