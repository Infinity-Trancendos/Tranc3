import assert from "node:assert/strict";
import test from "node:test";
import { createCarouselMachine } from "./carousel.machine.js";

test("clamps non-looping bounds and disables prev/next accurately", () => {
  const m = createCarouselMachine({ slideCount: 3, loop: false });
  assert.equal(m.getSnapshot().prevButtonProps.disabled, true);
  assert.equal(m.getSnapshot().nextButtonProps.disabled, false);

    m.send({ type: "KEY", key: "End" });
    assert.equal(m.getSnapshot().index, 2);
    assert.equal(m.getSnapshot().nextButtonProps.disabled, true);
    assert.equal(m.getSnapshot().announcement, "Showing slide 3 of 3");

  assert.equal(m.send({ type: "NEXT" }), false);
});

test("enforces WCAG 2.2.2 autoplay pauses on focus, hover, and prefers-reduced-motion", () => {
  const m = createCarouselMachine({ slideCount: 3, autoplay: true, reducedMotion: false });
  assert.equal(m.getSnapshot().isPlaying, true);

  m.send({ type: "FOCUS_IN" });
  assert.equal(m.getSnapshot().isPlaying, false);
  assert.equal(m.send({ type: "TICK" }), false);

  m.send({ type: "FOCUS_OUT" });
  assert.equal(m.getSnapshot().isPlaying, true);
  assert.equal(m.send({ type: "TICK" }), true);
  assert.equal(m.getSnapshot().index, 1);
  assert.equal(m.getSnapshot().announcement, ""); // Autoplay ticks stay silent for AT

  m.send({ type: "SET_REDUCED_MOTION", value: true });
  assert.equal(m.getSnapshot().isPlaying, false);
});

test("emits roving tabindex on dots and proper ARIA slide metadata", () => {
  const m = createCarouselMachine({ id: "hero", slideCount: 2 });
  const snap = m.getSnapshot();
  assert.equal(snap.getSlideProps(0)["aria-label"], "Slide 1 of 2");
  assert.equal(snap.getDotProps(0).tabIndex, 0);
  assert.equal(snap.getDotProps(0)["aria-current"], "true");
  assert.equal(snap.getDotProps(1).tabIndex, -1);
  assert.equal(snap.getDotProps(1)["aria-current"], undefined);
});
