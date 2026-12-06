# Referencias de API y documentos para la siguiente auditoría

Cadena comprobada el 05-12-2026: **IngeCAD 0.8.0** e **IngeTrazo 0.6.4.2**.
No se han ensayado instalaciones anteriores ni se incorporan sus fuentes al plugin.
Los perfiles deciden la oferta, nunca modifican los datos del modelo.

## Fuentes de los contratos públicos utilizados

| Anfitrión | Revisión | Archivo y API consultada |
| --- | --- | --- |
| IngeCAD | `32a15cbd573b62f7c0d31aa6329d82fad55fb950` | `core/plugins.py`: `PluginSpec`, `MenuItem`, `Submenu`, `ToolbarItem`, `load_plugin`, `PluginContext.execute` |
| IngeCAD | misma revisión | `core/commands.py`: historial y comandos reversibles; `core/layers.py`: comandos nativos de capas |
| IngeTrazo | `65e2ed8de377faa1909a379b4932050b2ba8e508` | `core/scene.py`: `Scene`; `core/history.py`: `History` y comandos de grupos |
| IngeTrazo | misma revisión | `formats/igz.py`: `save_scene`, `load_into`; `formats/ifc.py`: escritor IFC oficial |

Fuentes oficiales: <https://github.com/ingelibre/ingecad> y
<https://github.com/ingelibre/ingetrazo>. Las revisiones identifican lo consultado;
no se convierten en una promesa de compatibilidad futura.

## Documentos incluidos

El ZIP instalable y las fuentes incluyen `docs/`, `CHANGELOG.md` y los scripts.
El dosier `AUDITORIA_FUENTES` reúne código: no sustituye al ZIP de fuentes ni al
manual. La entrega de la fase 4 añade `MANIFIESTO_REVISION.json` con los nombres,
tamaños y SHA-256 de los cuatro artefactos, y la presencia y huella de cada
documento en los ZIP de fuentes e instalable. Permite distinguir una omisión
de la entrada del auditor de un archivo ausente en la distribución:

- `docs/GUIA_DEL_CODIGO.md`: convenciones y responsabilidades de módulos.
- `CHANGELOG.md`: antecedentes por versión, que no se reescriben como estado actual.
- `docs/AUDITORIA3_CIERRE.md` y `docs/AUDITORIA3_PARTE7.md`: recálculo y observador.
- `docs/REGISTRO_UPSTREAM.md`: límites y propuestas; no acredita su integración oficial.
- `docs/ESTRUCTURA_CUBIERTA_R34.md` y `docs/PLUVIALES_R35.md`: alcance de esos cálculos.
- `docs/R47_HUECOS_DBHE.md`: alcance térmico experimental.
- `docs/ENTRADA_REVISADA.md` y `docs/ARMARIOS_R41.md`: contratos y armarios.
- `docs/AUDITORIA72_FASE1.md` a `docs/AUDITORIA72_FASE6.md` y
  `docs/AUDITORIA78_FASE1.md` a `docs/AUDITORIA78_FASE4.md`: correcciones
  integradas; no se reaplican sus parches sobre el main actual.
- `docs/MANUAL.md`: estado actual y límites; sus tablas generadas prevalecen
  sobre cifras de entradas históricas del registro de versiones.
- `docs/INVENTARIO_ORDENES.json` y el bloque generado de `docs/MANUAL.md`:
  órdenes disponibles, variantes, alias y acceso por perfil.

## Mantener sincronizada la referencia de órdenes

Con las fuentes del editor vigente accesibles mediante `INGECAD_SRC`:

```bash
python scripts/inventario_ordenes.py
python scripts/inventario_ordenes.py --comprobar
```

La primera orden actualiza JSON y manual; la segunda solo comprueba. Carga la
especificación real de cada perfil y restaura el entorno al terminar. No toca
el dibujo ni simula otro registro de órdenes. Una orden registrada pero fuera
del perfil figura como no disponible; no se cuenta su mensaje de aviso como
una herramienta ofrecida. Las utilidades heredadas conservan sus limitaciones.

## Usabilidad, etapa 2 — v1.48.84-dev

- [Alcance y pruebas](USABILIDAD_ETAPA2.md): paleta, doble clic y Crear similar.
- API de IngeCAD 0.8.0: `core/plugins.py` (`Row`, `PluginSpec.properties_sections`,
  `PluginContext`), `ui/properties_panel.py` y el despacho de doble clic del
  anfitrión. El producto no sustituye métodos internos del anfitrión.
- Núcleo del plugin: `paleta_arq.py`, `muebles_edicion.py`, `crear_similar.py`,
  `double_click.py`; validadores compartidos con fichas y variantes textuales.

## Usabilidad, mejora 3 — v1.48.85-dev

- [Alcance y pruebas](USABILIDAD_ETAPA3.md): fuentes incompletas y manillas.
- `esquemas_modelo` define los obligatorios; `validacion_fuentes` comprueba su
  presencia y formato. Los motores existentes validan medidas y geometría.
- `manillas`, `openings`, `curved_carpentry` y `exchange` comparten ejes y cuerpos;
  las proyecciones no se utilizan para inventar cantidades.

## Usabilidad, mejora 4 — v1.48.86-dev

`Tool.preview_segments` y `Tool.overlay` son las vías públicas de previsualización.
Las preferencias de catálogo usan QSettings en un espacio propio; las inserciones
usan `muebles.insertar`, y los alzados `SafeArchitecturalCommand`/`VistaArq`.
La guía no importa librerías ni código de OpenCalque y no modifica los anfitriones.

## Perspectiva geométrica — v1.48.87-dev

Tool.preview_segments/overlay, registro de herramientas y MenuItem en la API
pública de IngeCAD 0.8.0. No se sustituye ningún atributo interno del anfitrión.
La cámara y la ocultación son geometría pura; la persistencia y el historial
reutilizan VistaArq y SafeArchitecturalCommand. Las copias compartidas se
generan por bundle_roundtrip y cargan sin IngeCAD en IngeTrazo 0.6.4.2.
