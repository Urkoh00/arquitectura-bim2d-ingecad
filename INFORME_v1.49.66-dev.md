# Informe de integración — v1.49.66-dev

Fecha: 23-12-2026. Encargo original: «ideas pendientes», numerado v1.49.64-dev.

## Resultado

**Batería completa final: 6669 pruebas correctas, 9 omitidas y 0 fallos.**
La ejecución final se conserva íntegra en JUnit y log. Revisión ensayada:
`ac334e120b2b9e1dcf0e317c446706b0c2daa20d`; el commit posterior añade únicamente este informe.
El recorrido con ventana expuesta
comprueba las herramientas nuevas, selección nativa, Deshacer/Rehacer y salida PDF.
El instalable aislado carga en los dos anfitriones y verifica sus 73 módulos compartidos.

La entrega se propone a Claude para revisión e integración. No se fusiona ni se publica
una versión en main. No contiene código del plugin usado como referencia, datos de
terceros, planos del propietario ni una biblioteca de SketchUp.

## Base y numeración

- Base inicial del encargo: v1.49.63-dev, `013a54a5484dc04a980c8d358a5615e8a2f952f8`.
- El propietario pidió después tener en cuenta el nuevo cálculo acústico.
- Base efectiva: **v1.49.65-dev, `4cae6139504479dcbfe4a5bf35d209630812026c`**, con la opción simplificada del DB-HR.
- La propuesta se numera **v1.49.66-dev**, rama `codex/v1.49.66-dev`, para no retroceder
  la versión de la base ni ocultar sus avances. No se alteran los módulos de acústica.
- Anfitriones: IngeCAD 0.8.0 e IngeTrazo 0.6.6, las versiones publicadas indicadas.
- Entorno: Linux, Python 3.12.14, PySide6 6.11.3 y ezdxf 1.4.5.
- Autor y committer: `Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`.

## Apartados del encargo

| Apartado | Resultado | Pruebas y evidencia |
| --- | --- | --- |
| 2.1 Proyecciones | `PROYECCIONESARQ` y `-PROYECCIONESARQ`: planta receptora, encima/debajo, impresión, estado, actualización y eliminación | `test_v14966_proyecciones.py`: dos plantas, forjado con hueco y desfase, alero real, escalera desde abajo, estado obsoleto y Deshacer/Rehacer. Contrato idéntico y texto IFC idéntico con fecha fija |
| 2.2 Notas manuales | Ya se conservaban: no se cambia `VistaArq` | `test_actualizar_conserva_linea_texto_bloque_y_dimension_manuales`: mismas entidades y atributos después de Actualizar, Deshacer y Rehacer |
| 2.3 Ayuda | Botón Ejecutar, doble clic y `-AYUDAARQ ejecutar ORDEN`, con comprobación del perfil | `test_v14966_notas_y_ayuda.py`; recorrido nativo: la ayuda cierra y deja activa COTACADENA |
| 2.4 Selección | Clase, tipo, categoría, nivel, espesor del muro con tolerancia y fase efectiva | `test_v14966_seleccion.py`; selección pública, sin escritura ni historial. En ventana: cuatro muros seleccionados, también mediante texto con nombre de nivel entre comillas |
| 2.5 Impresión | Avisos antes de FORMATO y en el cuadro nativo de impresión; no vetan ni reparan | `test_v14966_impresion.py`; captura del aviso completo y PDF nativo de 10781 bytes |
| 2.6 Cotas | COTAPENDIENTE y variante; COTACADENA y variante. El barrido existente COTAMUROS se reutiliza | `test_v14966_cotas.py`: porcentaje real del faldón/rampa, cambio de pendiente, estado/actualización, identidad, contrato e historial; cadena completa en un Deshacer; barrido de caras interiores |
| 2.7 Motor externo | Solo evaluación; se recomienda no sustituir el actual | `docs/EVALUACION_ESQUELETO_v1.49.66-dev.md`, ocho casos, cinco repeticiones por motor, aristas, residuos de planos, superficies y límites |

### Pruebas que fallaban antes

Se conservaron los registros rojos de proyecciones, ayuda, selección, revisión de
impresión y cotas antes de añadir sus implementaciones. Los casos nuevos fallaban
por funciones u órdenes ausentes. La regresión del forjado superior con desfase
falló con la primera implementación y pasa con la corrección por vínculo de nivel.
La conservación de notas y el barrido ya existían: sus pruebas son controles del
comportamiento actual, no se atribuyen a una corrección inventada.

Una primera pasada de desarrollo detectó la fila de versión aún ausente en la tabla
del manual mientras se completaba la documentación. Se corrigió, se repitió la prueba
y se reinició la batería completa. La siguiente pasada detectó cuatro recorridos
aún ausentes en el arnés general de aceptación: COTACADENA y COTAPENDIENTE, con y sin
guion. Se añadieron recorridos reales de creación, con su comprobación de Deshacer y
Rehacer. Se conservan el rojo y el verde; la batería completa se repitió después.
Los resultados de las pasadas previas no se suman a los finales.

### Decisiones conservadoras y límites

- Las proyecciones son auxiliares derivados; no se guardan como elementos físicos.
  Se excluyen expresamente también de `plan_references`, para que no viajen siquiera
  como referencia de planta a IngeTrazo. Son capas por planta y no imprimibles por defecto.
- Los aleros se leen de la solución ya resuelta de la cubierta, incluidos sus vuelos.
  Se consideran los que quedan sobre la planta hasta la cota de la siguiente. La
  escalera inferior se reconoce por su cota de llegada. No es una proyección general
  de todos los objetos del edificio ni un corte de peldaños por un plano de planta.
- Las notas independientes se conservan en su posición. La geometría marcada como
  generada sigue siendo regenerable. No se recolocan notas del proyectista al crecer
  el contorno de una vista.
- La selección comparte la clasificación de FICHAARQ, la categoría de muro y la fase
  efectiva. El espesor de este filtro es el del muro; no se inventa una equivalencia
  con la anchura de un pilar ni con un espesor de cubierta compuesto.
- Las cotas de pendiente leen las caras reales del contrato. Una superficie horizontal
  da 0 %. Un punto entre dos gradientes distintos se rechaza; si la fuente cambia y el
  punto original deja de pertenecerle, se debe designar de nuevo. El texto porcentual
  es derivado, y la longitud gráfica del símbolo no es una longitud del edificio.
- La continuación de cadena prepara los puntos hasta Intro y usa AddDimensionCommand
  por el constructor existente. La cota de partida no se modifica. No admite cotas
  angulares ni convierte automáticamente la nueva cadena en una cadena asociada a muros.
- La comprobación de capas previa a imprimir se refiere al modelo; no resuelve por
  separado las anulaciones de visibilidad de cada viewport de una presentación.
- No se cambia el modelo al pasar de perfil, ni se añaden compatibilidades con versiones
  anteriores, migraciones o dependencias nuevas al núcleo.

## Manual y registro

El manual completo se entrega en **Word, PDF y Markdown**, con recursos para el Markdown.
PDF: **155 páginas, 140 marcadores y 99 figuras**.
Se añaden cinco capturas nativas propias de esta versión: proyecciones, selección,
ayuda, aviso de impresión y ventana del modelo. Se mantienen las figuras anteriores,
incluida la pestaña acústica integrada en la base. Word se ha vuelto a abrir y es A4.

El propietario pidió expresamente el manual: se genera como entrega separada.
**No se añaden PDF ni Word al PR**. El PR lleva MANUAL.md y sus imágenes,
GUIA_RAPIDA, GUIA_DEL_CODIGO, README, inventario de órdenes y novedades.

Registro final: **178 órdenes**, disponibles 147 en 2D,
157 en BIM y 178 con normativa. Las variantes textuales
nuevas comparten validación y aplicación con las órdenes de ficha o la misma herramienta.

## Propuesta para IngeCAD, sin enviar

IngeCAD 0.8.0 no ofrece un evento público antes de imprimir: `on_before` contempla
save/undo/close. Se utiliza un filtro Qt al mostrar su clase pública PrintDialog,
sin sustituir métodos ni modificar los ficheros del anfitrión. La etiqueta es informativa,
se le reserva espacio y se retira el observador al desactivar donde existe ese gancho.
En 0.8.0 se consulta además `PluginManager.active_specs()` antes de intervenir: el
recorrido nativo reproduce el fallo previo en `0d28636` y confirma que el aviso ya no
aparece tras desactivar. La recarga sustituye el observador propio mediante Qt público.

Propuesta: un evento informativo `before_print` o `on_before_print`, para el documento
y la presentación que van a imprimirse, que permita devolver mensajes y severidad sin
obligar a vetar la operación. Evitaría observar el diálogo concreto y cubriría también
la impresión directa sin diálogo. Se deja aquí para revisión de Claude; no se envía
como incidencia, PR ni comunicación a IngeCAD.

## Pruebas omitidas y comprobaciones pendientes

- `tests.test_biblioteca_termica::test_catalogo_real_instalado`: sin catálogo instalado (ARQ_BDC_PRUEBA)
- `tests.test_catalogo_constructivo::test_ifc_reales_del_catalogo`: sin IFC reales del catálogo (ARQ_CEC_PRUEBA)
- `tests.test_cobertura_copias::test_la_copia_del_plugin_cuenta_como_su_fuente`: could not import 'coverage': No module named 'coverage'
- `tests.test_depuracion_estatica::test_no_aparecen_avisos_nuevos_sin_revision`: Instale requirements-dev.txt para ejecutar la depuración
- `tests.test_depuracion_estatica::test_un_nombre_inexistente_produce_un_aviso_nuevo`: could not import 'ruff': No module named 'ruff'
- `tests.test_r45_cadena::test_contrato_externo_limpio_por_la_cadena_oficial`: Pendiente JSON limpio del productor: ARQ_PLANTAGEN_V18
- `tests.test_r48b_cadena_con_propuesta::test_contrato_actual_hasta_ifc_multicapa_con_propuesta_aislada`: Requiere copia aislada de IngeTrazo con la propuesta R48B aplicada
- `tests.test_v14915_forjados_ive::test_forjados_reales_reproducen_la_u_declarada`: sin IFC del IVE ni BDCatalogo reales
- `tests.test_vistas_arq::test_dibujo_de_prueba`: sin ARQ_VISTAS_DXF

Las tres comprobaciones omitidas por falta de `coverage`/`ruff` se repitieron después
habilitando las herramientas de desarrollo ya disponibles en un directorio separado:
**3 correctas, 0 omitidas y 0 fallos** (`herramientas_adicionales.xml` y su log). Se
conserva el resultado original de la batería completa; no se suman estas repeticiones.
Las otras seis omisiones requieren los catálogos, dibujos o productores externos indicados.

Se ensayó Linux con pantalla X11 virtual y Qt nativo, además de las pruebas sin ventana.
Quedan por comprobar Windows y sus impresoras, un convertidor DWG real y los receptores
IFC comerciales concretos del propietario. No se presenta la prueba del contrato y
su IFC como una certificación de interoperabilidad completa.

## Revisar e integrar

1. Revisar la rama `codex/v1.49.66-dev` y el PR dirigido a main; no se ha fusionado.
2. Contrastar la base acústica y los commits separados de implementación, pruebas y documentación.
3. Repetir las pruebas con las fuentes de IngeCAD 0.8.0 e IngeTrazo 0.6.6.
4. Revisar el manual ilustrado y las capturas antes de incorporar la versión.

En la entrega se incluyen el instalable experimental de revisión, las fuentes,
el dosier de código, el informe, parches con la identidad privada, evidencias sintéticas,
JUnit/logs de pruebas y SHA256SUMS. No se incluyen los paquetes externos de evaluación.
