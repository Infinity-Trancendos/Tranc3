/**
 * Product ID: PROD-TRN-UICORE
 * Service ID: SVC-TRN-ARIA
 * Function ID: FN-MACHINE-COMBOBOX
 * Version: 1.0.0
 * License: MIT
 *
 * Pure zero-DOM WAI-ARIA 1.2 Combobox + Listbox finite state machine.
 * Handles filtering, disabled-option skipping, aria-activedescendant,
 * keyboard wrap/Home/End/Escape semantics, and polite match announcements.
 */

function defaultFilter(item, query) {
  const q = query.trim().toLowerCase();
  if (!q) return true;
  const hay = [
    item.label ?? "",
    item.subtitle ?? "",
    item.group ?? "",
    ...(Array.isArray(item.keywords) ? item.keywords : [])
  ]
    .join(" ")
    .toLowerCase();
  return hay.includes(q);
}

export function createComboboxMachine({
  id = "trn-combobox",
  items = [],
  defaultOpen = false,
  loop = true,
  closeOnSelect = true,
  filterFn = defaultFilter,
  onSelect = null,
  onOpenChange = null
} = {}) {
  let allItems = Array.isArray(items) ? [...items] : [];
let query = "";
let filteredItems = [];
let open = Boolean(defaultOpen);
let activeIndex = -1;
let selectedItem = null;
let announcement = "";

const inputId = `${id}-input`;
const listboxId = `${id}-listbox`;
const listeners = new Set();

function findFirstEnabled(list) {
  return list.findIndex((item) => !item.disabled);
}

function findLastEnabled(list) {
  for (let i = list.length - 1; i >= 0; i--) {
    if (!list[i].disabled) return i;
  }
  return -1;
}

function findNextEnabled(list, startIdx, step) {
  const len = list.length;
  if (len === 0) return -1;

    if (startIdx < 0 || startIdx >= len) {
      return step > 0 ? findFirstEnabled(list) : findLastEnabled(list);
    }

    let idx = startIdx;
    for (let tries = 0; tries < len; tries++) {
      idx += step;
      if (idx >= len) {
        if (!loop) return startIdx;
        idx = 0;
      } else if (idx < 0) {
        if (!loop) return startIdx;
        idx = len - 1;
      }
      if (!list[idx].disabled) return idx;
    }
    return -1;
}

function recomputeFiltered(announceCount = false) {
  filteredItems = allItems.filter((item) => filterFn(item, query));
  activeIndex = findFirstEnabled(filteredItems);
  if (announceCount) {
    const enabledCount = filteredItems.filter((i) => !i.disabled).length;
    announcement =
      enabledCount === 0
        ? "No matching options"
        : `${enabledCount} option${enabledCount === 1 ? "" : "s"} available`;
  }
}

function notify() {
  const snap = getSnapshot();
  for (const cb of listeners) cb(snap);
}

function setOpen(nextOpen) {
  const next = Boolean(nextOpen);
  if (open === next) return false;
  open = next;
  if (open && activeIndex === -1) {
    activeIndex = findFirstEnabled(filteredItems);
  }
  if (typeof onOpenChange === "function") onOpenChange(open);
  return true;
}

function selectAt(idx) {
    const item = filteredItems[idx];
    if (!item || item.disabled) return false;
    selectedItem = item;
    announcement = `Selected ${item.label ?? item.id}`;
    if (closeOnSelect) setOpen(false);
    if (typeof onSelect === "function") onSelect(item);
    notify();
    return true;
}

function send(event) {
  switch (event?.type) {
    case "OPEN": {
      const changed = setOpen(true);
      if (changed) notify();
      return changed;
    }
    case "CLOSE": {
      const changed = setOpen(false);
      if (changed) notify();
      return changed;
    }
    case "TOGGLE": {
      setOpen(!open);
      notify();
      return true;
    }
    case "INPUT": {
      query = String(event.value ?? "");
      setOpen(true);
      recomputeFiltered(true);
      notify();
      return true;
    }
    case "SET_ITEMS": {
      allItems = Array.isArray(event.items) ? [...event.items] : [];
      recomputeFiltered(false);
      notify();
      return true;
    }
    case "HIGHLIGHT_INDEX": {
      const idx = Number(event.index);
      const item = filteredItems[idx];
      if (!item || item.disabled || idx === activeIndex) return false;
      activeIndex = idx;
      notify();
      return true;
    }
    case "SELECT_INDEX":
      return selectAt(Number(event.index));
    case "SELECT_ACTIVE":
      return open ? selectAt(activeIndex) : false;
    case "CLEAR": {
      query = "";
      selectedItem = null;
      recomputeFiltered(false);
      announcement = "Filter cleared";
      notify();
      return true;
    }
    case "KEY": {
      switch (event.key) {
        case "ArrowDown": {
          const wasClosed = !open;
          if (wasClosed) setOpen(true);
          activeIndex = wasClosed
            ? findFirstEnabled(filteredItems)
            : findNextEnabled(filteredItems, activeIndex, 1);
          notify();
          return true;
        }
        case "ArrowUp": {
          const wasClosed = !open;
          if (wasClosed) setOpen(true);
             activeIndex = wasClosed
               ? findLastEnabled(filteredItems)
               : findNextEnabled(filteredItems, activeIndex, -1);
             notify();
             return true;
            }
            case "Home": {
              if (!open) return false;
              const first = findFirstEnabled(filteredItems);
              if (first === -1 || first === activeIndex) return false;
              activeIndex = first;
              notify();
              return true;
            }
            case "End": {
              if (!open) return false;
              const last = findLastEnabled(filteredItems);
              if (last === -1 || last === activeIndex) return false;
              activeIndex = last;
              notify();
              return true;
            }
            case "Enter":
              return open ? selectAt(activeIndex) : false;
            case "Escape": {
              if (open) {
                setOpen(false);
                notify();
                return true;
              }
              if (query !== "") {
                query = "";
                recomputeFiltered(false);
                announcement = "Filter cleared";
                notify();
                return true;
              }
              return false;
            }
            default:
              return false;
          }
        }
        default:
          return false;
    }
}

function getOptionId(idx) {
  const item = filteredItems[idx];
  if (!item) return null;
  const safeKey = String(item.id ?? idx).replace(/[^a-zA-Z0-9_-]/g, "_");
  return `${id}-opt-${safeKey}`;
}

function getOptionProps(idx) {
  const item = filteredItems[idx];
  if (!item) return null;
  const isActive = open && idx === activeIndex;
  return {
    id: getOptionId(idx),
    role: "option",
    "aria-selected": String(isActive),
    "aria-disabled": item.disabled ? "true" : undefined,
    "data-highlighted": String(isActive)
  };
}

function getSnapshot() {
  const activeOptionId = open && activeIndex >= 0 ? getOptionId(activeIndex) : null;
  return {
    state: open ? "open" : "closed",
    open,
    query,
          filteredItems: [...filteredItems],
          activeIndex,
          activeOptionId,
          selectedItem,
          announcement,
          inputProps: {
            id: inputId,
            role: "combobox",
            "aria-autocomplete": "list",
            "aria-expanded": String(open),
            "aria-controls": listboxId,
            "aria-activedescendant": activeOptionId || undefined
          },
          listboxProps: {
            id: listboxId,
            role: "listbox",
            hidden: !open
          },
          getOptionProps
        };
    }

    // Initial filter pass
    recomputeFiltered(false);

    return {
       send,
       getSnapshot,
       subscribe(fn) {
         listeners.add(fn);
         return () => listeners.delete(fn);
       }
    };
}
