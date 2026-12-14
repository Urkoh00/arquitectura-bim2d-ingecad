# Propuesta para revisión — cancelación de un agarre de plugin

**Identificador pendiente. No enviada ni aplicada al anfitrión.**

Contexto: plugin de arquitectura para IngeCAD que exporta el modelo BIM a
IngeTrazo. Una guía de alzado/sección no es una polilínea libre: su arrastre
puede definir una profundidad negativa o perder el propietario antes del drop.
El plugin debe poder rechazar el gesto conservando el modelo y el historial.

## Antecedentes comprobados

La API pública 0.8 (`docs/plugins.md`, «Grips of its own») establece:
`drop(ctx, entity, index, role, point)` devuelve una orden propia; None mantiene
la edición nativa. `History.execute` registra la orden después de ejecutar do,
aunque esta no haya modificado nada. El controlador restaura la captura antes
de ejecutar la orden devuelta. No existe una respuesta pública distinta para
«cancelar y no registrar». No se ha encontrado un requisito que autorice al
plugin a alterar las pilas internas.

En v1.49.24, `CambioAgarreVista` contiene el error antes de alterar el modelo,
pero añade un paso vacío y elimina el Rehacer que estuviera disponible. Se ha
reproducido con una operación válida deshecha antes del arrastre rechazado;
solo se consultan las propiedades públicas `depth` y `can_redo`.
Devolver None no es la solución porque cambia de rama
al agarre CAD. Tampoco es correcto programar un Deshacer adicional ni borrar
manualmente una entrada del historial.

## Diseño propuesto

Añadir una respuesta de cancelación pública, distinta de None y de Command.
Nombre provisional: `GRIP_CANCELLED`. Cuando la recibe, el controlador debe:

1. Restaurar el estado capturado por el gesto, incluidos todos sus participantes.
2. Retirar el dibujo provisional y recuperar sus representaciones/selección.
3. No ejecutar ni registrar una orden; no alterar la pila de Rehacer.
4. Permitir que el plugin explique el rechazo con el contexto público.

Después de integrar esa API en la versión vigente, el plugin prepararía y
validaría la orden antes de devolverla; devolvería la cancelación si no puede
representar el cambio. No se propone mantener una ruta paralela para versiones
anteriores ni probar anfitriones viejos.

## Aceptación propuesta

- Drop válido: un Deshacer y Rehacer conservan UUID, guía y dibujo.
- Profundidad negativa, ancla borrada o duplicada y capa bloqueada: captura
  restaurada, cero cambios de modelo, cero pasos nuevos y mensaje local.
- Cancelar después de Deshacer no elimina el Rehacer que ya existía.
- Los otros agarres que comparten posición recuperan también su estado.
- None conserva su significado documentado para los plugins existentes.

La entrega adjunta una reproducción sobre el anfitrión real; no un parche que
pretenda resolverlo sin soporte de su API. Si se autoriza una aportación de código,
se preparará en inglés, PEP 8, ≤100 columnas y con pruebas que fallen sin el cambio,
para revisión de Claude. No se ha usado ninguna biblioteca de SketchUp.
