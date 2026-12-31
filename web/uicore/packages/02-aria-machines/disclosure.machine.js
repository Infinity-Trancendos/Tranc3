/**
 * Product ID: PROD-TRN-UICORE
 * Service ID: SVC-TRN-ARIA
 * Function ID: FN-MACHINE-DISCLOSURE
 * Version: 1.0.0
 * License: MIT
 *
 * Pure zero-DOM finite state machine for WAI-ARIA Disclosure / Accordion patterns.
 * Works identically inside Web Components, React, Tauri, or Node unit tests.
 */

export function createDisclosureMachine({
  id = "trn-disc",
  defaultOpen = false,
  disabled = false,
  onOpenChange = null
} = {}) {
  let state = defaultOpen ? "open" : "closed";
  let isDisabled = Boolean(disabled);
  const listeners = new Set();

  const triggerId = `${id}-trigger`;
  const panelId = `${id}-panel`;

  function notify() {
    const snap = getSnapshot();
    for (const cb of listeners) cb(snap);
  }

  function transition(nextState) {
    if (isDisabled || state === nextState) return false;
    state = nextState;
    if (typeof onOpenChange === "function") onOpenChange(state === "open");
    notify();
    return true;
  }

  function send(event) {
    switch (event?.type) {
      case "TOGGLE":
        return transition(state === "open" ? "closed" : "open");
      case "OPEN":
        return transition("open");
      case "CLOSE":
        return transition("closed");
      case "SET_DISABLED":
        isDisabled = Boolean(event.value);
        notify();
        return true;
      case "KEY_ESCAPE":
        return state === "open" ? transition("closed") : false;
      default:
        return false;
    }
  }

  function getSnapshot() {
    const open = state === "open";
    return {
      state,
      open,
      disabled: isDisabled,
      triggerProps: {
        id: triggerId,
        type: "button",
        "aria-expanded": String(open),
        "aria-controls": panelId,
        "data-state": state,
        disabled: isDisabled
      },
      panelProps: {
        id: panelId,
              role: "region",
              "aria-labelledby": triggerId,
              "data-state": state,
              hidden: !open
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
