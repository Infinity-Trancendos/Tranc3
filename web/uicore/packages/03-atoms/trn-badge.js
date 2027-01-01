/**
 * Product ID: PROD-TRN-UICORE | Service ID: SVC-TRN-ATOMS
 * Atom ID: ATM-BADGE-01 (trn-badge) | Version: 1.0.0 | License: MIT
 */

export const BADGE_CSS = `
:host {
   display: inline-block;
   color-scheme: inherit;
   --_surface: var(--trn-surface-elevated, light-dark(oklch(0.94 0.01 290), oklch(0.24 0.03 290)));
   --_text: var(--trn-text-primary, light-dark(oklch(0.18 0.02 290), oklch(0.96 0.01 290)));
   --_accent: var(--trn-accent-primary, oklch(0.48 0.21 295));
   --_gold: var(--trn-accent-gold, oklch(0.78 0.16 85));
   --_border: color-mix(in oklch, var(--_text) 24%, transparent);
}
:host([hidden]) { display: none; }
.pill {
   display: inline-flex;
   align-items: center;
   gap: 0.3rem;
   padding: 0.18rem 0.58rem;
   border-radius: 999px;
   font-size: 0.74rem;
   font-weight: 700;
   line-height: 1.3;
   background: var(--_surface);
   color: var(--_text);
   border: 1px solid var(--_border);
}
:host([tone="accent"]) .pill { border-color: var(--_gold); }
:host([tone="inverted"]) .pill { background: var(--_text); color: var(--_surface); border-color: var(--_text); }
:host([tone="warn"]) .pill { border-style: dashed; border-width: 1.5px; }
:host([tone="alert"]) .pill { border-style: double; border-width: 3px; }
@media (prefers-contrast: more) {
   .pill { border-width: 2px; border-color: var(--_text); }
}
`;

const tpl = document.createElement("template");
tpl.innerHTML = `<span class="pill" part="pill"><span id="g" aria-hidden="true" hidden></span><slot></slot></span>`;
const sheet = new CSSStyleSheet();
sheet.replaceSync(BADGE_CSS);

/**
 * @tag trn-badge
 * @attr {string} tone - Visual semantics: default | accent | inverted | warn | alert
 * @attr {string} glyph - Optional non-colour decorative symbol (hidden from AT)
 * @slot - Badge label text
 * @csspart pill - Outer pill container
 */
export class TrnBadge extends HTMLElement {
  static observedAttributes = ["tone", "glyph"];
  #glyphEl;
    constructor() {
      super();
      const root = this.shadowRoot || this.attachShadow({ mode: "open" });
      if (!root.querySelector(".pill")) {
        root.adoptedStyleSheets = [sheet];
        root.appendChild(tpl.content.cloneNode(true));
      }
      this.#glyphEl = root.getElementById("g");
    }

    connectedCallback() {
      this.#syncGlyph();
    }

    attributeChangedCallback(name, oldVal, newVal) {
      if (oldVal !== newVal && name === "glyph") this.#syncGlyph();
    }

    #syncGlyph() {
      const g = this.getAttribute("glyph") || "";
      this.#glyphEl.textContent = g;
      this.#glyphEl.hidden = !g;
    }
}

if (!customElements.get("trn-badge")) customElements.define("trn-badge", TrnBadge);
