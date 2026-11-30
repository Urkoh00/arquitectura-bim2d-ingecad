# R50 — adaptación y uso del modelador verificado

30-11-2026. Propuesta sobre Arquitectura **v1.48.47-dev**, con IngeCAD 0.8.0 e
IngeTrazo **0.6.4.2**, para revisión e integración de Claude. R49 queda separado.

## Resultado

La CI y el ensayo de la cadena usan 0.6.4.2. Se eliminan las referencias
operativas desactualizadas de los avisos y de las pruebas de CI. El umbral
`CADENA_ACTUAL` permanece en 0.6.4.1 porque identifica capacidades ya existentes;
`VERSION_ENSAYADA` identifica, por separado, la publicación obligatoria del ensayo.
No se sustituye una guarda exacta por una aceptación indiscriminada de versiones.

La extensión incorpora **Comparar cantidades de Arquitectura…** en el perfil
Modelo BIM o Térmico. Contrasta los valores del contrato con `core.takeoff.takeoff`
sobre la escena actual, usando los mismos objetos y GlobalIds que el IFC. Permite
seleccionar el objeto de una discrepancia y guardar todas las filas y los avisos
como CSV. Ninguno de esos pasos corrige automáticamente un valor o la geometría.

La misma ficha ofrece **Exportar escena a USDZ…**. Se delegan jerarquía,
transformaciones, unidades y materiales en `formats.usd.save_usdz`; no se escribe
otro exportador. USDZ es presentación, sin prometer semántica ni identificadores
IFC de extremo a extremo. El archivo anterior permanece intacto si falla la salida.

Las capacidades de metrado, selección por GlobalId y USD ya estaban en 0.6.4.1:
R50 las integra en nuestro flujo y las verifica en 0.6.4.2. No se atribuye al
parche nuevo una aceleración de nuestro plugin que no se haya medido.

## Resolución del estudio previo

| Hallazgo del estudio | Tratamiento en R50 |
|---|---|
| CI fijada a 0.6.4.1 | Objetivo 0.6.4.2 y prueba de coherencia con VERSION_ENSAYADA |
| Guarda de R48 que rechaza 0.6.4.2 | Usa VERSION_ENSAYADA; conserva todas las comprobaciones del modelo |
| Aviso con referencias antiguas | Identifica la publicación comprobada y mantiene las reservas reales |
| Capas de IfcWall rechazadas por el escritor | Protección conservada; el diagnóstico muestra el motivo |
| NetArea de recubrimientos distinto | Valores del contrato y del nativo visibles por separado; no se sobrescriben |
| Relación recubrimiento–pilar ausente | Reserva documentada con el caso previo; no se anuncia resuelta |
| Otras clases/relaciones IFC pendientes | Se mantienen las limitaciones y la condición experimental |

`ESTUDIO_PREVIO_INGETRAZO_0642.md` es el estudio anterior a estas correcciones;
se conserva como referencia y con sus evidencias. Esta tabla describe el estado
posterior, para no confundir sus tareas pendientes con lo ya implementado.

## Qué garantiza la comparación

- Vincula cada fila con el GlobalId nativo y la referencia de origen. No identifica
  objetos por nombre o coordenadas. Las copias conservan GlobalIds distintos.
- Distingue coincidencia, diferencia, cantidad nativa ausente, unidad distinta,
  referencia inválida, magnitud desconocida y objeto de origen ausente.
- Las unidades de cantidades conocidas se declaran expresamente. No se deducen
  por sufijos ni se equiparan cantidades brutas y netas para forzar coincidencias.
- Publica el margen utilizado. No redondea para decidir igualdad. El volumen
  contempla la resolución float32 de la representación cuando hace falta.
- Informa de varias instancias, propuestas pendientes, clases diferentes y capas
  rechazadas. **El CSV conserva también esos avisos**, incluso con cantidades iguales.
- Reutiliza la selección nativa por GlobalId y no enciende ni desbloquea capas.
- Es una consulta: no crea comandos ni modifica las referencias, la geometría o
  los materiales. Seleccionar cambia el estado de vista, como una selección normal.

Se comprueba con el escritor IFC real que los valores nativos de las filas
corresponden a las cantidades del archivo y sus GlobalIds. Esto no equivale a
certificar las cantidades o relaciones que ese escritor todavía no resuelve.

## Límite descubierto durante la integración USDZ

Con IngeTrazo 0.6.4.2, un grupo visible que contiene un cubo oculto puede exportar
ese cubo a USDZ. El escritor filtra raíces, pero no todos los descendientes.
El caso mínimo incluye un cubo, un contenedor, un IGZ y el USDZ producido por el
escritor oficial. R50 rechaza esa combinación **antes de crear la salida**: no
aplana ni recompone una copia de la escena para disimularla.

La incidencia figura con **identificador pendiente**. No se ha comunicado ni
se ha modificado el anfitrión. La guarda debe revisarse cuando el escritor cambie;
no se añade una tabla de compatibilidad de versiones para resolverlo.

## Integración y reservas

La versión interna sigue siendo la base 1.48.47-dev; el ZIP se identifica como
propuesta R50. La serie parte del ZIP aportado, instantánea local `22e079d`.
Claude decide la numeración y el rebase si main ha avanzado. R49 no se incluye:
los cambios de mobiliario y puertas de esa entrega no se vuelven a aplicar aquí.

Los datos del modelo se conservan al cambiar perfil. La nueva ficha y la salida
USDZ se ofrecen al incluir Modelo BIM; `PUBLICADOS` sigue siendo solo Planos 2D.
No se añaden campos térmicos al flujo publicado ni se modifica el contrato para
aprovechar una función que no necesita cambiarlo.

**Batería final: 3077 pruebas correctas, 4 omitidas y 0 fallos.** La validación
y sus límites constan en `PRUEBAS_R50.md`. Se ensayan las
fuentes oficiales en Linux y una ventana real con Qt xcb y OpenGL. La CI queda
preparada para Ubuntu y Windows; no se presenta como ejecutada remotamente desde
este entorno. IFC continúa siendo experimental.
