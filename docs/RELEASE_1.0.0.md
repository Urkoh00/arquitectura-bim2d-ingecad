# Guion de publicación 1.0.0 (catálogo de IngeCAD)

**Regla de oro:** nada se publica sin el visto bueno expreso del propietario para
esa acción. Claude prepara los artefactos; el propietario aprueba y publica.

## 0. Artefactos ya preparados por Claude

- **`arquitectura.zip`** — el asset del catálogo: SOLO la carpeta `arquitectura/`,
  sin `.pyc`, 0,59 MB. Lo genera, de forma **determinista**,
  `python scripts/empaquetar_catalogo.py`. SHA-256 actual:
  `a7ea21bf24d422c1f533e7a09beb040e1876cdcbc629aff5bc72957344b6e8a0`.
  (No incluye `ingetrazo_ext`: ese no va en el catálogo de IngeCAD.)
- **`arquitectura.toml`** — la ficha del catálogo, ya validada con el robot del
  repositorio (`tools/catalog.py check` → «All good»). Lleva ese mismo SHA-256.
- **`screenshots/arquitectura.png`** (opcional) — puede usarse la figura de la
  guía rápida (`docs/guia_rapida_planta.png`, 29 KB) como provisional; mejor aún,
  una captura real de la interfaz en Windows.

## 1. Requisitos de publicación (criterio del plan)

- [ ] **Congelación de funciones** (3-12) pasada.
- [x] **Batería completa verde** con ambos anfitriones (`INGECAD_SRC` +
      `INGETRAZO_SRC`) y cadena IFC: 2462 correctas, 3 omitidas, 0 fallos.
- [ ] **Certificación en Windows** con IngeCAD 0.8.0 instalado (pendiente; la CI
      ya la prepara en `windows-latest`, pero la prueba con el programa instalado
      es manual).
- [x] **Manual** y **guía rápida** al día.
- [ ] **Auditoría profunda de Codex** integrada (en curso).

## 2. Construir el asset (reproducible)

```
python scripts/empaquetar_catalogo.py            # -> dist/arquitectura.zip
sha256sum dist/arquitectura.zip                  # debe coincidir con el toml
```

Si el SHA cambia respecto al del `arquitectura.toml`, actualiza el `sha256` del
toml con el nuevo valor **antes** de abrir el PR.

## 3. Crear la versión en el repositorio público (con tu aprobación)

En `Urkoh00/arquitectura-bim2d-ingecad`:
1. Etiqueta **`v1.0.0`** sobre el commit publicable.
2. Crea la *release* de esa etiqueta y **adjunta `dist/arquitectura.zip`** como
   *asset* (el mismo fichero cuyo SHA está en el toml, byte a byte).
3. La etiqueta **no se mueve** después de revisada: si hay que corregir algo, se
   publica una versión nueva (`v1.0.1`), no se reemplaza el asset.
4. Comprueba que la URL de descarga del toml resuelve al asset y que
   `sha256sum` del asset descargado coincide.

## 4. Alta en el catálogo `ingecad-extensions` (pull request)

Desde el navegador, sin saber Git:
1. En `ingelibre/ingecad-extensions`, crea `extensions/arquitectura.toml` con el
   contenido entregado.
2. Opcional: sube `screenshots/arquitectura.png`.
3. Abre el *pull request*. El **robot** valida el esquema, descarga el asset y
   comprueba el SHA-256; si el `catalog.json` lo pide, se regenera con
   `python tools/catalog.py build`.
4. Un **mantenedor** de IngeCAD revisa y fusiona. Entonces el complemento aparece
   en `https://ingecad.org/complementos`.

## 5. Comprobación final (prueba de humo)

Desde el **centro de extensiones** de IngeCAD 0.8.0 en Windows, instala
«Arquitectura» desde el catálogo y verifica que **carga** y que las órdenes del
perfil Planos 2D funcionan (`MURO`, `CARPINTERIA`, `ARMARIOBIM`, `RECINTO`,
`SUPERFICIES`, `CUBIERTAARQ`, `SECCIONARQ`, `COTAMUROS`, `ARQVALIDAR`).

## Notas

- El `PLUGIN = PluginSpec(id="arquitectura", …)` ya cumple el requisito literal
  del robot.
- `tags = ["architecture", "drawing", "productivity"]`; `ingecad = "0.8.0"`.
- Las fichas (`name`/`summary`) no usan nombres comerciales.
- La extensión de IngeTrazo (`ingetrazo_ext`) se distribuye con el paquete
  completo (`scripts/empaquetar.py`), **no** por este catálogo.
