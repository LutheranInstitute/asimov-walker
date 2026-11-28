# asimov-walker · Asimov camina

**English** · [Español](README.es.md)

**A DOM-aware guide that walks across any web page and points at what to tap next.** One zero-dependency Web Component (`<asimov-walker>`) in a single file, with sprites rendered from the CAD of Menlo Research's **Asimov 1** robot.

> **The agent proposes. The human checks and decides.**

Screen only · never drives a real robot. It guides; you make every tap.

**Live demo:** <https://lutheraninstitute.github.io/asimov-walker/>

## Install (3 lines)

```html
<script src="https://lutheraninstitute.github.io/asimov-walker/asimov-walker.js"></script>
<asimov-walker lang="en"></asimov-walker>
<script>ASIMOV_WALKER.tour([{target:"#search", text:"Type what you're looking for here"}, {target:"#send", text:"When you're ready, tap here"}]);</script>
```

Attributes:

| attribute | values | what it does |
|---|---|---|
| `lang` | `es` (default) · `en` · `pt` | bubble label, sheet text, voice |
| `start` | `right` (default) · `left` | where Asimov stands when the page loads |
| `scale` | e.g. `0.8` | sprite size (default depends on viewport width) |
| `lane` | `auto` (default) · `always` · `off` | floor lane on phones, see below |
| `reserve` | `off` | don't add `padding-bottom` to `<body>` for the lane |

`window.ASIMOV_WALKER` is the first `<asimov-walker>` on the page.

## API

| method | what it does |
|---|---|
| `walkTo(target)` | walks to the element (selector or `Element`), scrolling the page if needed |
| `point(target)` | points up / forward / down depending on where the element is, and frames it with a ring |
| `wave()` | waves |
| `nod()` | nods |
| `say(text, lang)` | shows a speech bubble (optional voice with `el.voice = true`) and makes a receipt |
| `tour([{target, text, lang}], {lang, onStep})` | a guided tour: walk → point → say, step by step |
| `stop()` | stops whatever is running |
| `describe(target)` | the element's accessible text (`aria-label`, `title`, `aria-labelledby` or visible text) |
| `play(plan)` | shows an [`ae.walk/0.1`](docs/WALK_PLAN.md) plan from Hermes, re-checks its sha-256, and runs it **only** after a press-and-hold of ≥ 900 ms; returns `{decision, receipt, done, skipped}` |
| `play(bundle)` | the same for an [`ae.io/v1alpha1`](docs/AE_MANIFESTS.md) bundle (Robot + Gateway + sealed Plan); also writes an Approval and a chained Receipt |
| `manifests()` | the `ae.io/v1alpha1` Approval and Receipt documents written on this page |
| `receipts()` | a copy of every receipt: steps (`{target, text, time, sha256, plan?}`) and decisions (`APPROVED` / `REFUSED`) |

## Voice hook (optional)

`walker.speaker = (text, lang, walker) => Promise` replaces the built-in Web Speech line: `say()` calls it, and `tour()` / `play()` wait for the promise before the next step (capped at 30 s). `walker.speaking(on, level, round)` shows a small mouth in the bubble (`::part(mouth)`) and sets the `[speaking]` attribute on the host; `stop()` calls `speaker.stop()` if it exists. Without a speaker nothing changes.

The æ LAB wires it to on-device [tiny-voca](https://huggingface.co/n4ze3m/tiny-voca) (English only) with `AE_VOICE.bindWalker(walker)` from [ae-voice.js](https://lutheraninstitute.github.io/aeee-lab/lab/shared/ae-voice.js); Spanish and Portuguese lines fall back, labelled, to the browser voice. Voice: tiny-voca by n4ze3m (Apache-2.0) · dizione · packaged by MYaelMendez/tiny-voca.

## On phones: the floor lane

On viewports up to 760 px wide (or when there is no side gutter wide enough next to the target), Asimov walks in a **floor lane**: a strip along the bottom of the screen. It stops under the target and points up at it. The speech bubble sits above the lane and never covers the target. The page reserves a `padding-bottom` equal to the lane height (plus `safe-area-inset-bottom`), so no content ends up hidden under it. `lane="always"` forces it, `lane="off"` turns it off, `reserve="off"` leaves your `padding-bottom` alone. Colours: `--aw-lane-bg`, `--aw-lane-line`. On desktop, where there is room beside the target, nothing changes.

## Accessibility and safety

- **Guides, never touches:** `pointer-events: none` on the whole overlay; it never clicks, types or submits a form.
- A permanent label on every bubble: **"DEMO · guide only · you make every tap"**.
- `prefers-reduced-motion`: instead of walking it fades out and reappears by the target; no pulse animation.
- An `aria-live="polite"` region announces what the guide says to screen readers.
- The approval sheet works with mouse, finger, Space or Enter (hold); Esc refuses.

## Receipts

Every `say()` produces a receipt `{target, text, time, sha256}` (SHA-256 of the step, via `crypto.subtle`), shown in the bubble (`⛓ sha-256 …`), kept in `ASIMOV_WALKER.receipts()` and dispatched as an `asimov-receipt` event:

```js
addEventListener("asimov-receipt", e => console.log(e.detail));
```

## Asimov-agent with Hermes · `ae.walk/0.1`

Asimov is the visible body of the agent. Hermes reads the page (read only), proposes a tour, and the person decides with their own finger:

```text
Hermes Agent + hermes-ae   ae({"op":"viewport_dom"})       DOM digest over CDP, read only, receipt VIEWPORT://DOM_AWARENESS
        → walk_plan(digest | url, goal)                    ae.walk/0.1 plan (≤ 8 steps, Spanish first), sealed sha-256, WALK://PLAN
        → ASIMOV_WALKER.play(plan)                         the page re-computes the sha-256 and shows "Asimov proposes N steps"
        → press and hold ≥ 900 ms (or Refuse / Esc)        only the human approves; a short tap does nothing
        → APPROVED | REFUSED receipt (HUMAN://ROOT)        ASIMOV_WALKER.receipts()
        → Asimov walks, points and speaks                  never clicks, types or submits
```

1. **Install the plugin** ([`hermes/`](hermes/README.md), MIT, stdlib only):
   ```bash
   hermes plugins install LutheranInstitute/asimov-walker/hermes --enable
   # or: cp -r hermes ~/.hermes/plugins/hermes-asimov-walker && hermes plugins enable hermes-asimov-walker
   ```
2. **Ask the agent for a plan:** `walk_plan({"digest": <viewport_dom output>, "goal": "…"})` or `walk_plan({"url": "https://…", "goal": "…"})`. The LLM may rewrite the step texts and re-seal with `{"action":"seal","plan":…}`; the tool itself never calls a model.
3. **Play it on the page:** `ASIMOV_WALKER.play(plan)`. In the demo: the **▶ Plan de Hermes** button, `?plan=examples/plan-demo.json` (same origin only) or **Pegar plan** (paste plan).
4. **Record the decision** (optional): `walk_plan({"action":"record","plan":…,"decision":<receipt>})` appends it to the local chain.

Format and seals: [`docs/WALK_PLAN.md`](docs/WALK_PLAN.md) · JSON Schema: [`schema/ae.walk-0.1.schema.json`](schema/ae.walk-0.1.schema.json) · example: [`examples/plan-demo.json`](examples/plan-demo.json) · demo: <https://lutheraninstitute.github.io/asimov-walker/?plan=examples/plan-demo.json>

## Manifests · `ae.io/v1alpha1`

Our own declarative, **human-root-first** spec around `ae.walk/0.1`, in five kinds: **Robot** (body, allowed `robot://asimov/<verb>`, mode: only `screen` runs; `sim`/`physical` are refused, and `physical` also requires `root.deadman: true`), **Gateway** (egress deny by default, same-origin `GET` only, credentials as references only), **Plan** (sealed walk pinned to a URL + DOM digest, budget ≤ 8 steps and a timeout), **Approval** (`HUMAN://ROOT`, hold ≥ 900 ms, one Plan seal, expires; written only by the page) and **Receipt** (sha-256 chained). JSON is canonical; the Python tools also read a minimal YAML subset.

```bash
# Hermes: walk_plan {"action":"manifest","url":"…","goal":"…"} → bundle · {"action":"validate","bundle":…} → errors / refusals / runnable
```

Live: <https://lutheraninstitute.github.io/asimov-walker/?plan=examples/manifest-demo.json> · spec: [`docs/AE_MANIFESTS.md`](docs/AE_MANIFESTS.md) · schema: [`schema/ae.io-v1alpha1.schema.json`](schema/ae.io-v1alpha1.schema.json). The document shape is inspired by [google/ax](https://github.com/google/ax) (Apache-2.0); design and code are our own.

## Re-rendering the sprites

See [`render/README.md`](render/README.md): three.js + urdf-loader in headless Chromium → palette atlas → embedded in `asimov-walker.js` by `render/build.py`.

## Credits and license

- Model: Asimov 1 © Menlo Research · CERN-OHL-S-2.0 · github.com/menloresearch/asimov-1 (sprites rendered from the unmodified model). Meshes are not redistributed; not affiliated with Menlo Research. See [NOTICE.md](NOTICE.md).
- Code: L:// Instituto Luterano · #OSW LAB, made with Hark. License **GPL-2.0** ([LICENSE](LICENSE)) + [NOTICE.md](NOTICE.md).
- Hermes plugin ([`hermes/`](hermes/)): **MIT** ([hermes/LICENSE](hermes/LICENSE)).
- Render: three.js, urdf-loader.

Screen only · never drives a real robot.

*The agent proposes. The human checks and decides.*
