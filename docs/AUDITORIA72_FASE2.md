# Auditoría v1.48.72 — Fase 2: ficha y geometría de carpintería

Fecha: 04-12-2026. Base: v1.48.73-dev, `3d9bbf2`.
Alcance: incidencias 001 y 003. Las fases 5 y 6 quedan pendientes por indicación
expresa del propietario. Tampoco se incorporan aquí las fases 3 y 4.

## Tapajuntas que se pueden construir

Puertas y ventanas comparten el mismo criterio. Hasta el límite de espesor
configurado, el cerco abarca la banda disponible y se construyen dos caras.
Por encima se construye una sola, enrasada; un cerco centrado se ajusta a la
cara interior, como en la regla anterior de puertas. El retranqueo positivo
con molduras se rechaza: no se generan piezas separadas del cerco.

El proyectista decide `tapajuntas_umbral`, en metros, por ejemplar o por tipo
de catálogo. El valor inicial es 0,20 m; puede cambiarlo, por ejemplo, a 0,35 m
para construir dos caras en un muro de 0,30 m. No es un valor normativo.
Se guarda en el DXF, viaja con los parámetros de ida y vuelta y participa en
la definición del tipo de memoria. Editarlo conserva la identidad y tiene
Deshacer/Rehacer. No se cambia automáticamente el perfil ni el modelo por perfil.

Las fichas Qt y de texto ofrecen **Automáticas según cerco y espesor** o
**Sin tapajuntas**. El campo conservado `tapajuntas_caras=ambas` expresa esa regla
automática histórica: ya no se rotula como una elección independiente que luego
no se cumple. La ficha muestra las caras que realmente se construyen. Los
valores anteriores `interior` y `exterior` mantienen el criterio automático
existente del generador; al editar en la ficha se ofrece expresamente ese modo.

La planta de ventanas y puertas correderas incluye ahora los montantes que
ya estaban en sus piezas. No se dibuja otra geometría aproximada: se usan las
cajas del mismo generador que alimenta memoria, alzados, sólidos y cantidades.
En muros curvos se conserva la carpintería plana sobre su cuerda. Los tapajuntas
curvos siguen sin soporte y se rechazan con el aviso existente.

## Ficha válida y diagnóstico visible

`trim` tiene orden, color y nombre en la previsualización. Un papel desconocido
produce un diagnóstico explícito; no se oculta asignándole un orden arbitrario.
La actualización y la aceptación comprueban las mismas piezas. Una combinación
inválida explica el motivo, deshabilita Aceptar y deja la comprobación térmica
pendiente cuando se ofrece ese perfil. El usuario puede corregir el campo sin
cerrar la ficha y sin que escape una excepción a Qt.

Elegir un catálogo carga ancho, espesor, caras automáticas y límite de espesor
de las molduras tanto en Qt como en las variantes con guion. Un tipo sin esos
campos recupera sus valores iniciales, sin heredar las molduras de la selección
anterior. Solo se completan esos parámetros: un tipo de catálogo no se trata
como un hueco ya colocado que necesite ancho u otras medidas de emplazamiento.

## Comprobaciones y entrega

Las regresiones cubren ventanas en muros de 15/20/30 cm, ambos lados y manos,
muros rectos y curvos, límites elegidos, retranqueos inválidos, dibujo Qt,
recuperación del error, papel desconocido, catálogo con y sin molduras, paridad
de fichas y texto, DXF, contrato, volumen como suma de piezas y Deshacer/Rehacer.
El recorrido automático visible usa IngeCAD real y entrega cuatro capturas.

Solo se prueban IngeCAD 0.8.0 e IngeTrazo 0.6.4.2. No se modifican sus fuentes,
no se usan planos privados ni bibliotecas SketchUp. La entrega incluye informe,
parches, evidencias, SHA256SUMS y los cuatro archivos habituales de la versión.
