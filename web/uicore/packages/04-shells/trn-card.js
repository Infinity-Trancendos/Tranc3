/**
 * Product ID: PROD-TRN-UICORE | Service ID: SVC-TRN-SHELLS
 * Shell ID: SHL-CARD-01 (trn-card) | Version: 2.0.0 | License: MIT
 */

export const CARD_SHELL_CSS = `
:host {
  display: block;
  container: trn-card / inline-size;
  inline-size: 100%;
  min-inline-size: 0;
  color-scheme: inherit;

    --_surface: var(--trn-surface-card, light-dark(oklch(0.98 0.005 290), oklch(0.18 0.02 290)));
    --_text: var(--trn-text-primary, light-dark(oklch(0.18 0.02 290), oklch(0.96 0.01 290)));
    --_border: color-mix(in oklch, var(--_text) 18%, transparent);
    --_radius: var(--trn-radius-card, 1rem);
    --_space: var(--trn-space-base, 1rem);
}
:host([hidden]) { display: none; }
*, *::before, *::after { box-sizing: border-box; }

.shell {
  display: grid;
  grid-template-columns: 1fr;
  background: var(--_surface);
  color: var(--_text);
  border: 1px solid var(--_border);
  border-radius: var(--_radius);
  overflow: hidden;
}

/* Optional translucent glass surface with mandatory readability guards */
:host([surface="glass"]) .shell {
  background: color-mix(in oklch, var(--_surface) 78%, transparent);
  backdrop-filter: blur(12px);
}
@media (prefers-reduced-transparency: reduce), (prefers-contrast: more) {
  :host([surface="glass"]) .shell {
    background: var(--_surface);
    backdrop-filter: none;
    border-width: 2px;
    border-color: var(--_text);
  }
}

.content {
  display: flex;
  flex-direction: column;
  gap: calc(var(--_space) * 0.75);
  padding: var(--_space);
  min-inline-size: 0;
}

.footer {
  margin-top: auto;
  padding-top: calc(var(--_space) * 0.75);
  border-top: 1px solid var(--_border);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}
.footer[hidden] { display: none; }
/* Container-driven horizontal split ONLY when media slot is populated */
@container trn-card (min-inline-size: 36rem) {
   .shell[data-has-media="true"] {
     grid-template-columns: minmax(14rem, 40%) 1fr;
   }
}
`;

const tpl = document.createElement("template");
tpl.innerHTML = `
   <article id="shell" class="shell" part="surface">
     <div id="media-zone" class="media" part="media" hidden><slot id="s-media" name="media"></slot></div>
     <div class="content" part="body">
       <header part="header"><slot name="header"></slot></header>
       <div part="main"><slot></slot></div>
       <footer id="footer-zone" class="footer" part="footer" hidden><slot id="s-footer" name="footer"></slot></footer>
     </div>
   </article>
`;
const sheet = new CSSStyleSheet();
sheet.replaceSync(CARD_SHELL_CSS);

/**
 * @tag trn-card
 * @attr {string} surface - solid | glass (auto-solidifies on prefers-reduced-transparency)
 * @slot media - Optional edge-to-edge media atom
 * @slot header - Optional badges, titles, or status rows
 * @slot - Main body atoms
 * @slot footer - Optional action atoms or metadata strip
 * @csspart surface - Root <article> frame
 * @csspart media - Media slot container
 * @csspart body - Padded inner stack
 * @csspart header - Header slot container
 * @csspart main - Default slot container
 * @csspart footer - Footer slot container
 */
export class TrnCard extends HTMLElement {
  static observedAttributes = ["surface"];
  #shell;
  #mediaZone;
  #footerZone;
  #sMedia;
  #sFooter;
  #bound = false;
  #syncZones;

  constructor() {
    super();
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    if (!root.querySelector("article.shell")) {
      root.adoptedStyleSheets = [sheet];
      root.appendChild(tpl.content.cloneNode(true));
    }
    this.#shell = root.getElementById("shell");
    this.#mediaZone = root.getElementById("media-zone");
    this.#footerZone = root.getElementById("footer-zone");
    this.#sMedia = root.getElementById("s-media");
    this.#sFooter = root.getElementById("s-footer");

      this.#syncZones = () => {
        const hasMedia = this.#sMedia.assignedElements({ flatten: true }).length > 0;
        const hasFooter = this.#sFooter.assignedElements({ flatten: true }).length > 0;
        this.#mediaZone.hidden = !hasMedia;
        this.#footerZone.hidden = !hasFooter;
        this.#shell.dataset.hasMedia = String(hasMedia);
      };
  }

  connectedCallback() {
    if (!this.#bound) {
      this.#sMedia.addEventListener("slotchange", this.#syncZones);
      this.#sFooter.addEventListener("slotchange", this.#syncZones);
      this.#bound = true;
        }
        this.#syncZones();
    }

    disconnectedCallback() {
      if (this.#bound) {
        this.#sMedia.removeEventListener("slotchange", this.#syncZones);
        this.#sFooter.removeEventListener("slotchange", this.#syncZones);
        this.#bound = false;
      }
    }
}

if (!customElements.get("trn-card")) customElements.define("trn-card", TrnCard);
