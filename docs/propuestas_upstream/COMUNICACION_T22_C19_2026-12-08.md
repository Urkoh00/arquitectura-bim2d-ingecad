# T-22 (IngeTrazo) y C-19 (IngeCAD): incidencias publicadas — 08-12-2026

**Publicadas por el propietario el 08-12-2026:** T-22 →
[ingelibre/ingetrazo#1850](https://github.com/ingelibre/ingetrazo/issues/1850);
C-19 → [ingelibre/ingecad#175](https://github.com/ingelibre/ingecad/issues/175).
Adjuntos: `T22_IngeTrazo.zip` y `C19_IngeCAD.zip`.

Preparadas por Claude para que el propietario (`Urkoh00`) las publique. Son las
dos aportaciones de la semana (tope de 1–2 por semana; E13, B.1). Cada una lleva
su parche con la identidad `Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`.

| Ref. | Proyecto | Base | Parche | Pruebas |
|---|---|---|---|---|
| T-22 | IngeTrazo | `main` `7f8adf5` (0.6.4.2) | `ingetrazo/0008-IFC-write-a-stair-s-standard-Pset_StairCommon-geomet.patch` | 10 nuevas en verde; 27 ficheros IFC/BIM/entrega: mismas 2 fallas que sin el parche (falta un módulo en el entorno, `test_delivery_workflow`); IfcOpenShell: 0 errores EXPRESS |
| C-19 | IngeCAD | `main` `32a15cb` (0.8.0) | `ingecad/0002-tools-report-a-plugin-tool-s-errors-in-on_point-on_o.patch` | 4 nuevas: fallan sin el parche y pasan con él; batería completa sin fallos nuevos (apartado «Resultados») |

**Comprobación con el plugin (T-22):** con IngeTrazo parcheado, la escalera de
`ESCALERAARQ` llega al IFC con `Pset_StairCommon` = {NumberOfRiser 16,
NumberOfTreads 15, RiserHeight 0,175, TreadLength 0,28} y `scripts/validar_ifc.py`
pasa sin errores. El plugin no necesita cambios: ya pone esos valores en
`group.ifc["psets"]`.

**Cómo publicarlas:** abrir una incidencia en cada repositorio con el texto
inglés de abajo y adjuntar el parche (o abrir una PR desde una rama con el
commit, si el mantenedor lo prefiere).

---

## IngeTrazo — texto de la incidencia (inglés)

**Title:** IFC: a stair's standard Pset_StairCommon geometry cannot be written

**Body:**

The IFC writer takes element properties only through
`core.turkiye_delivery.property_values`, i.e. from the delivery profile's
table. For `IfcStair` that table admits `Pset_StairCommon` with `FireRating`
and `FireExit` only, and its value kinds are `IfcLabel`, `IfcBoolean` or a
positive number. So the IFC4 properties that describe the stair itself —
`NumberOfRiser`, `NumberOfTreads` (`IfcCountMeasure`), `RiserHeight`,
`TreadLength`, `WaistThickness` (`IfcPositiveLengthMeasure`) — cannot reach
the file, although an authoring tool knows them exactly and quantity
take-off and code-checking tools read them by name.

Adding them to `turkiye_delivery.json` did not seem right: that table is
traceable to the Turkish annex and should keep meaning only that.

The attached `T22_IngeTrazo.zip` (a patch for `git am`, the plain diff and the resulting files, on `7f8adf5`) adds a small, separate path,
in the spirit of `element_status`:

- `core/ifc_common_properties.py` lists the IFC4 common properties a tag may
  carry in `tag["psets"]` (today only the five of `Pset_StairCommon` above,
  with their measures). Only those are read; any other set in the tag is
  left alone, so producers can keep their own sets there.
- `formats/ifc.py` adds them to the element's property values. A delivery
  profile's value for the same property wins. `IfcCountMeasure` is written
  as an integer.
- A count that is not a non-negative integer, or a length that is not
  positive and finite, raises `ValueError` before the file is written, as a
  bad `status` does.
- The Türkiye delivery profile and its table are untouched.

Tests: `tests/test_ifc_stair_common_properties.py` (10): measures written,
nothing written without tag values, other sets ignored, delivery value wins
in one merged set, six wrong values rejected before writing, and
IfcOpenShell reads the set with no EXPRESS errors. The IFC/BIM/delivery
test files give the same results with and without the patch.

The list can grow later (e.g. `Pset_StairFlightCommon` once flights are
written as `IfcStairFlight`, or `Pset_RampCommon`); I kept it to what we can
test today.

---

## IngeCAD — texto de la incidencia (inglés)

**Title:** A plugin tool that raises in on_point, on_option or preview_segments escapes into Qt (and breaks painting)

**Body:**

`ToolController` already guards a running tool's `on_selection_step`,
`extra_osnaps`, `preview_entities` and `overlay`, and `MainWindow` guards
`on_key`: a plugin's tool that raises is reported on the command line. Three
calls are not guarded in 0.8.0 (`32a15cb`):

- `on_point` (`views/tool_controller.py`, lines 2933, 2965, 3853, 3857);
- `on_option` (line 3787);
- `preview_segments` (line 3897), which `views/viewport.py` (≈ line 1889)
  calls **inside `paintEvent`**: a tool whose preview raises fails every
  repaint while the cursor moves.

In `on_point` and `on_option` the exception goes up into the Qt mouse
handler or the command line half-way through, with no message for the
user.

The attached `C19_IngeCAD.zip` (a patch for `git am`, the plain diff and the resulting files, on `32a15cb`) follows the existing guards:

- `preview_segments` returns `[]` on an error, as `tool_overlay` does;
- the four `on_point` calls go through `_tool_point`, which reports
  `Type: message` on the command line and leaves the tool running, as for
  `on_key` and `on_selection_step`;
- an `on_option` that raises is reported and the text is taken as answered,
  so it is never read again as a point.

Tests: `tests/test_plugin_tool_errors.py` (4) — typed point, clicked point,
option and preview of a faulty plugin tool. All four fail without the patch
and pass with it.

---

## Resultados

- **IngeCAD 0.8.0 con C-19:** batería completa, 2577 correctas, 38 omitidas y
  18 fallos. Sin el parche, 17 de esos 18 fallan igual (son del entorno sin
  ventana). El otro, `test_vp_clip_live.py::test_a_baked_pan_shows_the_bakes_it_makes`,
  pasa con el parche tres veces seguidas ejecutado solo: es inestable bajo
  carga en paralelo y no toca las llamadas que cambia el parche.
- **IngeTrazo con T-22:** 27 ficheros de pruebas IFC, BIM y de entrega: 416
  correctas; las 2 fallas (`test_delivery_workflow`, módulo ausente en el
  entorno) salen igual sin el parche.
