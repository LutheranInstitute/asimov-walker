# ae.walk/0.1 · plan de caminata de Asimov

> **El agente propone. El humano comprueba y decide.**

Un plan `ae.walk/0.1` es una **propuesta** de recorrido guiado que un agente (Hermes, con la herramienta `walk_plan`) entrega a una página que tiene `<asimov-walker>`. La página lo muestra en una hoja de aprobación; **solo después de que una persona mantiene presionado el botón (≥ 900 ms)** Asimov camina, señala y habla. Nada más: los verbos son de pantalla. No hay click, ni escritura, ni envío de formularios, ni robot físico.

```text
HUMAN://ROOT → hermes-ae viewport_dom (CDP, solo lectura) → walk_plan → ASIMOV_WALKER.play(plan)
             → hoja "Asimov propone N pasos" → mantener presionado → recibo APPROVED → caminata
                                                → Rechazar / Esc    → recibo REFUSED  → nada
```

JSON Schema: [`schema/ae.walk-0.1.schema.json`](../schema/ae.walk-0.1.schema.json) · ejemplo: [`examples/plan-demo.json`](../examples/plan-demo.json).

## Forma

```json
{
  "schema": "ae.walk/0.1",
  "page": {"url": "https://lutheraninstitute.github.io/asimov-walker/", "title": "Asimov camina · …"},
  "dom_digest_sha256": "<64 hex>",
  "goal": "Crear mi primer GitHub",
  "steps": [
    {"verb": "say", "text": {"es": "Hola, soy Asimov…", "en": "Hi, I'm Asimov…", "pt": "Olá…"}},
    {"verb": "walkTo", "target": "#gh1", "text": {"es": "Aquí: «Correo»", "en": "Here: “Correo”", "pt": "Aqui: «Correo»"}},
    {"verb": "nod"}
  ],
  "created": "2026-11-27T20:00:00Z",
  "receipt": {"sha256": "<64 hex>", "prev": "<cabeza de la cadena local o GENESIS>",
              "authority": "HUMAN://ROOT", "state": "AWAITING_APPROVAL"}
}
```

| campo | significado |
|---|---|
| `page` | página para la que se hizo el plan. Si no coincide con la actual (origen + ruta), la hoja lo advierte. |
| `dom_digest_sha256` | sha-256 del resumen DOM usado, con la misma fórmula de hermes-ae `viewport_dom`: `sha256(json.dumps(dom, sort_keys=True, ensure_ascii=False))`. |
| `goal` | opcional; qué quiere hacer la persona. Ordena qué elementos visita Asimov. |
| `steps` | 1–16 pasos (walk_plan emite ≤ 8). Claves permitidas: `verb`, `target`, `text`. |
| `created` | ISO-8601 UTC. |
| `receipt` | sello del plan, ligado a la cadena local `HUMAN://ROOT`. |

### Verbos

| verbo | en la página | `target` |
|---|---|---|
| `walkTo` | camina hasta el elemento; si hay `text`, lo señala y lo dice al llegar | obligatorio |
| `point` | señala el elemento (anillo) y dice `text` si lo hay | obligatorio |
| `say` | globo de texto (y voz opcional); enmarca `target` si lo hay | opcional |
| `wave` / `nod` | saluda / asiente; dice `text` si lo hay | opcional |

`target` es un selector CSS tomado del resumen: `#id`, `[data-slot="…"]` o `a[href="…"]` (solo si es único). `walk_plan` nunca inventa selectores posicionales. Si el selector no existe en la página, el paso se salta (`skipped`).

`text` es `{es, en, pt}` (al menos uno, ≤ 280 caracteres cada uno). La página usa el idioma actual y cae a `es`.

## Sello (receipt.sha256)

Forma canónica = JSON con claves ordenadas, sin espacios y UTF-8 tal cual (Python `json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))`; en la página, `canon()` produce los mismos bytes).

```text
receipt.sha256 = sha256( canon({schema, page, dom_digest_sha256, steps, created, goal?, prev, authority:"HUMAN://ROOT"}) )
```

La página recalcula este sha-256 antes de mostrar la hoja. Si alguien cambió un solo carácter de un paso, el plan se marca **no válido** y no se ejecuta. El LLM del agente **sí puede** reescribir los textos: después llama `walk_plan` con `action:"seal"` y obtiene un sello nuevo (y una entrada nueva en la cadena).

## Cadena local (lado Hermes)

`walk_plan` escribe una línea JSONL por plan en `HERMES_WALKER_LEDGER` (por defecto `~/.hermes/asimov-walker-receipts.jsonl`, o `$HERMES_HOME/…`), con la misma forma que hermes-ae [`RECEIPTS.md`](https://github.com/MYaelMendez/hermes-ae/blob/main/docs/RECEIPTS.md):

```json
{"ts":"…Z","action":"WALK://PLAN","authority":"HUMAN://ROOT","prev":"<hash anterior|GENESIS>",
 "detail":{"plan_sha256":"…","url":"…","dom_digest_sha256":"…","steps":8,"state":"AWAITING_APPROVAL","read_only":true},"hash":"…"}
```

Acciones: `WALK://PLAN`, `WALK://SEAL` (plan re-sellado), `WALK://DECISION` (decisión de la página copiada con `action:"record"`). `action:"chain"` verifica la cadena desde `GENESIS`. Es evidencia de manipulación, no firma digital.

## Recibo de decisión (lado página)

Cuando la persona mantiene presionado o rechaza, `play()` agrega:

```json
{"kind":"decision","decision":"APPROVED","plan":"<receipt.sha256 del plan>","prev":"<decisión anterior o el plan>",
 "authority":"HUMAN://ROOT","state":"APPROVED","time":"…Z","sha256":"<sha256(canon(todo menos sha256))>"}
```

Se ve con `ASIMOV_WALKER.receipts()` y se emite como eventos `asimov-receipt` y `asimov-decision`. Los recibos de cada paso que se ejecuta llevan `plan: <sha>`.

## Límites

- Solo pantalla: nunca mueve un robot real; nunca hace click, escribe ni envía.
- La hoja de aprobación es el único control interactivo del componente; el resto del overlay sigue con `pointer-events:none`.
- `?plan=<url>` en la demo acepta solo planes del **mismo origen** (un enlace ajeno no puede poner palabras en boca de Asimov). Para otros planes: «Pegar plan».
- `walk_plan` con `{url}` hace un solo GET del HTML estático (≤ 2 MB). Sin layout: `rect` es `null` y el orden es el del DOM. Con un resumen `viewport_dom` (CDP) el orden sale de `rect` (y, x).
- El tool no llama a ningún modelo. Es determinista: misma entrada (y misma cabeza de cadena y `created`) → mismo plan.

---

**English.** `ae.walk/0.1` is a proposed, sha-256-sealed tour that Hermes' `walk_plan` tool builds from a read-only DOM digest. `ASIMOV_WALKER.play(plan)` re-hashes it, shows an approval sheet, and runs the screen-only steps only after a human press-and-hold (≥ 900 ms); it then appends an APPROVED/REFUSED receipt available via `ASIMOV_WALKER.receipts()`. *The agent proposes. The human checks and decides.*
