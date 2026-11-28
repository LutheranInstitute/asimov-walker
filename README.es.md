# asimov-walker · Asimov camina

[English](README.md) · **Español**

**Guía que camina por cualquier página web y te señala dónde tocar, consciente del DOM.** Un Web Component (`<asimov-walker>`) sin dependencias, en un solo archivo, con sprites renderizados del CAD del robot **Asimov 1** de Menlo Research.

> **El agente propone. El humano comprueba y decide.**

**Demo en vivo:** <https://lutheraninstitute.github.io/asimov-walker/>

## Instalar (3 líneas)

```html
<script src="https://lutheraninstitute.github.io/asimov-walker/asimov-walker.js"></script>
<asimov-walker lang="es"></asimov-walker>
<script>ASIMOV_WALKER.tour([{target:"#buscar", text:"Escribe aquí lo que buscas"}, {target:"#enviar", text:"Cuando estés listo, toca aquí"}]);</script>
```

Atributos: `lang="es|en|pt"`, `start="right|left"`, `scale="0.8"`, `lane="auto|always|off"`, `reserve="off"`. `window.ASIMOV_WALKER` apunta al primer `<asimov-walker>` de la página.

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
| `play(paquete)` | lo mismo con un paquete [`ae.io/v1alpha1`](docs/AE_MANIFESTS.es.md) (Robot + Gateway + Plan sellado); además escribe un Approval y un Receipt encadenado |
| `manifests()` | los documentos `ae.io/v1alpha1` Approval y Receipt escritos en esta página |
| `receipts()` | copia de todos los recibos: pasos (`{target, text, time, sha256, plan?}`) y decisiones (`APPROVED`/`REFUSED`) |

## Voz (opcional)

`walker.speaker = (texto, lang, walker) => Promise` reemplaza la voz Web Speech integrada: `say()` la llama, y `tour()` / `play()` esperan la promesa antes del siguiente paso (máximo 30 s). `walker.speaking(on, nivel, redondez)` muestra una boca pequeña en la burbuja (`::part(mouth)`) y pone el atributo `[speaking]` en el host; `stop()` llama a `speaker.stop()` si existe. Sin speaker no cambia nada.

El LAB æ la conecta a [tiny-voca](https://huggingface.co/n4ze3m/tiny-voca) en el dispositivo (solo inglés) con `AE_VOICE.bindWalker(walker)` de [ae-voice.js](https://lutheraninstitute.github.io/aeee-lab/lab/shared/ae-voice.js); las líneas en español y portugués usan, con etiqueta, la voz del navegador. Voz: tiny-voca de n4ze3m (Apache-2.0) · dizione · empaquetado por MYaelMendez/tiny-voca.

## En el teléfono: carril de piso

En pantallas de hasta 760 px (o cuando no cabe junto al elemento), Asimov camina por un **carril de piso** abajo de la pantalla: se pone debajo del elemento y señala hacia arriba. El globo va arriba del carril y nunca tapa el elemento. La página reserva un `padding-bottom` del alto del carril (más `safe-area-inset-bottom`) para que ningún contenido quede escondido debajo. `lane="always"` lo fuerza, `lane="off"` lo apaga y `reserve="off"` no toca el `padding-bottom`. Colores: `--aw-lane-bg`, `--aw-lane-line`. En escritorio, con espacio al lado, no cambia nada.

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

## Manifiestos · `ae.io/v1alpha1`

Nuestra propia especificación declarativa, **con la persona primero**, alrededor de `ae.walk/0.1`, en cinco tipos: **Robot** (cuerpo, verbos `robot://asimov/<verbo>` permitidos, modo: solo corre `screen`; `sim`/`physical` se rechazan, y `physical` además exige `root.deadman: true`), **Gateway** (salida denegada por defecto, solo `GET` al mismo origen, credenciales solo por referencia), **Plan** (caminata sellada anclada a una URL + resumen DOM, presupuesto ≤ 8 pasos y tiempo límite), **Approval** (`HUMAN://ROOT`, mantener ≥ 900 ms, un solo sello de Plan, vence; solo lo escribe la página) y **Receipt** (sha-256 encadenado). JSON es el formato canónico; las herramientas de Python también leen un subconjunto mínimo de YAML.

```bash
# Hermes: walk_plan {"action":"manifest","url":"…","goal":"…"} → paquete · {"action":"validate","bundle":…} → errors / refusals / runnable
```

En vivo: <https://lutheraninstitute.github.io/asimov-walker/?plan=examples/manifest-demo.json> · especificación: [`docs/AE_MANIFESTS.es.md`](docs/AE_MANIFESTS.es.md) · esquema: [`schema/ae.io-v1alpha1.schema.json`](schema/ae.io-v1alpha1.schema.json). La forma de los documentos se inspira en [google/ax](https://github.com/google/ax) (Apache-2.0); el diseño y el código son nuestros.

## Regenerar los sprites

Ver [`render/README.md`](render/README.md): three.js + urdf-loader en Chromium headless → atlas de 96 colores → incrustado en `asimov-walker.js`.

## Créditos

- Robot: **Asimov 1** © Menlo Research, CERN-OHL-S-2.0 · <https://github.com/menloresearch/asimov-1> (mallas sin modificar, no redistribuidas; sin afiliación). Ver [NOTICE.md](NOTICE.md).
- Sin robot real: **solo pantalla**, nunca mueve un Asimov físico.
- Código: L:// Instituto Luterano · #OSW LAB, hecho con Hark. Licencia **GPL-2.0** ([LICENSE](LICENSE)).
- Render: three.js, urdf-loader.
