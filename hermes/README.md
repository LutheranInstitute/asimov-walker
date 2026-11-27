# hermes-asimov-walker · `walk_plan`

Plugin de [Hermes Agent](https://github.com/NousResearch/hermes-agent) (API actual de `main`: `plugin.yaml` + `register(ctx)` → `ctx.register_tool(name, toolset, schema, handler)`). Una sola herramienta, `walk_plan`, que construye un plan [`ae.walk/0.1`](../docs/WALK_PLAN.md) para que Asimov guíe una página web, **solo después de que una persona lo apruebe manteniendo presionado**.

> **El agente propone. El humano comprueba y decide.**

- Solo stdlib, determinista, sin llamadas a modelos. El LLM del agente puede reescribir los textos y volver a sellar (`action:"seal"`).
- Nunca hace click, escribe ni envía. Con `{url}` hace un único GET de lectura.
- Recibos `HUMAN://ROOT` en cadena sha-256 desde `GENESIS`, con la forma de hermes-ae.

## Instalar

```bash
# opción A · desde el subdirectorio del repo (Hermes main acepta owner/repo/subdir)
hermes plugins install LutheranInstitute/asimov-walker/hermes --enable

# opción B · a mano
git clone https://github.com/LutheranInstitute/asimov-walker
cp -r asimov-walker/hermes ~/.hermes/plugins/hermes-asimov-walker
hermes plugins enable hermes-asimov-walker
hermes plugins doctor hermes-asimov-walker   # opcional: valida manifest + register()
```

Variables: `HERMES_WALKER_LEDGER` (cadena local; por defecto `~/.hermes/asimov-walker-receipts.jsonl`).

## Usar

```json
{"digest": <salida de ae({"op":"viewport_dom", ...})>, "goal": "Crear mi primer GitHub"}
{"url": "https://lutheraninstitute.github.io/asimov-walker/", "goal": "Crear mi primer GitHub"}
{"action": "seal",   "plan": {…plan con textos editados…}}
{"action": "check",  "plan": {…}}
{"action": "record", "plan": {…}, "decision": {…recibo de ASIMOV_WALKER.receipts()…}}
{"action": "chain"}
```

Luego, en la página: `ASIMOV_WALKER.play(plan)` (o la demo con `?plan=…` / «Pegar plan»).

## Pruebas

```bash
python -m unittest discover -s hermes/tests -t hermes -v
```

## Licencia

El contenido de esta carpeta `hermes/` se publica bajo **MIT** (ver [LICENSE](LICENSE)), igual que el ecosistema hermes-ae. El resto del repositorio sigue bajo **GPL-2.0** (ver [../LICENSE](../LICENSE)); los sprites de Asimov 1 son renders del modelo de Menlo Research (CERN-OHL-S-2.0, ver [../NOTICE.md](../NOTICE.md)). Atribución, no aval: Hermes Agent es de Nous Research; Asimov 1 es de Menlo Research.

---

**English.** A Hermes Agent plugin with one tool, `walk_plan`: digest (hermes-ae `viewport_dom`) or URL in → sealed `ae.walk/0.1` tour out; the page plays it only after a human press-and-hold. stdlib only, no model calls, no clicks/typing/network writes. Install with `hermes plugins install LutheranInstitute/asimov-walker/hermes --enable`.
