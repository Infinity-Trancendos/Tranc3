/**
 * Product ID: PROD-TRN-UICORE | Service ID: SVC-TRN-ATOMS
 * Atom ID: ATM-BUTTON-01 (trn-button) | Version: 1.0.0 | License: MIT
 */

import { safeUrl } from "../06-blueprints/safe-url.js";

export const BUTTON_CSS = `
:host {
  display: inline-block;
  color-scheme: inherit;
  --_surface: var(--trn-surface-card, light-dark(oklch(0.98 0.005 290), oklch(0.18 0.02 290)));
  --_text: var(--trn-text-primary, light-dark(oklch(0.18 0.02 290), oklch(0.96 0.01 290)));
  --_accent: var(--trn-accent-primary, oklch(0.48 0.21 295));
  --_accent-text: var(--trn-accent-text, oklch(0.99 0.005 290));
  --_border: color-mix(in oklch, var(--_text) 22%, transparent);
  --_radius: var(--trn-radius-input, 0.65rem);
}
:host([hidden]) { display: none; }
.ctrl {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  inline-size: 100%;
  min-block-size: 2.5rem;
  padding: 0.5rem 1.05rem;
  border-radius: var(--_radius);
  border: 1.5px solid var(--_border);
  background: var(--_surface);
  color: var(--_text);
  font: inherit;
  font-weight: 700;
  text-decoration: none;
  cursor: pointer;
}
:host([variant="primary"]) .ctrl {
  background: var(--_accent);
  color: var(--_accent-text);
  border-color: transparent;
}
.ctrl:focus-visible { outline: 3px solid var(--_text); outline-offset: 3px; }
.ctrl[hidden] { display: none; }
.ctrl:disabled { opacity: 0.5; cursor: not-allowed; }
@media (prefers-contrast: more) {
  .ctrl { border-width: 2px; border-color: var(--_text); }
}
`;

const tpl = document.createElement("template");
tpl.innerHTML = `
   <button id="btn" type="button" class="ctrl" part="control"><slot></slot></button>
   <a id="lnk" class="ctrl" part="control" hidden><slot name="link-label"></slot></a>
`;
const sheet = new CSSStyleSheet();
sheet.replaceSync(BUTTON_CSS);

/**
 * @tag trn-button
 * @attr {string} variant - primary | secondary
 * @attr {string} href - Switches control strictly to native <a> when URL is provided
 * @attr {string} rel - Optional link rel (e.g. "sponsored noopener")
 * @attr {boolean} disabled - Disables native button action
 * @slot - Control label
 * @csspart control - Inner native <button> or <a>
 * @fires trn:press - Fired when button is activated
 */
export class TrnButton extends HTMLElement {
  static observedAttributes = ["variant", "href", "rel", "disabled"];
  #btn;
  #lnk;
  #bound = false;
  #onClick;

     constructor() {
       super();
       const root = this.shadowRoot || this.attachShadow({ mode: "open", delegatesFocus: true });
       if (!root.querySelector(".ctrl")) {
         root.adoptedStyleSheets = [sheet];
         root.appendChild(tpl.content.cloneNode(true));
       }
       this.#btn = root.getElementById("btn");
       this.#lnk = root.getElementById("lnk");
       this.#onClick = () => {
         this.dispatchEvent(new CustomEvent("trn:press", { bubbles: true, composed: true }));
       };
     }

     connectedCallback() {
       if (!this.#bound) {
         this.#btn.addEventListener("click", this.#onClick);
         this.#bound = true;
       }
       this.#sync();
     }

     disconnectedCallback() {
       if (this.#bound) {
         this.#btn.removeEventListener("click", this.#onClick);
         this.#bound = false;
       }
     }

     attributeChangedCallback(name, oldVal, newVal) {
       if (oldVal !== newVal) this.#sync();
     }

     #sync() {
       const raw = this.getAttribute("href");
    const href = raw ? safeUrl(raw) : raw;
       const isLink = Boolean(href);
       this.#btn.hidden = isLink;
       this.#lnk.hidden = !isLink;
       this.#btn.disabled = this.hasAttribute("disabled");
       if (isLink) {
         this.#lnk.href = href;
         const rel = this.getAttribute("rel");
         if (rel) this.#lnk.setAttribute("rel", rel);
         else this.#lnk.removeAttribute("rel");
         this.#lnk.textContent = this.textContent.trim();
       }
     }
}

if (!customElements.get("trn-button")) customElements.define("trn-button", TrnButton);
