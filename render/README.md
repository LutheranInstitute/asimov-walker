# render/ · kit para regenerar los sprites

Renderiza el Asimov 1 (25-DOF) de Menlo Research con three.js en Chromium headless, empaqueta los cuadros en un atlas y lo incrusta en `../asimov-walker.js`. Todo corre desde esta carpeta; las rutas son relativas.

## 1 · Dependencias (no incluidas en el repo)

```sh
pip install playwright pillow
python3 -m playwright install chromium     # añade --with-deps en Linux limpio
sh fetch_deps.sh                            # mallas -> m/ (~49 MB), three r160 + urdf-loader 0.13.1 -> lib/
```

`fetch_deps.sh` descarga el URDF y los 26 STL desde
`https://raw.githubusercontent.com/menloresearch/asimov-1/main/sim-model/asimov_1_25dof/` (`urdf/asimov_1_25dof.urdf`, `meshes/*_link.STL`) a `m/urdf/` y `m/meshes/`. A mano, por ejemplo:

```sh
mkdir -p m/urdf m/meshes
curl -fsSL https://raw.githubusercontent.com/menloresearch/asimov-1/main/sim-model/asimov_1_25dof/urdf/asimov_1_25dof.urdf -o m/urdf/asimov_1_25dof.urdf
curl -fsSL https://raw.githubusercontent.com/menloresearch/asimov-1/main/sim-model/asimov_1_25dof/meshes/pelvis_link.STL -o m/meshes/pelvis_link.STL   # …y así cada *_link.STL
```

`m/` y `lib/` están en `.gitignore`: las mallas no se redistribuyen (ver `../NOTICE.md`).

## 2 · Orden de ejecución

| paso | comando | qué hace |
|---|---|---|
| 0 (opcional) | `python3 jobs.py` | regenera `jobs.json`: 27 poses (walk0-9 de perfil, idle0-2, turn0-1, point_up/fwd/down, wave0-3, nod0-1) como `[nombre, {articulación: rad}, azimut°, elevación°]` |
| 1 | `python3 drive.py` | sirve esta carpeta en `127.0.0.1:8765`, abre `render.html` en Chromium (WebGL por SwiftShader), llama `snap(pose,az,el)` por cada job y guarda `frames/<nombre>.png` (300×440, fondo transparente). Args opcionales: `drive.py [jobs.json] [frames]` |
| 2 | `python3 pack.py 0.5 80` | escala ×0.5, recorta, empaqueta en estantes de 1024 px → `atlas.png`, `atlas.webp`, `atlas.json` (`[x,y,w,h,ox,oy]` por cuadro) y **`atlas.final.png`** (PNG de 96 colores, el que se incrusta) |
| 3 | `python3 build.py` | sustituye `__ATLAS_B64__` y `__ATLAS_MAP__` en `asimov-walker.src.js` → `../asimov-walker.js`. Arg opcional: ruta de salida |

Editar el comportamiento: cambia `asimov-walker.src.js` y vuelve a correr solo el paso 3.

## 3 · Presupuestos de tamaño

- `atlas.final.png` ≤ ~90 KB (actual ≈ 43 KB; base64 lo infla ×1.33).
- `asimov-walker.js` ≤ ~110 KB (actual ≈ 74 KB, sin dependencias).
- Si te pasas: baja la escala en `pack.py` (p. ej. `0.45`) o la paleta (96 → 64 colores).

## English

Install `playwright` + `pillow` and Chromium, run `sh fetch_deps.sh` (meshes into `m/`, libs into `lib/`, neither committed), then `python3 drive.py` → `python3 pack.py 0.5 80` → `python3 build.py`. Budgets: atlas ≤ ~90 KB, js ≤ ~110 KB.
