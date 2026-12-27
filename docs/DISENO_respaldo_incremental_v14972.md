# Respaldo de creación e ida y vuelta

## Decisión de esta entrega

Se conserva `RespaldoCreacion`. La interfaz de las fábricas no declara qué tablas o recursos anteriores puede modificar. La prueba `test_fabrica_fallida_puede_tocar_tablas_anteriores_sin_declararlas` cambia una capa anterior y el estilo Standard, crea una capa, un bloque y un INSERT, y falla antes de devolver una entidad. El respaldo actual restituye atributos, entidades, tablas y bloques sin añadir un paso al historial. Un respaldo que solo guardase recursos nuevos no podría hacerlo.

Las pruebas de caracterización también recorren MURO, CARPINTERIA, RECINTO, BLOQUE y CAPASARQ con un único Deshacer/Rehacer, y la batería de atomicidad inyecta fallos después de crear entidades. La evidencia está en `evidencias_v14972/respaldo_clon.log`.

## Diseño incremental propuesto

Cada orden tendría que declarar antes de ejecutarse sus entidades y entradas de tabla modificables, los bloques que puede reemplazar y las familias de recursos que puede crear. Una transacción capturaría los valores anteriores solo de los recursos declarados y llevaría un diario de altas; la fábrica no podría editar otro recurso sin pasar por esa transacción. Las órdenes que no declaren su ámbito conservarían el respaldo completo. No basta con inferir el ámbito a partir del tipo de elemento que se crea.

Ese contrato requiere adaptar las fábricas y probar su cumplimiento. Reducir hoy la copia sin ese contrato sacrificaría la recuperación atómica. No se hace en esta entrega.

## Clon de validación

La prueba de ida y vuelta guarda referencias débiles al documento clonado, su dibujo y todas sus entidades, aplica modificaciones de muro, carpintería y catálogo y recorre Deshacer/Rehacer. Después de recolectar los ciclos, todas las referencias al clon han desaparecido. Las entidades de los comandos pertenecen al dibujo vivo. No hay evidencia que justifique cambiar el método de validación.

El coste de ambas operaciones en el edificio sintético de seis plantas se mide con `scripts/medir_respaldo_clon.py`; los tiempos con seguimiento de memoria y los picos de asignaciones Python adicionales se guardan en `evidencias_v14972/coste_respaldo_clon.json`. No deben compararse directamente con tiempos del banco sin ese seguimiento.
