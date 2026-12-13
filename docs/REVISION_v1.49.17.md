# Revisión e integración v1.49.17-dev

Fecha: 13-12-2026. Base: v1.49.15-dev, commit
`b88bbfc2df089bf6abd0aa815d74de5fbd6337a3`, rama
`claude/amazing-fermi-y6us1e` de `Urkoh00/arquitectura-bim2d-ingecad`.
La integración se publica en `integraciones/v1.49.17-dev`, conservando las ramas existentes.
El propietario confirmó expresamente el número 1.49.17.

## Material recibido y veredicto

Las cinco sumas SHA-256 del manifiesto recibido coinciden con los dos ZIP,
el dosier, el manual y el parche. Los ZIP pasan CRC y no presentan rutas de
extracción absolutas ni ascendentes. El prefijo `_unchecked_` es una advertencia
de la plataforma; no demuestra un defecto del contenido.
`Archives changed.txt` solo contiene esa advertencia: no es un inventario de cambios.
Los 227 módulos del dosier coinciden con las fuentes. Los 290 archivos del núcleo
y de la extensión comparados coinciden entre el instalable y las fuentes.
El parche se aplica sin conflictos a la base, y sus cambios coinciden con las
fuentes recibidas. Las diferencias adicionales son la numeración, documentación
y expectativa de versión de la prueba de carga. No falta ningún archivo versionado
de la base. Se excluyen las cachés locales que acompañaban al ZIP recibido.

**Conclusión:** las tres correcciones son pertinentes y se integran. La entrega
se reconstruye desde el árbol revisado; no se redistribuyen sin más los ZIP recibidos.

## Correcciones verificadas

| Corrección | Causa | Verificación independiente |
| --- | --- | --- |
| Deshacer de cotas | Consultar `dimstyle` en una LWPOLYLINE lanza `DXFAttributeError`. | Modelo, bloque y papel con polilínea y DIMENSION; distingue estilo usado de libre. Deshacer/Rehacer de estilo sin borrar la geometría existente. |
| Cubierta plana escalada | `flat_thickness` y `flat_overhang` no figuraban como longitudes. | 300 y 500 mm pasan a 0,3 y 0,5 m; conserva pendiente, origen e ida/vuelta. |
| Nivel ajeno al catálogo | `next()` sin defecto lanzaba `StopIteration`. | Nivel conocido conserva código; nivel ajeno usa su sufijo anterior; creación, Deshacer y Rehacer mantienen identidad y catálogo. No se inventa otro nivel ni código. |

Estas ocho pruebas producen siete fallos y un acierto con los tres módulos
originales de v1.49.15; con las correcciones, las ocho pasan. La prueba que ya
pasaba comprueba que los niveles conocidos conservan su comportamiento.

Se añade una corrección de empaquetado: excluir `.ruff_cache` del ZIP de fuentes.
La prueba crea esa caché en una copia aislada del repositorio y comprueba el ZIP:
falla antes de la exclusión y pasa después. Cada corrección de código lleva su
propio commit y su prueba. Todos los commits nuevos usan la identidad privada
`Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`.

## Revisión de los cambios en pruebas

- Las pruebas de cubiertas en mm construyen un dibujo preexistente para ensayar
  la copia escalada: se permite montarlo con la cabecera en metros y se restaura
  en `finally`. No se elimina el rechazo de edición interactiva en unidades ajenas.
- La copia escalada no ofrece retorno editable (decisión M-24 ya implementada):
  se comprueba `roundtrip is None` y se mantienen las magnitudes físicas y el
  estado del dibujo original. La altura del muro se comprueba en el contrato.
- Las pruebas de fichas reciben una ventana Qt real como padre; no se desactiva
  la guarda de disponibilidad de diálogos del plugin.
- Crear similar de puerta espera la orden específica vigente, `PUERTAARQ`.
- La comprobación de hojas correderas distingue los rectángulos de hoja de las
  polilíneas de manilla; mantiene el número de hojas y su posición exterior.
- El aviso de particiones virtuales se ajusta al texto vigente «viajan como referencia».

## Entorno y alcance de la verificación

- Linux, Python 3.12.14, ezdxf 1.4.5, Shapely 2.2.0 e IfcOpenShell 0.9.0.post1.
  Qt/PySide6 6.11.3 y pytest 9.1.1, dentro de los requisitos
  actuales del anfitrión. No se instala ninguna biblioteca de SketchUp.
- IngeCAD `main`, commit `6be5400778c7fa46e97a695021554ab7af22d87f`:
  incluye la aportación 163 (Deshacer de transformaciones con matriz Python)
  y la 174 (centro geométrico a coordenadas grandes, commit `838ef3b…`).
  Las 17 pruebas de esos dos archivos del anfitrión pasan, sin modificarlo.
- IngeTrazo v0.6.5.1, commit `aa5370f18955e03fb3fec7bbbf743a63da910891`.
- Batería del plugin con `ARQ_PERFIL=termico`, Qt real en modo `offscreen`,
  archivos en lotes aislados de ocho. No se presenta esto como un recorrido
  manual en una ventana visible ni como ensayo de los binarios Windows/macOS.
- Comprobación del paquete con los cargadores de ambos anfitriones:
  carga 2D, carga de extensión y carga de carpeta única correctas;
  58 copias compartidas verificadas por SHA-256.

Los resultados declarados por el autor de v1.49.16 (4.866 correctas y 9 omitidas
con IngeTrazo 0.6.4.2) se conservan como antecedente atribuido, no como resultado
propio ni como motivo para ensayar otra vez una versión anterior.

## Resultado final propio

**4.875 correctas, 6 omitidas, 0 fallos y 0 errores**: 4.881 casos en los
51 lotes de la batería del plugin. Aparte, las 17 pruebas de IngeCAD relacionadas
con 163 y 174 pasan. Los JUnit conservan los resultados por caso.

La primera pasada encontró once rechazos por expectativas antiguas de versión
(R48 y R50 exigían literalmente 0.6.4.2). Al indicar explícitamente 0.6.5.1,
se descubrió además una expectativa obsoleta de USDZ: el escritor actual **ya
omite los hijos ocultos**, mientras que la prueba esperaba reproducir su fuga.
Se actualizan solo esos arneses y se repiten sus dos lotes completos: quedan
verdes. Se conserva la primera pasada y el ensayo intermedio en las evidencias;
no se retiran casos ni se cambian comprobaciones de cantidades o geometría.
El arnés R48 también comprueba que una versión objetivo distinta sigue rechazándose.

La protección adicional del plugin que rechaza ciertas escenas con hijos ocultos
se conserva. Ahora puede ser más restrictiva de lo necesario: revisar su retirada
es una mejora para la adaptación posterior, no un fallo de fuga en esta entrega.

Las seis omisiones son: catálogo BDC externo, IFC reales del catálogo,
JSON externo del productor (`ARQ_PLANTAGEN_V18`), ensayo multicapa que requiere
una copia de IngeTrazo con R48B aplicada, archivos reales de IVE/HULC y
un dibujo externo (`ARQ_VISTAS_DXF`). No se aplican parches a los anfitriones para
forzar esos ensayos ni se solicitan planos privados.

## Límites y siguiente trabajo

Esta revisión verifica la propuesta recibida y su integración. No es una auditoría
completa nueva, no acredita el cumplimiento normativo del plugin y no incorpora
las nuevas prestaciones BIM de IngeTrazo. Esa auditoría y adaptación quedan a la
decisión del propietario después de esta entrega.

La configuración de CI heredada sigue fijando los tags antiguos de los anfitriones;
esta entrega documenta los commits reales de la verificación local. Debe revisarse
esa configuración al abordar la adaptación, para que CI refleje el entorno objetivo.
La publicación se marca `[skip ci]` para no iniciar ensayos sobre esos tags
antiguos, de acuerdo con la directriz de usar solo los anfitriones actuales;
los resultados publicados proceden de la batería local descrita aquí.
Las carpetas de instalación siguen siendo exclusivamente `arquitectura_ingecad`
y `arquitectura_ingetrazo`. No se modifica IngeCAD ni IngeTrazo ni se abre PR,
incidencia, comentario o publicación de versión oficial.

## Reproducción

Con las dependencias de desarrollo instaladas en un entorno propio, y las fuentes
de los anfitriones en los commits indicados:

```sh
export INGECAD_SRC=/ruta/ingecad
export INGETRAZO_SRC=/ruta/ingetrazo
export ARQ_PERFIL=termico
export QT_QPA_PLATFORM=offscreen
export PYTHONDONTWRITEBYTECODE=1
python -m pytest -q tests/test_v14917_cotas.py tests/test_v14917_cubierta_plana.py tests/test_nivel_ajeno_sin_catalogo.py
python -m pytest -q tests/test_paquete.py
python scripts/empaquetar.py
python scripts/comprobar_paquete.py dist/Arquitectura_Ingecad_v1.49.17-dev.zip --ingecad "$INGECAD_SRC" --ingetrazo "$INGETRAZO_SRC"
```

La entrega conserva los JUnit y resúmenes de cada lote, las comprobaciones del
material recibido, las reproducciones antes/después y los parches de los commits.
El manual DOCX se genera con Pandoc desde `docs/MANUAL.md` de esta misma versión.
