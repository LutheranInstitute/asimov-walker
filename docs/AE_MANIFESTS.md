# ae.io/v1alpha1 · human-root-first manifests

**English** · [Español](AE_MANIFESTS.es.md)

> **The agent proposes. The human checks and decides.**

`ae.io/v1alpha1` is a small declarative spec for what an agent may make Asimov do on a page, and for the proof of what happened. It wraps the existing [`ae.walk/0.1`](WALK_PLAN.md) plan; it does not replace it.

The human comes first in the order of things, not last:

```text
HUMAN://ROOT ─ Approval (hold ≥ 900 ms, one Plan seal, expires) ─┐
Robot (body, verbs, mode: screen) ─┐                             │
Gateway (egress deny / same-origin GET, credential refs) ─┤      │
Plan (sealed ae.walk/0.1, target url + DOM digest, budget) ──────┴→ run → Receipt (chained sha-256)
```

JSON Schema: [`schema/ae.io-v1alpha1.schema.json`](../schema/ae.io-v1alpha1.schema.json) · example bundle: [`examples/manifest-demo.json`](../examples/manifest-demo.json) · try it live: <https://lutheraninstitute.github.io/asimov-walker/?plan=examples/manifest-demo.json>

*Inspiration and credit:* the overall shape (apiVersion/kind/metadata/spec documents, digest pinning, a gateway that holds credentials) is inspired by [google/ax](https://github.com/google/ax) (Agent Executor, Apache-2.0). This is our own design and our own code; no AX code is used. The piece AX lists only on its roadmap, approval policies, is the centre here: a run cannot start without a fresh human hold.

## Kinds

Every document has `apiVersion: ae.io/v1alpha1`, `kind`, `metadata.name` (lowercase DNS-style, ≤ 63) and `spec`.

### Robot: who acts

```json
{"apiVersion": "ae.io/v1alpha1", "kind": "Robot", "metadata": {"name": "asimov-walker"},
 "spec": {"body": {"kind": "asimov-walker-sprite", "ref": "https://lutheraninstitute.github.io/asimov-walker/asimov-walker.js"},
          "mode": "screen",
          "verbs": ["robot://asimov/walkTo", "robot://asimov/point", "robot://asimov/wave", "robot://asimov/nod", "robot://asimov/say"],
          "root": {"authority": "HUMAN://ROOT", "deadman": false}}}
```

| field | values |
|---|---|
| `body.kind` | `asimov-walker-sprite` (this component) · `asimov-pet-atlas` (the Hermes pet atlas) · `sim` · `physical` |
| `mode` | `screen` · `sim` · `physical`. **Only `screen` runs.** `sim` and `physical` are **refused by every tool in this repo**. A `physical` Robot must also declare `root.deadman: true` to be well formed at all. |
| `verbs` | the `robot://asimov/<verb>` URIs this robot may use. Every step of the Plan must be on this list. |

### Gateway: what the run may reach

```json
{"apiVersion": "ae.io/v1alpha1", "kind": "Gateway", "metadata": {"name": "same-origin-read"},
 "spec": {"egress": {"default": "deny", "allow": [{"host": "same-origin", "methods": ["GET"]}]},
          "credentials": [{"name": "github", "ref": "vault://github/token"}]}}
```

- `egress.default` must be `deny`. The default allow list is `same-origin` read-only `GET`.
- Any method other than `GET` is **refused** here (the walker only reads).
- `credentials` are **references only** (`vault://`, `env://`, `secret://`). A `value`, `token`, `password`, `key` or similar field anywhere in a credential is an error: the agent never sees a credential, it only names one.

### Plan: what is proposed

```json
{"apiVersion": "ae.io/v1alpha1", "kind": "Plan", "metadata": {"name": "primer-github"},
 "spec": {"robotRef": "asimov-walker", "gatewayRef": "same-origin-read",
          "target": {"url": "https://lutheraninstitute.github.io/asimov-walker/", "domDigestSha256": "83b378ad…"},
          "budget": {"maxSteps": 8, "timeoutSeconds": 120},
          "walk": {"schema": "ae.walk/0.1", "…": "the sealed walk plan, unchanged"}},
 "seal": {"algorithm": "sha256/canon-json", "authority": "HUMAN://ROOT", "prev": "<local chain head>", "sha256": "3042ad6f…"}}
```

- `walk` is a complete, sealed `ae.walk/0.1` plan. Its own `receipt.sha256` must still verify.
- `target.url` and `target.domDigestSha256` must equal `walk.page.url` and `walk.dom_digest_sha256` (digest pinning: the plan is for one page as it was read).
- `budget.maxSteps` ≤ 8 and the walk must fit inside it; `budget.timeoutSeconds` 1..600. The page stops the run when the timeout passes.

### Approval: the human's decision (what AX lacks)

```json
{"apiVersion": "ae.io/v1alpha1", "kind": "Approval", "metadata": {"name": "approval-3042ad6f1f2a"},
 "spec": {"who": "HUMAN://ROOT", "method": {"kind": "hold", "minMs": 900},
          "scope": {"planSha256": "3042ad6f…"}, "expiresAt": "2026-11-28T05:01:00Z"},
 "status": {"decision": "APPROVED", "decidedAt": "2026-11-28T04:51:00Z", "heldMs": 907},
 "seal": {"algorithm": "sha256/canon-json", "authority": "HUMAN://ROOT", "sha256": "775c273f…"}}
```

- `who` is always `HUMAN://ROOT`; `method` is a press-and-hold of at least 900 ms; `scope` is **one** Plan seal; it expires.
- **Only the page writes an Approval**, at the moment a person holds (APPROVED) or refuses (REFUSED). No tool in this repo ever emits an APPROVED Approval, and an Approval found inside a bundle authorizes nothing: `play()` ignores it and asks for a fresh hold every run.

### Receipt: what happened

```json
{"apiVersion": "ae.io/v1alpha1", "kind": "Receipt", "metadata": {"name": "receipt-775c273fb2e6"},
 "spec": {"prev": "GENESIS", "planSha256": "3042ad6f…", "approvalSha256": "775c273f…",
          "steps": [{"i": 0, "verb": "say", "result": "done"}, {"i": 1, "verb": "walkTo", "target": "#h-gh", "result": "stopped"}]},
 "seal": {"algorithm": "sha256/canon-json", "authority": "HUMAN://ROOT", "sha256": "53e3cbe2…"}}
```

`prev` is the seal of the previous Receipt on the page (or `GENESIS`), so receipts form a chain. `result` is `done`, `skipped` (selector not on the page) or `stopped` (stopped by the person, by `stop()`, or by the budget timeout).

## Seal

```text
canon(x)    = JSON with sorted keys, no spaces, UTF-8 kept   (Python json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",",":")))
seal.sha256 = sha256( canon( document with seal.sha256 removed ) )   # the other seal fields stay in
```

The same function runs in Python (`hermes/ae_manifest.py`) and in the page (`ASIMOV_WALKER.play()`), byte for byte. It is tamper evidence, not a digital signature.

## Bundles and formats

A bundle is any of: one document; a JSON array of documents; `{"apiVersion": "ae.io/v1alpha1", "kind": "List", "items": [...]}` (what `walk_plan` emits); or multi-document text separated by `---` lines.

**JSON is canonical** and is the only format the page reads. The Python tools also accept a **minimal YAML subset** (stdlib only, no PyYAML): block mappings and lists, `- key: value` items, plain / `'single'` / `"double"` quoted scalars, `true/false/null`, numbers, `#` comments, and JSON-style flow values (`[...]`, `{...}`). Anchors, tags, multi-line strings and other YAML features are rejected.

## Tooling

**Hermes plugin** (`hermes/`, tool `walk_plan`, version 0.2.0):

```json
{"action": "manifest", "url": "https://lutheraninstitute.github.io/asimov-walker/", "goal": "Create my first GitHub", "name": "primer-github"}
{"action": "validate", "bundle": {…bundle, list, or JSON / YAML-subset text…}}
```

- `manifest` builds the walk (same as `plan`), wraps it in Robot + Gateway + sealed Plan, appends `AE://PLAN` to the local `HUMAN://ROOT` chain, and returns `{bundle, validation}`. No Approval.
- `validate` returns `errors` (malformed: schema, seals, refs, verbs, budget, approval scope, receipt chain), `refusals` (well formed but not run here: mode `sim`/`physical`, non-GET egress) and `runnable`.

**Page:** `ASIMOV_WALKER.play(x)` accepts an `ae.walk/0.1` plan (unchanged) or a bundle. For a bundle it checks the Robot, Gateway and Plan seal, then shows the usual sheet tagged `ae.io/v1alpha1 · Plan/<name> ⛓ <seal>`. After the decision it writes an Approval, and after the run a chained Receipt: `ASIMOV_WALKER.manifests()` returns them and each is dispatched as an `asimov-manifest` event. `play()` resolves to `{decision, receipt, done, skipped, approval, receiptDoc, timedOut}`.

## Limits

- Screen only. Nothing in this repo drives a real robot, clicks, types, submits, or writes to the network.
- `v1alpha1`: fields may change. Unknown top-level keys are rejected so changes stay visible.
