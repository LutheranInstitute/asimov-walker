# hermes-asimov-walker · `walk_plan`

**English** · [Español](README.es.md)

A [Hermes Agent](https://github.com/NousResearch/hermes-agent) plugin (current `main` plugin API: `plugin.yaml` + `register(ctx)` → `ctx.register_tool(name, toolset, schema, handler)`). It adds one tool, `walk_plan`, which builds an [`ae.walk/0.1`](../docs/WALK_PLAN.md) plan so Asimov can guide a web page, **only after a person approves it with a press-and-hold**.

> **The agent proposes. The human checks and decides.**

- stdlib only, deterministic, no model calls. The agent's LLM may rewrite the step texts and re-seal (`action:"seal"`).
- Never clicks, types or submits. With `{url}` it makes a single read-only GET.
- Screen only: never drives a real robot.
- `HUMAN://ROOT` receipts in a sha-256 chain from `GENESIS`, in the same shape as hermes-ae.

## Install

```bash
# option A · from the repo subdirectory (Hermes main accepts owner/repo/subdir)
hermes plugins install LutheranInstitute/asimov-walker/hermes --enable

# option B · by hand
git clone https://github.com/LutheranInstitute/asimov-walker
cp -r asimov-walker/hermes ~/.hermes/plugins/hermes-asimov-walker
hermes plugins enable hermes-asimov-walker
hermes plugins doctor hermes-asimov-walker   # optional: checks the manifest + register()
```

Environment: `HERMES_WALKER_LEDGER` (local chain; default `~/.hermes/asimov-walker-receipts.jsonl`).

## Use

```json
{"digest": <output of ae({"op":"viewport_dom", ...})>, "goal": "Create my first GitHub"}
{"url": "https://lutheraninstitute.github.io/asimov-walker/", "goal": "Create my first GitHub"}
{"action": "seal",   "plan": {…plan with edited texts…}}
{"action": "check",  "plan": {…}}
{"action": "record", "plan": {…}, "decision": {…receipt from ASIMOV_WALKER.receipts()…}}
{"action": "chain"}
{"action": "manifest", "url": "https://lutheraninstitute.github.io/asimov-walker/", "goal": "Create my first GitHub"}
{"action": "validate", "bundle": {…ae.io/v1alpha1 bundle, list, or JSON / YAML-subset text…}}
```

`manifest` / `validate` speak [`ae.io/v1alpha1`](../docs/AE_MANIFESTS.md): Robot + Gateway + sealed Plan (no Approval: only a human hold on the page writes one). `validate` reports `errors`, `refusals` (mode `sim`/`physical` and non-GET egress are always refused: screen only) and `runnable`.

Then, on the page: `ASIMOV_WALKER.play(plan)` (or the demo with `?plan=…` / "Pegar plan"). The page re-hashes the plan, shows the steps, and runs them only after a hold of ≥ 900 ms; a short tap does not approve. The human's APPROVED / REFUSED decision becomes a receipt.

## Tests

```bash
python -m unittest discover -s hermes/tests -t hermes -v
```

## License

The contents of this `hermes/` folder are released under **MIT** (see [LICENSE](LICENSE)), like the hermes-ae ecosystem. The rest of the repository is **GPL-2.0** (see [../LICENSE](../LICENSE) and [../NOTICE.md](../NOTICE.md)). Model: Asimov 1 © Menlo Research · CERN-OHL-S-2.0 · github.com/menloresearch/asimov-1 (sprites rendered from the unmodified model). Attribution, not endorsement: Hermes Agent is by Nous Research; Asimov 1 is by Menlo Research.
