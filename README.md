# asimov-walker · Asimov camina

**Guía que camina por cualquier página web y te señala dónde tocar, consciente del DOM.** Un Web Component (`<asimov-walker>`) sin dependencias, en un solo archivo (~74 KB), con sprites renderizados del CAD del robot **Asimov 1** de Menlo Research.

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

## Accesibilidad y seguridad

- **Solo guía, nunca toca:** `pointer-events: none` en todo el overlay; no hace click, no escribe, no envía formularios.
- Etiqueta permanente en el globo: **"DEMO · solo guía · tú haces cada toque"**.
- `prefers-reduced-motion`: en vez de caminar, se desvanece y reaparece junto al destino; sin animaciones de pulso.
- Región `aria-live="polite"` que anuncia lo que dice el guía a lectores de pantalla.

## Recibos

Cada `say()` produce un recibo `{target, text, time, sha256}` (SHA-256 del paso, vía `crypto.subtle`), visible en el globo (`⛓ sha-256 …`), guardado en `el.receipts` y emitido como evento `asimov-receipt`:

```js
addEventListener("asimov-receipt", e => console.log(e.detail));
```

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

API: `walkTo`, `point`, `wave`, `nod`, `say`, `tour`, `stop`, `describe`. Live demo: <https://lutheraninstitute.github.io/asimov-walker/>. Code GPL-2.0; sprites are renders of Asimov 1 (CERN-OHL-S-2.0), see NOTICE.md.

*The agent proposes. The human checks and decides.*
