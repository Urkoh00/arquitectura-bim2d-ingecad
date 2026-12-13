# Vistas, fase 2 — v1.49.20-dev

Base: v1.49.19-dev, `867b35328b0a7900f1bc07dc454dc71c90ccfad6`.
Fecha: 13-12-2026. Entrega de desarrollo para revisión e integración.

## Resultado

Una perspectiva existente se edita sin crear otra ni perder notas, identidad
o colocación. La ficha de doble clic ofrece los datos completos de cámara y
una previsualización navegable. Paleta y `-PROPIEDADESARQ` cambian los mismos
datos mediante `vistas_edicion` y `perspectiva_edicion`.

El observador, objetivo, alturas relativas a la planta, campo visual, tamaño
del dibujo y recortes tienen una definición canónica. El perfil no modifica
el modelo. La planta activa no sustituye la referencia guardada de cámara.

La previsualización lee las caras una vez al abrir. Teclado W/S/A/D, flechas,
rueda y arrastre cambian valores provisionales. No ejecutan órdenes de dibujo,
no escriben XDATA ni reconstruyen el contrato al mover el ratón. Aplicar
regenera la misma vista con un único Deshacer; Cancelar conserva lo guardado.

Se muestran aristas en la navegación para evitar calcular líneas ocultas con
cada gesto. El dibujo definitivo mantiene el proyector con ocultación existente.
No se introducen texturas ni funciones fotorrealistas. No hay detección de
colisiones: es navegación libre, no una simulación de paso entre obstáculos.

La guía en planta tiene tres agarres: observador, objetivo y traslado conjunto.
Usa la capa auxiliar no imprimible y un grupo independiente del dibujo.
El borrado, las capas bloqueadas, las transformaciones nativas y las identidades
duplicadas usan las guardas de la fase anterior. Un espejo se interpreta en WCS.
La representación pasa a 4 y una representación anterior se diagnostica pendiente
de Actualizar, sin escribir el modelo ni mantener una migración de archivos.

## Rendimiento de la previsualización

La medición inicial detectó vértices y aristas repetidos entre caras. Se prepara
una escena de aristas físicas una sola vez, soldando vértices con la tolerancia
del plugin. Cada pose transforma cada vértice una vez y comparte las distancias
a los seis planos de recorte. No usa redondeo ni modifica las caras del modelo.
El recorte de segmentos se hace antes de la división perspectiva; no dibuja
como aristas del edificio los bordes artificiales de las caras recortadas.

Caso sintético de 500 cajas / 3.000 caras: mediana del cálculo previo **205 ms**
y mediana con la escena preparada **52 ms**, en siete repeticiones por variante.
Son tiempos del cálculo de trazos en este entorno, no una garantía de FPS ni
una medida del pintado total. Las mediciones por tamaño se incluyen en evidencias.
La preparación se paga una vez al abrir; el dibujo definitivo conserva su motor.

## Verificación

La prueba inicial falla sobre la base: la operación de edición rechaza los
campos de cámara. Las pruebas nuevas comprueban edición, entradas inválidas,
recortes, ángulos, unidades, guías, espejo, recorrido sin escritura, cancelación,
Aplicar con Deshacer/Rehacer y paridad entre ficha, paleta y texto.

La ficha se ensaya en los tres perfiles. La variante textual no abre diálogos
ni selectores de archivo. El recorrido sigue funcionando con `exchange.build`
sustituido por una función que falla, después de abrir la ficha: confirma que
no reconstruye el modelo en cada gesto.

`tests/ventana_v14920_camara.py` recorre una ventana nativa de IngeCAD en una
pantalla X11 virtual con OpenGL válido y perfil Planos 2D. Designa la guía con
clic real, comprueba los tres agarres, mueve el observador, navega por teclado,
cancela y vuelve a aplicar. Comprueba el historial, el modelo sin cambios y
la reapertura DXF. Las capturas usan únicamente una casa sintética propia.

El resumen de batería completa, omisiones, cargas aisladas y evidencias se
incluye en esta entrega. Solo se ensayan IngeCAD 0.8.0 e IngeTrazo 0.6.5.1.

Resultado final: **4.958 correctas, 6 omitidas y 0 fallos**, en 52 lotes.
Se añaden 27 pruebas de cámara. El conjunto enfocado de cámaras y guías pasa
62 casos; ya están incluidos en el total, no se suman por segunda vez.
Las cargas del instalable aislado en ambos anfitriones también pasan.

Omisiones expresas de la batería:

- `test_catalogo_real_instalado`: sin catálogo instalado (ARQ_BDC_PRUEBA).
- `test_ifc_reales_del_catalogo`: sin IFC reales del catálogo (ARQ_CEC_PRUEBA).
- `test_contrato_externo_limpio_por_la_cadena_oficial`: Pendiente JSON limpio del productor: ARQ_PLANTAGEN_V18.
- `test_contrato_actual_hasta_ifc_multicapa_con_propuesta_aislada`: Requiere copia aislada de IngeTrazo con la propuesta R48B aplicada.
- `test_forjados_reales_reproducen_la_u_declarada`: sin IFC del IVE ni BDCatalogo reales.
- `test_dibujo_de_prueba`: sin ARQ_VISTAS_DXF.

## Fases siguientes

Editar un elemento del modelo desde un alzado requiere resolver las fuentes
geométricas y las ambigüedades. Continúan después los alzados de recinto, el
gestor de vistas y el recorrido de documentación. Los manuales completos en
Word, PDF y Markdown se consolidarán en la última fase.
