/**
 * Product ID: PROD-TRN-UICORE | Service ID: SVC-TRN-ATOMS
 * Atom ID: ATM-MEDIA-01 (trn-media) | Version: 1.0.0 | License: MIT
 */

export const MEDIA_CSS = `
:host {
  display: block;
  container: trn-media / inline-size;
  inline-size: 100%;
  min-inline-size: 0;
  color-scheme: inherit;

    --_surface: var(--trn-surface-elevated, light-dark(oklch(0.94 0.01 290), oklch(0.24 0.03 290)));
    --_text: var(--trn-text-primary, light-dark(oklch(0.18 0.02 290), oklch(0.96 0.01 290)));
    --_muted: var(--trn-text-muted, light-dark(oklch(0.42 0.02 290), oklch(0.76 0.02 290)));
    --_accent: var(--trn-accent-primary, oklch(0.48 0.21 295));
    --_gold: var(--trn-accent-gold, oklch(0.78 0.16 85));
    --_border: var(--trn-border-subtle, color-mix(in oklch, var(--_text) 20%, transparent));
    --_radius: var(--trn-radius-input, 0.65rem);
    --_ratio: 16 / 9;
}

:host([hidden]) {
  display: none;
}

:host([ratio="4-3"]) {
  --_ratio: 4 / 3;
}

:host([ratio="1-1"]) {
  --_ratio: 1 / 1;
}

:host([ratio="auto"]) {
  --_ratio: auto;
}

*, *::before, *::after {
  box-sizing: border-box;
}

.frame {
  position: relative;
    inline-size: 100%;
    aspect-ratio: var(--_ratio);
    overflow: hidden;
    border-radius: var(--_radius);
    border: 1px solid var(--_border);
    background: var(--_surface);
    color: var(--_text);
}

.media-el {
  display: block;
  inline-size: 100%;
  block-size: 100%;
  object-fit: cover;
}

:host([fit="contain"]) .media-el {
  object-fit: contain;
}

.media-el[hidden] {
  display: none;
}

.fallback {
  display: grid;
  place-items: center;
  align-content: center;
  gap: 0.35rem;
  inline-size: 100%;
  min-block-size: 9rem;
  padding: 1rem;
  text-align: center;
  color: var(--_muted);
  background: var(--_surface);
}

.fallback[hidden] {
  display: none;
}

.fallback-mark {
  font-size: 1.35rem;
  line-height: 1;
  color: var(--_gold);
}

.fallback-label {
  font-size: 0.82rem;
  font-weight: 600;
}

.controls {
  position: absolute;
  inset-block-end: 0.5rem;
  inset-inline-end: 0.5rem;
  display: flex;
  gap: 0.35rem;
}

.controls[hidden] {
  display: none;
}

.toggle-btn {
  min-block-size: 2.25rem;
  padding: 0.25rem 0.65rem;
  border-radius: 999px;
  border: 1px solid var(--_border);
  background: var(--_surface);
  color: var(--_text);
  font: inherit;
  font-size: 0.78rem;
  font-weight: 700;
    cursor: pointer;
}

.toggle-btn:focus-visible {
  outline: 3px solid var(--_accent);
  outline-offset: 2px;
}

@media (prefers-reduced-transparency: reduce), (prefers-contrast: more) {
   .frame {
     border-width: 2px;
     border-color: var(--_text);
   }
   .toggle-btn {
     background: var(--_surface);
   }
}
`;

const PLACEHOLDER_SVG =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
     `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">
       <rect width="640" height="360" fill="none"/>
       <rect x="48" y="48" width="544" height="264" rx="20" fill="none" stroke="currentColor" stroke-width="4"/>
     </svg>`
  );

const mediaTemplate = document.createElement("template");
mediaTemplate.innerHTML = `
   <div class="frame" part="frame">
     <img id="img" class="media-el" part="image" decoding="async" alt="" hidden>
     <video id="video" class="media-el" part="video" playsinline preload="metadata" hidden></video>
     <div id="fallback" class="fallback" part="fallback">
       <span class="fallback-mark" aria-hidden="true">◇</span>
       <span id="fallback-text" class="fallback-label">Media unavailable</span>
     </div>
     <div id="controls" class="controls" part="controls" hidden>
       <button id="pause-btn" type="button" class="toggle-btn" aria-pressed="false">Pause</button>
     </div>
   </div>
`;

const mediaSheet = new CSSStyleSheet();
mediaSheet.replaceSync(MEDIA_CSS);

/**
 * @tag trn-media
 * @attr {string} src - Image or video source URL
 * @attr {string} kind - image | video (auto-detected by extension when omitted)
 * @attr {string} alt - Accessible text for informative images; empty for decorative
 * @attr {string} ratio - 16-9 | 4-3 | 1-1 | auto
 * @attr {string} fit - cover | contain
 * @attr {boolean} decorative - Marks image as decorative (alt="" and hidden from AT)
 * @attr {boolean} autoplay - Safe muted preview only (honours prefers-reduced-motion)
 * @csspart frame - Outer media viewport
 * @csspart image - Inner <img> element
 * @csspart video - Inner <video> element
 * @csspart fallback - Neutral fallback surface
 * @csspart controls - Playback toggle wrapper
 * @fires trn:media-state - Emits { state: "loaded" | "error" | "paused" | "playing", kind }
 */
export class TrnMedia extends HTMLElement {
  static observedAttributes = ["src", "kind", "alt", "ratio", "fit", "decorative", "autoplay"];

    #refs = {};
    #bound = false;
    #reducedMotion = false;
    #motionQuery = null;
    #onLoad;
    #onError;
    #onPauseToggle;
    #onMotionChange;
constructor() {
  super();
  const root = this.shadowRoot || this.attachShadow({ mode: "open" });
  if (!root.querySelector(".frame")) {
    root.adoptedStyleSheets = [mediaSheet];
    root.appendChild(mediaTemplate.content.cloneNode(true));
  }

    this.#refs = {
      img: root.getElementById("img"),
      video: root.getElementById("video"),
      fallback: root.getElementById("fallback"),
      fallbackText: root.getElementById("fallback-text"),
      controls: root.getElementById("controls"),
      pauseBtn: root.getElementById("pause-btn")
    };

    this.#onLoad = (e) => this.#isActive(e.target) && this.#setState("loaded");
    this.#onError = (e) => this.#isActive(e.target) && this.#setState("error");
    this.#onPauseToggle = () => {
      const vid = this.#refs.video;
      if (vid.paused) {
        this.#play(() => this.#emitState("playing"));
      } else {
        vid.pause?.();
        this.#refs.pauseBtn.textContent = "Play";
        this.#refs.pauseBtn.setAttribute("aria-pressed", "true");
        this.#emitState("paused");
      }
    };
    this.#onMotionChange = (e) => {
      this.#reducedMotion = e.matches;
      this.#sync();
    };
}

connectedCallback() {
  if (!this.#bound) {
    const { img, video, pauseBtn } = this.#refs;
    img.addEventListener("load", this.#onLoad);
    img.addEventListener("error", this.#onError);
    video.addEventListener("loadeddata", this.#onLoad);
    video.addEventListener("error", this.#onError);
    pauseBtn.addEventListener("click", this.#onPauseToggle);

     this.#motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
     this.#reducedMotion = this.#motionQuery.matches;
     this.#motionQuery.addEventListener("change", this.#onMotionChange);
     this.#bound = true;
    }
    this.#sync();
}

disconnectedCallback() {
  if (this.#bound) {
    const { img, video, pauseBtn } = this.#refs;
    img.removeEventListener("load", this.#onLoad);
    img.removeEventListener("error", this.#onError);
    video.removeEventListener("loadeddata", this.#onLoad);
    video.removeEventListener("error", this.#onError);
    pauseBtn.removeEventListener("click", this.#onPauseToggle);
    this.#refs.video.pause();
    this.#motionQuery?.removeEventListener("change", this.#onMotionChange);
    this.#bound = false;
  }
}

attributeChangedCallback(name, oldVal, newVal) {
  if (oldVal !== newVal && this.isConnected) this.#sync();
}

  // A slow failure from the element that is no longer shown must not hide the one that is.
  #isActive(element) {
    const src = (this.getAttribute("src") || "").trim();
    if (!src) return false;
    return element === (this.#detectKind(src) === "video" ? this.#refs.video : this.#refs.img);
  }

  // A hidden video would otherwise keep playing and downloading.
  #releaseVideo() {
    const { video } = this.#refs;
    if (!video.hasAttribute("src")) return;
    video.pause();
    video.removeAttribute("src");
    video.load();
  }

  #showPaused(paused) {
    this.#refs.pauseBtn.textContent = paused ? "Play" : "Pause";
    this.#refs.pauseBtn.setAttribute("aria-pressed", String(paused));
  }

  // The browser may refuse to play, so the button changes only once playback starts.
  #play(onStarted) {
    Promise.resolve(this.#refs.video.play())
      .then(() => {
        this.#showPaused(false);
        onStarted?.();
      })
      .catch(() => this.#showPaused(true));
  }

#detectKind(src) {
        const explicit = (this.getAttribute("kind") || "").toLowerCase();
        if (explicit === "video" || explicit === "image") return explicit;
        return /\.(mp4|webm|ogg|mov)(\?|#|$)/i.test(src) ? "video" : "image";
    }

    #sync() {
      const src = (this.getAttribute("src") || "").trim();
      const decorative = this.hasAttribute("decorative");
      const alt = decorative ? "" : (this.getAttribute("alt") ?? "");
      const kind = this.#detectKind(src);
      const { img, video, fallback, fallbackText, controls, pauseBtn } = this.#refs;

        if (!src) {
      this.#releaseVideo();
          img.hidden = true;
          video.hidden = true;
          controls.hidden = true;
          fallback.hidden = false;
          fallbackText.textContent = alt || "No media assigned";
          return;
        }

        if (kind === "video") {
          img.hidden = true;
          video.hidden = false;
          video.muted = true; // WCAG 1.4.2: never autoplay audible media
          video.setAttribute("aria-label", alt || "Video preview");
          if (video.getAttribute("src") !== src) video.setAttribute("src", src);
          controls.hidden = false;

          const allowAutoplay = this.hasAttribute("autoplay") && !this.#reducedMotion;
          if (allowAutoplay) {
        this.#showPaused(true);
        this.#play();
      } else {
            video.pause?.();
            pauseBtn.textContent = "Play";
            pauseBtn.setAttribute("aria-pressed", "true");
          }
        } else {
          this.#releaseVideo();
          video.hidden = true;
          controls.hidden = true;
          img.hidden = false;
          img.alt = alt;
          img.setAttribute("aria-hidden", String(decorative));
          if (img.getAttribute("src") !== src) img.setAttribute("src", src);
        }
    }

    #setState(state) {
      const isError = state === "error";
      if (!isError) {
        const video = this.#detectKind(this.getAttribute("src") || "") === "video";
        this.#refs.video.hidden = !video;
        this.#refs.img.hidden = video;
        this.#refs.controls.hidden = !video;
      }
      this.#refs.fallback.hidden = !isError;
      if (isError) {
        this.#refs.img.hidden = true;
        this.#refs.video.hidden = true;
        this.#refs.controls.hidden = true;
        this.#refs.fallbackText.textContent = this.getAttribute("alt") || "Media unavailable";
        this.#refs.img.setAttribute("data-fallback-svg", PLACEHOLDER_SVG);
      }
      this.#emitState(state);
    }

    #emitState(state) {
      this.dispatchEvent(
        new CustomEvent("trn:media-state", {
          bubbles: true,
          composed: true,
          detail: { state, kind: this.#detectKind(this.getAttribute("src") || "") }
        })
      );
    }
}

if (!customElements.get("trn-media")) {
    customElements.define("trn-media", TrnMedia);
}
