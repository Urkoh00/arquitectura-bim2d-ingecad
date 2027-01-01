# ARQBIM-CTEX — Arquitectura BIM-2D para IngeCAD

Plugin de arquitectura para [IngeCAD](https://github.com/ingelibre/ingecad): dibujo de
plantas en 2D, con la agilidad de un CAD de arquitectura, en el que cada muro, pilar, puerta o
ventana es desde el principio un **objeto BIM** (identidad persistente, clase IFC, parámetros 3D,
propiedades y relaciones). El modelo se transfiere a
[IngeTrazo](https://github.com/ingelibre/ingetrazo), que lo representa en 3D y lo exporta a IFC.

```
IngeCAD + plugin ARQBIM-CTEX        ──.arqbim──▶  IngeTrazo (extensión)  ──▶  IGZ  ──▶  IFC
       (planta 2D BIM)                          (modelo 3D)
```

**ARQBIM-CTEX** es el nombre visible del plugin: **ARQ**uitectura, **BIM** (modelo de información de la edificación) y **CTEX**, que une **CTE** (Código Técnico de la Edificación) y **EX**tremadura compartiendo la E para no repetirla. Se dibuja la
arquitectura; cada elemento es un objeto BIM; sobre ese modelo se comprueba el CTE; y nace y se adapta a
Extremadura (zonas climáticas por municipio, normativa autonómica). Se llamó «Arquitectura» hasta la
1.49.44 y «ARQBIM» de la 1.49.45 a la 1.49.50; el sufijo distingue el proyecto de otras aplicaciones y
empresas con ese nombre. El identificador interno (`arquitectura_ingecad`) y las capas `ARQ-*` no
cambian: los dibujos y ajustes anteriores siguen valiendo.

**Estado: experimental (v1.49.77-dev).** No usar todavía en proyectos reales.

**Manual de uso:** [`docs/MANUAL.md`](docs/MANUAL.md) (Word y PDF ilustrados acompañan a la entrega para integración) y [guía rápida](docs/GUIA_RAPIDA.md), también dentro del ZIP.

La v1.49.43 trae la cota de un muro a sus vecinos con candado, el menú del botón derecho con las órdenes del plugin, una ficha única para cualquier selección, la escalera de caracol y puntos nuevos en el recorrido de una escalera. En Extremadura, la zona climática sale del municipio (documento reconocido CTE-DR-052/16).
[Alcance, pruebas y límites](docs/USABILIDAD_Y_CARACOL_v1.49.43.md). Los cambios
de las versiones anteriores están en [`CHANGELOG.md`](CHANGELOG.md).

> Este repositorio es solo el plugin. No es un fork de IngeCAD ni de IngeTrazo, ni tiene
> relación con los visores BIM del mismo autor
> ([visor-bim-desktop](https://github.com/Urkoh00/visor-bim-desktop),
> [visor-unificado-bim](https://github.com/Urkoh00/visor-unificado-bim)).

## Principio

La planta 2D, el sólido 3D y el IFC salen de **una sola definición**: el plugin calcula una vez
la huella final de cada elemento (encuentros L/T/X resueltos, sin solapes) y de ella derivan el
contorno en planta, el sólido estanco y las cantidades. IngeTrazo no recalcula geometría.

## Qué hay

| Carpeta | Contenido |
|---|---|
| `arquitectura_ingecad/` | El plugin de IngeCAD (comandos `MURO`, `PILAR`, `CARPINTERIA`, `RECINTO`, `UNIONESARQ`, `EXPORTARBIM`, `ARQVALIDAR`…) |
| `arquitectura_ingecad/geom/` | Motor geométrico en Python puro: encuentros por nodos, polígonos, sólidos |
| `arquitectura_ingetrazo/` | Extensión de IngeTrazo que abre los `.arqbim` como grupos BIM etiquetados |
| `tests/` | Pruebas automáticas (geometría contrastada con shapely, DXF reales, cargador real de IngeCAD) |
| `docs/` | Diseño de espacios (`DISENO_ESPACIOS.md`), historial de versiones |
| `docs/propuestas_upstream/` | Parches **propuestos** a IngeCAD e IngeTrazo (no aplicados; se discuten con su desarrollador) |

## Instalación en IngeCAD

1. Descargue el ZIP de la última versión (o genérelo con `python scripts/empaquetar.py`).
2. Copie solo `arquitectura_ingecad/` del ZIP instalable en la carpeta de plugins de IngeCAD y reinicie. Retire las copias antiguas del mismo complemento para evitar duplicados.
3. Para IngeTrazo: copie la carpeta `arquitectura_ingetrazo/` (incluida en el ZIP) en la carpeta de plugins de
   IngeTrazo —una sola carpeta, con `arq_shared/` dentro—; aparecerá *Importar arquitectura IngeCAD (.arqbim)…*.

## Pruebas

```bash
git clone https://github.com/ingelibre/ingecad ../ingecad     # o defina INGECAD_SRC
pip install -r ../ingecad/requirements.txt -r requirements-dev.txt
python -m pytest -q
```

GitHub Actions ejecuta la batería en Linux y Windows con IngeCAD **0.8.3**
(commit `383536be9f1b76920c63a2e69fb69c52da5f1dd9`) e IngeTrazo **0.6.6**.
La matriz comprueba el motor nativo compilado y su desactivación (`INGECAD_NATIVE=0`).
La provisión de prueba usa los conversores DWG del paquete oficial, con SHA-256 fijado.
No se ensayan versiones anteriores. El recorrido de opciones utiliza la ventana real
con plataforma Qt `offscreen`, botones y entrada escrita; no sustituye la revisión
manual en el programa instalado.

## Colaboración con IngeCAD e IngeTrazo

Antes de implementar algo se busca si IngeCAD o IngeTrazo ya lo resuelven. Cuando falta algo o
se detecta un defecto, se documenta y se propone con humildad a su desarrollador mediante
incidencias en sus repositorios; este plugin se adapta a lo que él decida.

## Licencia

GPL-3.0-or-later, la misma que IngeCAD e IngeTrazo (el plugin importa el núcleo de IngeCAD).
Véase `LICENSE`.

Parte del código se ha desarrollado con ayuda de un asistente de IA (Claude, de Anthropic),
revisado y probado por el autor.
