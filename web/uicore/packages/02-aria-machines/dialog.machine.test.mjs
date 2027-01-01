import assert from "node:assert/strict";
import test from "node:test";
import { createDialogMachine } from "./dialog.machine.js";

test("opens modal, locks background shell inert, and restores trigger focus on Escape", () => {
  const m = createDialogMachine({ id: "confirm-modal" });
  assert.equal(m.getSnapshot().open, false);
  assert.equal(m.getSnapshot().shellProps.inert, false);

    m.send({ type: "OPEN", triggerId: "btn-open-1" });
    let snap = m.getSnapshot();
    assert.equal(snap.open, true);
    assert.equal(snap.shellProps.inert, true);
    assert.equal(snap.dialogProps["aria-labelledby"], "confirm-modal-title");
    assert.equal(snap.focusIntent.target, "initial");

  assert.equal(m.send({ type: "KEY_ESCAPE" }), true);
  snap = m.getSnapshot();
  assert.equal(snap.open, false);
  assert.equal(snap.returnValue, "cancel");
  assert.equal(snap.shellProps.inert, false);
  assert.deepEqual(snap.focusIntent, { target: "trigger", triggerId: "btn-open-1" });
});

test("alertdialog blocks accidental backdrop clicks by default while allowing explicit confirm", () => {
  const m = createDialogMachine({ id: "danger-alert", role: "alertdialog" });
  m.send({ type: "OPEN", triggerId: "btn-archive" });

    assert.equal(m.send({ type: "BACKDROP_CLICK" }), false);
    assert.equal(m.getSnapshot().open, true);

  assert.equal(m.send({ type: "CONFIRM", returnValue: "archived" }), true);
  assert.equal(m.getSnapshot().open, false);
  assert.equal(m.getSnapshot().returnValue, "archived");
});
test("preventCloseWhileBusy blocks dismissal until async work completes unless forced", () => {
  const m = createDialogMachine({ id: "save-modal", preventCloseWhileBusy: true });
  m.send({ type: "OPEN" });
  m.send({ type: "SET_BUSY", value: true });

  assert.equal(m.getSnapshot().closeButtonProps.disabled, true);
  assert.equal(m.send({ type: "KEY_ESCAPE" }), false);
  assert.equal(m.send({ type: "CLOSE" }), false);

  m.send({ type: "SET_BUSY", value: false });
  assert.equal(m.send({ type: "CLOSE", returnValue: "saved" }), true);
  assert.equal(m.getSnapshot().returnValue, "saved");
});
