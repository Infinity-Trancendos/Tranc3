/**
 * Product ID: PROD-TRN-UICORE
 * Service ID: SVC-TRN-ARIA
 * Function ID: FN-MACHINE-DIALOG
 * Version: 1.0.0
 * License: MIT
 *
 * Pure zero-DOM WAI-ARIA Dialog & AlertDialog finite state machine.
 * Portable across Web Components, React, Vue, Svelte, Angular, Tauri, and native ports.
 */

export function createDialogMachine({
  id = "trn-dialog",
  role = "dialog", // "dialog" | "alertdialog"
  defaultOpen = false,
  closeOnEscape = true,
  closeOnBackdrop = role !== "alertdialog",
  preventCloseWhileBusy = true,
  onOpenChange = null
} = {}) {
  const safeRole = role === "alertdialog" ? "alertdialog" : "dialog";
  let state = defaultOpen ? "open" : "closed";
  let busy = false;
  let triggerId = null;
  let returnValue = null;
  let focusIntent = { target: defaultOpen ? "initial" : null, triggerId: null };
  let announcement = "";

  const titleId = `${id}-title`;
  const descriptionId = `${id}-desc`;
const listeners = new Set();

function notify() {
  const snap = getSnapshot();
  for (const cb of listeners) cb(snap);
}

function canDismiss() {
  return !(busy && preventCloseWhileBusy);
}

function openDialog(sourceTriggerId = null) {
  if (state === "open") return false;
  state = "open";
  triggerId = sourceTriggerId || null;
  returnValue = null;
  focusIntent = { target: "initial", triggerId };
  announcement = safeRole === "alertdialog" ? "Alert dialog opened" : "Dialog opened";
  if (typeof onOpenChange === "function") onOpenChange(true, null);
  notify();
  return true;
}

function closeDialog(nextReturnValue = null, force = false) {
  if (state === "closed") return false;
  if (!force && !canDismiss()) return false;
  state = "closed";
  returnValue = nextReturnValue;
  focusIntent = { target: triggerId ? "trigger" : null, triggerId };
  announcement = "Dialog closed";
  if (typeof onOpenChange === "function") onOpenChange(false, returnValue);
  notify();
  return true;
}

function send(event) {
  switch (event?.type) {
    case "OPEN":
      return openDialog(event.triggerId ?? null);
    case "CLOSE":
      return closeDialog(event.returnValue ?? null, Boolean(event.force));
    case "CONFIRM":
      return closeDialog(event.returnValue ?? "confirm", Boolean(event.force));
    case "KEY_ESCAPE":
      if (!closeOnEscape) return false;
      return closeDialog("cancel", false);
    case "BACKDROP_CLICK":
      if (!closeOnBackdrop) return false;
      return closeDialog("cancel", false);
    case "SET_BUSY":
      busy = Boolean(event.value);
      notify();
      return true;
    case "CLEAR_FOCUS_INTENT":
      focusIntent = { target: null, triggerId };
      notify();
      return true;
    default:
      return false;
  }
}

function getSnapshot() {
  const open = state === "open";
  return {
    state,
    open,
    busy,
    role: safeRole,
    returnValue,
    focusIntent: { ...focusIntent },
    announcement,
    dialogProps: {
      id,
            role: safeRole,
            "aria-modal": "true",
            "aria-labelledby": titleId,
            "aria-describedby": descriptionId,
            "aria-busy": busy ? "true" : undefined,
            "data-state": state,
            open
          },
          titleProps: {
            id: titleId
          },
          descriptionProps: {
            id: descriptionId
          },
          closeButtonProps: {
            type: "button",
            "aria-label": "Close dialog",
            disabled: !canDismiss()
          },
          shellProps: {
            inert: open
          }
        };
    }

    return {
       send,
       getSnapshot,
       subscribe(fn) {
         listeners.add(fn);
         return () => listeners.delete(fn);
       }
    };
}
