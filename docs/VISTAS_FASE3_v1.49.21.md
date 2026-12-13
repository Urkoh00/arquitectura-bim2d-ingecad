# Vistas, fase 3 — v1.49.21-dev

Base: v1.49.20-dev, `e0ba3319fc4dfb15d961fed9bd042f0a3e00b4a4`.
Fecha: 13-12-2026. Entrega de desarrollo para revisión e integración.

## Resultado

Las piezas de alzados y secciones conservan `projected_ids` (elementos del
contrato) y `source_ids` (fuentes canónicas editables). Se resuelven identidades
únicas y relaciones declaradas: anfitrión de un recubrimiento, propietario del cuerpo de armario o recinto de un
falso techo. No se asigna un propietario por el prefijo del nombre o del UUID.

El proyector mantiene la geometría de las líneas unificadas y conserva todos
los identificadores de los tramos que une. Con un propietario mantiene el
identificador simple; con varios devuelve una tupla ordenada. La representación
pasa a 5 y una vista anterior se diagnostica pendiente de Actualizar.

Doble clic y PROPIEDADESARQ sobre una pieza abren la ficha de su fuente.
La paleta de una selección concreta reutiliza los campos de planta.
Guías y títulos siguen editando la vista, y en perspectiva se conserva la
edición de cámara. Una línea compartida exige elegir explícitamente la fuente;
se muestran nombre, planta, posición real e identidad para distinguir muros
que aún no tienen nombre. Cancelar no escribe nada.

La edición textual reutiliza `PropiedadesTexto`, sus campos y los mismos
validadores. Una elección numérica resuelve la ambigüedad sin abrir ventanas;
Intro cancela. Los campos de escalera se comparten con -ESCALERAARQ.
Las opciones específicas de cubiertas siguen en -CUBEDIT; no se interpreta
un punto del alzado como coordenada de planta.

## Coherencia e historial

Un contexto de edición envuelve la orden existente y una regeneración diferida
de la vista utilizada en `SafeArchitecturalCommand`. La proyección se prepara
después de que cambie la fuente y se regenere la planta. No duplica la lógica
de puertas, muros, mobiliario ni el modelo geométrico.

Se mantiene la identidad, inserción y anotación independiente. Un fallo al
proyectar revierte también la fuente; Deshacer y Rehacer recorren la misma
transacción. Las otras vistas quedan diagnosticadas desactualizadas cuando
les afecta el cambio. Las fichas antiguas no sobrescriben fuentes que hayan
cambiado entretanto. Tras regenerar se selecciona una pieza inequívoca nueva,
no una entidad eliminada ni una línea compartida con otro propietario.

Las vistas desactualizadas, fuentes ausentes o duplicadas y capas bloqueadas
rechazan la edición. Las piezas derivadas no ofrecen agarres de deformación
2D: esa operación no define de forma única un cambio 3D. No se modifican los
anfitriones ni sus preferencias de selección de grupos.

## Verificación

Las dos pruebas iniciales fallan en la base: se pierde un propietario al unir
segmentos y las líneas no guardan referencias a la puerta original. Las pruebas
nuevas cubren elección, edición por paleta y texto, paridad de ficha, reversión
por fallo, persistencia, bloqueo, fuente ausente y ficha antigua.

Caso analítico de recinto: ejes de 6 × 4 m y muros de 0,30 m centrados dan
**5,70 × 3,70 = 21,09 m²**. Al cambiar desde el alzado el espesor del muro sur
a 0,40 m, su cara interior entra 0,05 m y el área queda en
**5,70 × 3,65 = 20,805 m²**. Un Deshacer recupera 21,09 m². No se usan ejes
ni el ancho aparente de la proyección para medir el recinto.

El recorrido nativo usa IngeCAD en una pantalla X11 virtual con OpenGL válido,
perfil Planos 2D y una casa sintética. Un doble clic real abre la ficha de la
puerta original, la edita y actualiza el alzado. Después la edita también desde
el control nativo de la paleta. Comprueba identidad, notas, un Deshacer/Rehacer
por acción y reapertura de DXF sin errores. Las capturas y resultados se incluyen
en las evidencias. La batería usa ARQ_PERFIL=termico.

Resultado final: **4.976 correctas, 6 omitidas y 0 fallos**, en 52 lotes.
El conjunto enfocado final pasa 36 casos, ya incluidos en la batería general.
Las seis omisiones requieren catálogos/IFC externos, el contrato limpio del
productor, la propuesta R48B en una copia de IngeTrazo o un DXF externo; no
ocultan fallos de estas vistas. Los nombres se conservan en los XML de prueba.

El resolvedor general sigue devolviendo la vista para las órdenes que reciben
puntos. Solo propiedades, doble clic y paleta solicitan expresamente la fuente.
Esto evita que una orden de estirar o pivotar use coordenadas de alzado como
si fueran de planta. Hay una regresión específica para esta separación.

## Límites

Los datos se editan por sus fichas y paleta; no se invierte una proyección para
deducir profundidad o una posición 3D a partir de un arrastre 2D. La selección
de un grupo completo conserva las propiedades de la vista. Los campos
geométricos nativos siguen siendo campos del trazo CAD, no del elemento BIM;
Actualizar reconstruye ese trazo desde el modelo. Las piezas sin fuente
editable declarada muestran aviso y no se reasignan por parecido.

Continúan los alzados interiores de recinto, el gestor de vistas y la revisión
de documentación/PDF. Los manuales completos Word, PDF y Markdown se consolidan
en la última fase.
