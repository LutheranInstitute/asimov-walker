# ae.io/v1alpha1 · manifiestos con la persona primero

[English](AE_MANIFESTS.md) · **Español**

> **El agente propone. El humano comprueba y decide.**

`ae.io/v1alpha1` es una especificación declarativa pequeña: qué puede hacer Asimov en una página por pedido de un agente, y la prueba de lo que pasó. Envuelve el plan [`ae.walk/0.1`](WALK_PLAN.md) que ya existe; no lo reemplaza.

La persona va primero, no al final:

```text
HUMAN://ROOT ─ Approval (mantener ≥ 900 ms, un solo sello de Plan, vence) ─┐
Robot (cuerpo, verbos, modo: screen) ─┐                                    │
Gateway (salida denegada / GET mismo origen, credenciales por referencia) ─┤
Plan (ae.walk/0.1 sellado, url + resumen DOM, presupuesto) ────────────────┴→ ejecución → Receipt (sha-256 encadenado)
```

JSON Schema: [`schema/ae.io-v1alpha1.schema.json`](../schema/ae.io-v1alpha1.schema.json) · paquete de ejemplo: [`examples/manifest-demo.json`](../examples/manifest-demo.json) · en vivo: <https://lutheraninstitute.github.io/asimov-walker/?plan=examples/manifest-demo.json>

*Inspiración y crédito:* la forma general (documentos apiVersion/kind/metadata/spec, anclaje por digest, un gateway que guarda las credenciales) se inspira en [google/ax](https://github.com/google/ax) (Agent Executor, Apache-2.0). El diseño y el código son nuestros; no usamos código de AX. Lo que AX solo tiene en su hoja de ruta, las políticas de aprobación, aquí es el centro: nada corre sin que una persona mantenga presionado en ese momento.

## Tipos (kind)

Cada documento lleva `apiVersion: ae.io/v1alpha1`, `kind`, `metadata.name` (minúsculas estilo DNS, ≤ 63) y `spec`.

| kind | qué declara | reglas clave |
|---|---|---|
| **Robot** | quién actúa: `body.kind` (`asimov-walker-sprite` · `asimov-pet-atlas` · `sim` · `physical`), `mode`, `verbs` `robot://asimov/<verbo>`, `root` | **Solo corre `mode: screen`.** `sim` y `physical` los **rechaza toda herramienta de este repo**. Un Robot `physical` además debe declarar `root.deadman: true` para estar bien formado. Cada paso del Plan debe usar un verbo de la lista. |
| **Gateway** | a qué puede llegar: `egress` (`default: deny`; por defecto solo `same-origin` con `GET`), `credentials` | Cualquier método que no sea `GET` se **rechaza**. Las credenciales son **solo referencias** (`vault://`, `env://`, `secret://`); un campo `value`, `token`, `password`, `key`… es un error. El agente nunca ve una credencial. |
| **Plan** | qué se propone: `robotRef`, `gatewayRef`, `target {url, domDigestSha256}`, `budget {maxSteps ≤ 8, timeoutSeconds 1..600}`, `walk` (un `ae.walk/0.1` sellado) y `seal` | `target` debe coincidir con `walk.page.url` y `walk.dom_digest_sha256`. La caminata cabe en el presupuesto; la página la detiene al vencer el tiempo. |
| **Approval** | la decisión de la persona: `who: HUMAN://ROOT`, `method {kind: hold, minMs ≥ 900}`, `scope {planSha256}` (un solo Plan), `expiresAt`; `status {decision APPROVED/REFUSED, decidedAt, heldMs}` | **Solo la página escribe un Approval**, cuando alguien mantiene presionado o rechaza. Ninguna herramienta emite un APPROVED, y un Approval dentro de un paquete no autoriza nada: `play()` pide un gesto nuevo cada vez. |
| **Receipt** | lo que pasó: `prev` (sello del Receipt anterior o `GENESIS`), `planSha256`, `approvalSha256`, `steps [{i, verb, target?, result}]` | `result` = `done`, `skipped` (selector no está en la página) o `stopped` (detenido por la persona, por `stop()` o por el tiempo). |

Los ejemplos completos de cada documento están en la [versión en inglés](AE_MANIFESTS.md) y en [`examples/manifest-demo.json`](../examples/manifest-demo.json).

## Sello

```text
canon(x)    = JSON con claves ordenadas, sin espacios, UTF-8 tal cual
seal.sha256 = sha256( canon( documento sin seal.sha256 ) )   # los demás campos de seal sí entran
```

La misma función corre en Python (`hermes/ae_manifest.py`) y en la página, byte por byte. Es evidencia de manipulación, no firma digital.

## Paquetes y formatos

Un paquete puede ser: un documento; un arreglo JSON de documentos; `{"apiVersion": "ae.io/v1alpha1", "kind": "List", "items": [...]}` (lo que emite `walk_plan`); o texto con varios documentos separados por líneas `---`.

**JSON es el formato canónico** y el único que lee la página. Las herramientas de Python también aceptan un **subconjunto mínimo de YAML** (solo biblioteca estándar): mapas y listas en bloque, `- clave: valor`, escalares simples o entre comillas, `true/false/null`, números, comentarios `#` y valores en flujo estilo JSON. Anclas, etiquetas y textos de varias líneas se rechazan.

## Herramientas

**Plugin de Hermes** (`hermes/`, herramienta `walk_plan`, versión 0.2.0):

```json
{"action": "manifest", "url": "https://lutheraninstitute.github.io/asimov-walker/", "goal": "Crear mi primer GitHub", "name": "primer-github"}
{"action": "validate", "bundle": {…}}
```

- `manifest` arma la caminata, la envuelve en Robot + Gateway + Plan sellado, agrega `AE://PLAN` a la cadena local `HUMAN://ROOT` y devuelve `{bundle, validation}`. Sin Approval.
- `validate` devuelve `errors` (mal formado), `refusals` (bien formado pero aquí no corre: modo `sim`/`physical`, salida que no es GET) y `runnable`.

**Página:** `ASIMOV_WALKER.play(x)` acepta un plan `ae.walk/0.1` (igual que antes) o un paquete. Con un paquete revisa Robot, Gateway y el sello del Plan, muestra la hoja de siempre con la etiqueta `ae.io/v1alpha1 · Plan/<nombre> ⛓ <sello>`, escribe el Approval al decidir y un Receipt encadenado al terminar. `ASIMOV_WALKER.manifests()` los devuelve y cada uno sale como evento `asimov-manifest`.

## Límites

- Solo pantalla. Nada en este repo mueve un robot real, hace click, escribe, envía ni escribe en la red.
- `v1alpha1`: los campos pueden cambiar. Las claves desconocidas se rechazan para que los cambios se vean.
