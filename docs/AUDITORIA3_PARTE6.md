# Auditoría 3 — Parte 6: mobiliario, anclajes y módulos

Base: v1.48.69-dev, `7416b56f5ec82f6ac81df8e6cb52a9c419271382`.
Se conservan las partes 1–5. No se modifican IngeCAD ni IngeTrazo.

## 001 — Una definición de termo

Se conserva la geometría que ya se ejecutaba: dos óvalos facetados (16 y 8
vértices) y dos conexiones, sin caja exterior. Se retira el segundo elif termo,
inalcanzable después del retorno de la primera rama. No se atribuye a este
cambio una mejora visual inexistente: la regresión comprueba la ausencia de esa
rama duplicada y los cuatro trazos canónicos. No se aumenta el peso del símbolo.

## 002 — Sillas orientadas desde su marco físico

Cada asiento lleva sus vértices ordenados de frente a fondo. El respaldo y el
soporte inferior se construyen en ese marco, sin usar la caja X/Y que lo
rodea. Los laterales de la mesa rectangular miran hacia fuera y las cabeceras
siguen su lado; en mesas redondas y ovaladas la dirección es radial desde el
centro. Los asientos de una mesa ovalada se construyen como rectángulos en
metros, antes de normalizar la planta: no se deforman con la elipse.

Se conserva el soporte inferior simplificado de cada silla y el número de
piezas físicas. Son modelos arquitectónicos ligeros, no de fabricación.
La planta permanece por debajo del presupuesto de 80 vértices. Se invalida la
caché anterior de miniaturas para que muestre los respaldos corregidos.

Las pruebas comprueban 4, 6 y 10 sillas en las tres mesas, orientación de
respaldo y soporte, volumen analítico, volumen de las caras y suma de piezas.
Incluyen planta, contrato, identidad, nivel, órdenes nativas y reapertura DXF.
La instantánea R51 permanece sellada; su prueba declara expresamente estas
tres correcciones como excepciones nuevas y sigue exigiendo cambios de sus
huellas geométricas y ausencia de cambios en los otros tipos.

## 003 — Cuatro esquinas y un único anclaje por defecto

Se conservan **cuatro esquinas de inserción en el suelo**, no se implementan
nueve anclajes. La preferida sigue siendo **posterior izquierda**, identificada
internamente como superior_izquierda. Lo pide el propietario en esta conversación
y ya es la preferida de la definición, la ficha y las pruebas R49. Por eso se
conserva esa elección frente a la sugerencia alternativa del encargo.

ANCLAJE_PREDETERMINADO es la única fuente del valor por defecto de definición,
validación y ficha. Un registro con anclaje explícito conserva su elección.
La ayuda describe las cuatro esquinas y obtiene el número de piezas del
catálogo, en lugar de anunciar nueve anclajes o 91 piezas. El catálogo actual
tiene 138 entradas, de las que 127 son físicas y 11 son ayudas solo 2D.

## 004 — Capacidad de módulos compartida

La ficha, el validador y la línea consultan limites_modulos. Los tipos con
frente se derivan de muebles_frentes.TIPOS y comparten su máximo de 12. Las
capacidades restantes se declaran una vez: librería y estantería, 24;
mesa de ordenadores y rack de bobinas, 4. La validación juvenil delega en la
misma función y el control se actualiza al cambiar de tipo.

Se habilita el control también para armarios exentos, aparadores y los demás
tipos con frente. No permite seleccionar 13–24 módulos cuando el catálogo
admite 12. Los valores predeterminados usan el cálculo de cantidad del propio
frente. La línea informa cuando una pieza carece de módulos físicos editables;
no añade un parámetro que no tenga efecto. No se purgan datos guardados al
cambiar lo que ofrece la ficha.

## Incidencia adicional — Marco de INSERT tras simetría y Deshacer

Al probar la conservación del contrato se reprodujo un defecto anterior:
Deshacer restauraba los datos del mueble, pero el marco transformado podía
seguir reflejado y alterar lo leído para exportar. No se debilita la prueba ni
se modifica el anfitrión. Se amplía el testigo geométrico del plugin para
INSERT con su origen y dos ejes, obtenidos mediante la API pública matrix44.
Así se reconoce el bloque restaurado, incluso si una simetría real conserva
su punto de inserción. Un testigo XY no descarta movimientos reales en Z.

Hay una prueba roja del contrato tras simetría/Deshacer y otras dos de paridad
para simetría sobre el propio anclaje y desplazamiento vertical. Se comprueban
tres ciclos de Deshacer/Rehacer y se conserva la identidad. No se añade una
migración para dibujos anteriores.

## Verificación y límites

49 casos nuevos: 43 regresiones fallan sobre la base y 6 casos de paridad ya
pasan en ella. Todos deben pasar en la propuesta. Se compara la batería
completa con los anfitriones actuales y ARQ_PERFIL=termico. Se divide en
16 lotes para limitar las copias temporales y evitar el agotamiento de disco
observado en partes anteriores. Los resultados exactos y capturas se adjuntan.

Siguen pendientes la Parte 7 (refactor transversal), el recorrido completo hasta
PDF y el recálculo de recintos al mover ayudas de partición virtual en IngeTrazo.
