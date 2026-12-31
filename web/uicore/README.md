# PROD-TRN-UICORE: recovered and verified units

Source: a chat export ("Google Web Designer Overview", 62 pages) supplied by the owner.
The code had never been executed. Printing to PDF cut long lines off at the page edge.

Run the tests (Node 20+, no packages): `node --test web/uicore/packages/*/*.test.mjs`

## Status

| Unit | State |
|---|---|
| carousel, dialog, combobox machines | Tests pass |
| disclosure machine | Parses; no test was supplied |
| compose.js | Repaired (script links, tag and attribute injection); tests added |
| trn-button | Repaired (script links); loads in Chromium |
| trn-badge, trn-card | One clipped line rebuilt in each; load in Chromium |
| trn-media | Failed loads and blocked playback tested in Chromium; clipped placeholder line rebuilt |

Loading in a browser is not an accessibility or behaviour test.

`trn-media`'s play button also sets `aria-pressed` while changing its label, which screen
readers can announce confusingly. Not changed yet.

## Not recovered: the original text is needed

`resolve_dtcg.py` (with its Kotlin and SwiftUI patch), `arch-lint.mjs`, `lighthouse-gate.mjs`,
`generate_cem.mjs` and `trn-core.wit` lost code at the page edge. Paste them from the chat,
or export it as Markdown, and they can be added.

## Named in the export but never written

`trn-stat`, `trn-sparkline`, the fitness evaluator, the federated lesson exchange and the
tree/listbox machines.

## Known defect still open

`trn-button` overwrites its `link-label` slot when used as a link, so custom link markup is lost.
