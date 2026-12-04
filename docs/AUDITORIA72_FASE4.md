# Auditoría v1.48.72 — fase 4: transacciones, entrada y avisos

Base exacta: **v1.48.76-dev**, `3edebfacbd2ed34ccc6892d5d362a657a84c59fd`.
Entrega: **v1.48.77-dev**. Fecha: 04-12-2026.

Se cierran los puntos 008, 005, 006 y la parte de 007 relativa a la entrada CAD
que quedaron dentro de la fase 4 del plan aceptado. Las fases 1, 2, 3 y 5 ya
están integradas. El resto de la fase 6 sigue pendiente; esta entrega no lo incorpora.

## Correcciones

- **Tab y Mayús+Tab.** Si `on_tab` devuelve `False`, el filtro cede el evento a
  Qt y conserva el texto escrito. No anuncia un cambio ni regenera una vista
  previa. Si devuelve `True`, consume el texto como antes. Ante una excepción,
  conserva el texto y muestra el error. La prueba antigua que simulaba un
  consumo sin devolver nada declara ahora `True`; sus comprobaciones se conservan.
- **Capas de contorno.** La regeneración guarda un diario de las capas que
  realmente crea, mediante `NewLayerCommand` y `DeleteLayerCommand`, APIs públicas
  del editor. Deshacer las retira después de restaurar las entidades; Rehacer
  vuelve a enlazar los mismos objetos y handles. No retira ni altera las capas
  preexistentes. Se comprueban tres ciclos, cuatro categorías y un fallo posterior.
- **EDITARARQ.** El control de la edición del muro cubre también la lectura de
  la ficha y la construcción de la orden. Los valores rechazados informan una
  vez y no crean un paso de historial. Se elimina una rama de apertura de ficha
  de carpintería que era inalcanzable, pues esa categoría ya se atendía antes.
- **Armarios en IngeTrazo.** La propuesta pendiente marca el frente y, en los
  modos adosado y frente en partición, también `id-cuerpo`, incluso al proponer pasar a nicho. La geometría no se
  sustituye mientras el cambio requiera resolver la planta en IngeCAD. Se
  conservan las propiedades IFC, los datos de terceros, el identificador y los
  grupos sin metadatos. Deshacer/Rehacer e IGZ conservan el estado de toda la familia.
- **Exportar cambios.** El botón consulta `estado_editable`, el mismo criterio
  que el menú. Con un único modelo editable puede exportarse sin seleccionar
  un elemento. Con varios hay que designar el modelo; sin modelos no se ofrece.
  Aplicar y Guardar tipo siguen requiriendo un elemento editable.
- **Importar desde el menú.** El éxito devuelve `True`; cancelar devuelve
  `False` sin aviso; un error muestra un único aviso, registra la excepción con
  su traza técnica y devuelve `False` sin relanzarla al bucle Qt. La apertura
  programática sigue propagando los errores al llamante. La escena previa y
  sus propuestas pendientes se conservan.
- **Cubiertas y pluviales.** La lectura CAD inicial y la aceptación Qt atienden
  los errores de datos con el registro común `incidencias_ejecucion`. No abren
  una ficha sobre un contorno rechazado. La edición y el resumen de pluviales
  se preparan antes de aplicar la transacción: un fallo del resumen no deja un
  cambio ya confirmado. Una pendiente no tabulada repite su campo textual,
  conservando las demás respuestas, para poder corregirla sin empezar de nuevo.

No se copian las fichas ni los validadores: se siguen usando `edit_wall`,
`apply_architectural_change`, `PreguntasTexto`, `HS.columna_pendiente`,
`CAD.leer`, `CAD.editar`, `estado_editable` y el modelo compartido de propuestas.
No se sustituye ninguna factoría interna del anfitrión ni se modifica IngeCAD o IngeTrazo.

## Evidencia y límites

Los **52 casos nuevos** se ejecutan sobre la base exacta y la corrección:
**31 fallan antes y pasan después; 21 son controles que ya pasaban**. No hay
omisiones ni errores de preparación en esta reproducción definitiva. Las
pruebas de valores rechazados inducidos se distinguen de la prueba de un
contorno DXF realmente alterado. Los ensayos intermedios con problemas de
preparación no se presentan como defectos del producto.

Se usan los anfitriones reales, aislando sus núcleos en procesos diferentes:
IngeCAD **0.8.0** e IngeTrazo **0.6.4.2**. La batería completa se ejecuta con
perfil Térmico; el recorrido visible del editor, con Planos 2D. El modelador
comprueba también el selector de archivo y el aviso reales. Se incluyen capturas,
DXF e IGZ sintéticos. La entrega identifica el commit congelado de la batería,
los resultados exactos, la reaplicación de parches y los SHA-256 de los cuatro
artefactos. La referencia anterior es la batería verde documentada de fase 5;
no se presenta como una nueva repetición completa de la base.

Ruff se compara con la misma invocación: **1958 → 1958 avisos**, ninguno nuevo.
La prueba de capas conserva los handles creados durante Rehacer; no supone que
una capa preexistente pertenezca al comando. Los avisos técnicos de los fallos
inducidos son esperados y se conservan en las evidencias.

Esta fase no cambia las superficies de recintos, que se siguen midiendo por
las caras interiores; tampoco añade funciones geométricas, migraciones ni
compatibilidad con versiones anteriores. Solo Planos 2D es el perfil publicado.
IFC sigue experimental. No se usan planos privados ni bibliotecas SketchUp.
