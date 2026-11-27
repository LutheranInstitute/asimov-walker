# asimov-walker · Asimov camina

**Guía que camina por cualquier página web y te señala dónde tocar, consciente del DOM.** Un Web Component (`<asimov-walker>`) sin dependencias, en un solo archivo (~89 KB), con sprites renderizados del CAD del robot **Asimov 1** de Menlo Research.

> **El agente propone. El humano comprueba y decide.**

**Demo en vivo:** <https://lutheraninstitute.github.io/asimov-walker/>

## Instalar (3 líneas)

```html
<script src="https://lutheraninstitute.github.io/asimov-walker/asimov-walker.js"></script>
<asimov-walker lang="es"></asimov-walker>
<script>ASIMOV_WALKER.tour([{target:"#buscar", text:"Escribe aquí lo que buscas"}, {target:"#enviar", text:"Cuando estés listo, toca aquí"}]);</script>
```

Atributos: `lang="es|en|pt"`, `start="right|left"`, `scale="0.8"`. `window.ASIMOV_WALKER` apunta al primer `<asimov-walker>` de la página.

## API

| método | qué hace |
|---|---|
| `walkTo(target)` | camina hasta el elemento (selector o `Element`), desplazando la página si hace falta |
| `point(target)` | señala arriba / al frente / abajo según dónde esté el elemento y lo enmarca con un anillo |
| `wave()` | saluda |
| `nod()` | asiente |
| `say(text, lang)` | muestra un globo (y voz opcional con `el.voice = true`); genera un recibo |
| `tour([{target, text, lang}], {lang, onStep})` | recorrido: caminar → señalar → decir, paso a paso |
| `stop()` | detiene cualquier acción en curso |
| `describe(target)` | texto accesible del elemento (`aria-label`, `title`, `aria-labelledby` o texto visible) |
| `play(plan)` | muestra un plan [`ae.walk/0.1`](docs/WALK_PLAN.md) de Hermes, comprueba su sha-256 y lo ejecuta **solo** tras mantener presionado ≥ 900 ms; devuelve `{decision, receipt, done, skipped}` |
| `receipts()` | copia de todos los recibos: pasos (`{target, text, time, sha256, plan?}`) y decisiones (`APPROVED`/`REFUSED`) |

## Accesibilidad y seguridad

- **Solo guía, nunca toca:** `pointer-events: none` en todo el overlay; no hace click, no escribe, no envía formularios.
- Etiqueta permanente en el globo: **"DEMO · solo guía · tú haces cada toque"**.
- `prefers-reduced-motion`: en vez de caminar, se desvanece y reaparece junto al destino; sin animaciones de pulso.
- Región `aria-live="polite"` que anuncia lo que dice el guía a lectores de pantalla.

## Recibos

Cada `say()` produce un recibo `{target, text, time, sha256}` (SHA-256 del paso, vía `crypto.subtle`), visible en el globo (`⛓ sha-256 …`), guardado en `ASIMOV_WALKER.receipts()` y emitido como evento `asimov-receipt`:

```js
addEventListener("asimov-receipt", e => console.log(e.detail));
```

## Asimov-agent con Hermes

**El agente propone. El humano comprueba y decide.**

Asimov es el cuerpo visible del agente. Hermes lee la página (solo lectura), propone un recorrido, y la persona decide con su dedo:

```text
Hermes Agent (main) + hermes-ae  ae({"op":"viewport_dom"})   resumen DOM por CDP, solo lectura, recibo VIEWPORT://DOM_AWARENESS
        → walk_plan(digest | url, goal)                        plan ae.walk/0.1 (≤ 8 pasos, ES primero), sellado sha-256, WALK://PLAN
        → ASIMOV_WALKER.play(plan)                             la página recalcula el sha-256 y muestra «Asimov propone N pasos»
        → mantener presionado ≥ 900 ms (o Rechazar / Esc)      solo el humano aprueba
        → recibo APPROVED | REFUSED  (HUMAN://ROOT)            ASIMOV_WALKER.receipts()
        → Asimov camina, señala y habla                        nunca hace click, ni escribe, ni envía
```

1. **Instalar el plugin** ([`hermes/`](hermes/README.md), MIT, solo stdlib):
   ```bash
   hermes plugins install LutheranInstitute/asimov-walker/hermes --enable
   # o: cp -r hermes ~/.hermes/plugins/hermes-asimov-walker && hermes plugins enable hermes-asimov-walker
   ```
2. **Pedir un plan** al agente: `walk_plan({"digest": <salida de viewport_dom>, "goal": "…"})` o `walk_plan({"url": "https://…", "goal": "…"})`. El LLM puede reescribir los textos y re-sellar con `{"action":"seal","plan":…}`; la herramienta en sí nunca llama a un modelo.
3. **Reproducir en la página**: `ASIMOV_WALKER.play(plan)`. En la demo: botón **▶ Plan de Hermes**, `?plan=examples/plan-demo.json` (solo mismo origen) o **Pegar plan**.
4. **Guardar la decisión** (opcional): `walk_plan({"action":"record","plan":…,"decision":<recibo>})` la copia a la cadena local.

Formato y sellos: [`docs/WALK_PLAN.md`](docs/WALK_PLAN.md) · JSON Schema: [`schema/ae.walk-0.1.schema.json`](schema/ae.walk-0.1.schema.json) · ejemplo: [`examples/plan-demo.json`](examples/plan-demo.json) · demo: <https://lutheraninstitute.github.io/asimov-walker/?plan=examples/plan-demo.json>

## Regenerar los sprites

Ver [`render/README.md`](render/README.md): three.js + urdf-loader en Chromium headless → atlas de 96 colores → incrustado en `asimov-walker.js`.

## Créditos

- Robot: **Asimov 1** © Menlo Research, CERN-OHL-S-2.0 · <https://github.com/menloresearch/asimov-1> (mallas sin modificar, no redistribuidas; sin afiliación). Ver [NOTICE.md](NOTICE.md).
- Código: L:// Instituto Luterano · #OSW LAB, hecho con Hark. Licencia **GPL-2.0** ([LICENSE](LICENSE)).
- Render: three.js, urdf-loader.

---

## English

**asimov-walker** is a zero-dependency Web Component that walks across any web page and points at what to tap next (DOM-aware). Sprites are rendered from Menlo Research's Asimov 1 CAD. It only guides and never acts: `pointer-events:none`, no clicks, no form submits; reduced-motion users get a fade instead of a walk. Every `say()` emits a SHA-256 receipt.

```html
<script src="https://lutheraninstitute.github.io/asimov-walker/asimov-walker.js"></script>
<asimov-walker lang="en"></asimov-walker>
<script>ASIMOV_WALKER.tour([{target:"#search", text:"Type here"}]);</script>
```

API: `walkTo`, `point`, `wave`, `nod`, `say`, `tour`, `stop`, `describe`, `play(plan)`, `receipts()`.

**Asimov-agent with Hermes:** install the [`hermes/`](hermes/README.md) plugin (`hermes plugins install LutheranInstitute/asimov-walker/hermes --enable`); Hermes' `walk_plan` turns a read-only `viewport_dom` digest (or a URL) into a sealed `ae.walk/0.1` plan; `ASIMOV_WALKER.play(plan)` re-hashes it, shows an approval sheet, and runs it only after a human press-and-hold, leaving an APPROVED/REFUSED receipt. See [docs/WALK_PLAN.md](docs/WALK_PLAN.md). Live demo: <https://lutheraninstitute.github.io/asimov-walker/>. Code GPL-2.0; sprites are renders of Asimov 1 (CERN-OHL-S-2.0), see NOTICE.md.

*The agent proposes. The human checks and decides.*
