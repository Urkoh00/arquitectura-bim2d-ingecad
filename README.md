# Arquitectura BIM-2D para IngeCAD

Plugin de arquitectura para [IngeCAD](https://github.com/ingelibre/ingecad): dibujo de
plantas en 2D, con la agilidad de un CAD de arquitectura, en el que cada muro, pilar, puerta o
ventana es desde el principio un **objeto BIM** (identidad persistente, clase IFC, parámetros 3D,
propiedades y relaciones). El modelo se transfiere a
[IngeTrazo](https://github.com/ingelibre/ingetrazo), que lo representa en 3D y lo exporta a IFC.

```
IngeCAD + plugin Arquitectura  ──.arqbim──▶  IngeTrazo (extensión)  ──▶  IGZ  ──▶  IFC
       (planta 2D BIM)                          (modelo 3D)
```

**Estado: experimental (v1.49.25-dev).** No usar todavía en proyectos reales.

**Manual de uso:** [`docs/MANUAL.md`](docs/MANUAL.md) (también dentro del ZIP), actualizado en cada versión.

La v1.49.25 corrige la entrada interactiva de desniveles, las medidas con coma y
operaciones en SOLAR y el contexto del panel no modal. [Informe](docs/AUDITORIA_GOOGLE_v1.49.25.md).

La v1.49.24 contrasta la auditoría recibida y corrige escaleras, encuentros de
la paleta, tolerancias de ARQVALIDAR y GML. [Informe](docs/AUDITORIA_GOOGLE_v1.49.24.md).

La v1.49.23 comprueba también el trazado derivado, conserva la validez al mover
el papel y cierra el recorrido nativo hasta PDF. El manual completo se construye
en Word, PDF y Markdown desde una sola fuente.
[Alcance y pruebas](docs/VISTAS_FASE5_v1.49.23.md).

La v1.49.22 añade alzados interiores por recinto y un gestor de vistas, con selección
de lados, referencias a las caras interiores y series en un Deshacer.
[Alcance y pruebas](docs/VISTAS_FASE4_v1.49.22.md).

La v1.49.21 permite editar el elemento original desde un alzado o sección,
con referencias persistentes y actualización de esa vista en un solo Deshacer.
[Alcance y pruebas](docs/VISTAS_FASE3_v1.49.21.md).

La v1.49.20 añade edición de cámaras existentes y recorrido geométrico provisional,
con Aplicar/Cancelar, agarres en planta y edición por texto.
[Alcance y pruebas](docs/VISTAS_FASE2_v1.49.20.md).

La v1.49.19 añade guías editables para secciones y alzados, con flechas,
profundidad, ficha y paleta compartidas. [Alcance y pruebas](docs/VISTAS_FASE1_v1.49.19.md).
Las siguientes fases de cámaras y vistas siguen el [plan de implementación](docs/PLAN_USABILIDAD_VISTAS.md).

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

GitHub Actions las ejecuta en cada envío de código, en Linux y en Windows, contra la última
versión publicada de IngeCAD y contra su rama principal; el resultado de cada ejecución es el que
cuenta (las cifras no se copian aquí porque cambian con cada versión). Con un IngeCAD anterior a la
0.8, unas pocas pruebas se omiten: las que necesitan sus reactores oficiales. Son pruebas sin
pantalla: no sustituyen la prueba manual en el IngeCAD instalado.

## Colaboración con IngeCAD e IngeTrazo

Antes de implementar algo se busca si IngeCAD o IngeTrazo ya lo resuelven. Cuando falta algo o
se detecta un defecto, se documenta y se propone con humildad a su desarrollador mediante
incidencias en sus repositorios; este plugin se adapta a lo que él decida.

## Licencia

GPL-3.0-or-later, la misma que IngeCAD e IngeTrazo (el plugin importa el núcleo de IngeCAD).
Véase `LICENSE`.

Parte del código se ha desarrollado con ayuda de un asistente de IA (Claude, de Anthropic),
revisado y probado por el autor.


R21: [edición de tipos en IngeTrazo y SINCRONIZARARQ](docs/R21_DISENO_Y_USO.md).
Revisión independiente: [informe v1.28](docs/REVISION_GENERAL_CODEX_v1.28_2026-11-18.md).


Desde v1.49.18 se elige 2D, 2D+BIM o 2D+BIM+Normativa en Opciones generales,
con aplicación al reiniciar IngeCAD. La primera publicación sigue aplazada;
[la auditoría](docs/AUDITORIA_v1.49.18.md) identifica las reservas de IFC y normativa.
