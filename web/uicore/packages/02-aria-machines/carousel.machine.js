/**
 * Product ID: PROD-TRN-UICORE
 * Service ID: SVC-TRN-ARIA
 * Function ID: FN-MACHINE-CAROUSEL
 * Version: 1.0.0
 * License: MIT
 *
 * Pure zero-DOM WAI-ARIA Carousel finite state machine.
 * Enforces WCAG 2.2.2 (pause on hover/focus/reduced-motion) and full keyboard parity.
 */

export function createCarouselMachine({
  id = "trn-carousel",
  slideCount = 0,
  initialIndex = 0,
  loop = false,
  autoplay = false,
  reducedMotion = false,
  onIndexChange = null
} = {}) {
  let count = Math.max(0, Math.floor(Number(slideCount) || 0));
  let index = count > 0 ? clamp(initialIndex, 0, count - 1) : 0;
  let userPaused = false;
  let pointerHovering = false;
  let focusInside = false;
  let isReducedMotion = Boolean(reducedMotion);
  let autoplayEnabled = Boolean(autoplay);
  let lastAnnouncement = "";

  const listeners = new Set();

  function clamp(val, min, max) {
    return Math.max(min, Math.min(max, val));
  }

  function isPlaying() {
    return (
      autoplayEnabled &&
      count > 1 &&
      !userPaused &&
      !pointerHovering &&
      !focusInside &&
      !isReducedMotion
    );
  }

  function notify() {
    const snap = getSnapshot();
    for (const fn of listeners) fn(snap);
  }

  function setIndex(nextRaw, announce = false) {
    if (count === 0) return false;
    let next = nextRaw;
    if (loop) {
      next = ((next % count) + count) % count;
    } else {
      next = clamp(next, 0, count - 1);
    }
    if (next === index) return false;
    index = next;
    lastAnnouncement = announce ? `Showing slide ${index + 1} of ${count}` : "";
    if (typeof onIndexChange === "function") onIndexChange(index, count);
    notify();
    return true;
  }

  function send(event) {
    switch (event?.type) {
        case "NEXT":
          return setIndex(index + 1, event.announce !== false);
        case "PREV":
          return setIndex(index - 1, event.announce !== false);
        case "GOTO":
          return setIndex(Number(event.index), event.announce !== false);
        case "FIRST":
          return setIndex(0, event.announce !== false);
        case "LAST":
          return setIndex(count - 1, event.announce !== false);
        case "TICK":
          if (!isPlaying()) return false;
          return setIndex((index + 1) % count, false);
        case "TOGGLE_PAUSE":
          userPaused = !userPaused;
          lastAnnouncement = userPaused ? "Carousel paused" : "Carousel playing";
          notify();
          return true;
        case "POINTER_ENTER":
          pointerHovering = true;
          notify();
          return true;
        case "POINTER_LEAVE":
          pointerHovering = false;
          notify();
          return true;
        case "FOCUS_IN":
          focusInside = true;
          notify();
          return true;
        case "FOCUS_OUT":
          focusInside = false;
          notify();
          return true;
        case "SET_REDUCED_MOTION":
          isReducedMotion = Boolean(event.value);
          notify();
          return true;
        case "SET_SLIDE_COUNT": {
          count = Math.max(0, Math.floor(Number(event.count) || 0));
          index = count > 0 ? clamp(index, 0, count - 1) : 0;
          lastAnnouncement = "";
          notify();
          return true;
        }
        case "KEY": {
          const map = {
             ArrowRight: () => setIndex(index + 1, true),
             ArrowLeft: () => setIndex(index - 1, true),
             Home: () => setIndex(0, true),
             End: () => setIndex(count - 1, true)
          };
          return map[event.key] ? map[event.key]() : false;
        }
        default:
          return false;
    }
}

function getSlideProps(slideIdx) {
  return {
    id: `${id}-slide-${slideIdx}`,
    role: "group",
    "aria-roledescription": "slide",
    "aria-label": `Slide ${slideIdx + 1} of ${count}`,
    "data-active": String(slideIdx === index)
  };
}

function getDotProps(slideIdx) {
  const active = slideIdx === index;
  return {
    type: "button",
    "aria-label": `Go to slide ${slideIdx + 1} of ${count}`,
          "aria-current": active ? "true" : undefined,
          tabIndex: active ? 0 : -1
        };
    }

    function getSnapshot() {
      const playing = isPlaying();
      return {
        index,
        slideCount: count,
        counterText: `${count ? index + 1 : 0} / ${count}`,
        isPlaying: playing,
        userPaused,
        announcement: lastAnnouncement,
        regionProps: {
          role: "region",
          "aria-roledescription": "carousel",
          "aria-labelledby": `${id}-heading`
        },
        prevButtonProps: {
          type: "button",
          "aria-label": "Previous slide",
          disabled: count <= 1 || (!loop && index === 0)
        },
        nextButtonProps: {
          type: "button",
          "aria-label": "Next slide",
          disabled: count <= 1 || (!loop && index >= count - 1)
        },
        pauseButtonProps: {
          type: "button",
          "aria-pressed": String(userPaused),
          hidden: !autoplayEnabled,
          label: userPaused ? "Play" : "Pause"
        },
        getSlideProps,
        getDotProps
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
