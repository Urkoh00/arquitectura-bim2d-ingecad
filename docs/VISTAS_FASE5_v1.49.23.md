# Vistas, fase 5 — v1.49.23-dev

Base: v1.49.22-dev, `4d58436ff908ebc39a3c01030dea61279222da3c`.
Fecha: 14-12-2026. Cierre de las cinco fases del plan de manejo y vistas.

## Resultado

La vista comprueba tanto su entrada del modelo como su trazado de papel. Una
línea, contorno, relleno o título generado que se haya desplazado, borrado o
alterado deja la vista obsoleta. ARQVALIDAR, gestor y edición desde vistas usan
el mismo diagnóstico. Actualizar reconstruye las piezas desde el modelo;
las notas independientes se conservan. Una proyección alterada no sirve para
editar su fuente hasta reconstruirla.

Mover el grupo completo de papel conserva su validez y no mueve la guía en
planta. Cambiar color no cambia geometría. La forma se compara por TOLERANCIA,
con coordenadas relativas al ancla y sin cuantizar con round(). Los manejadores
esperados permiten detectar piezas añadidas o ausentes. El índice compartido
evita releer todos los metadatos por cada vista del gestor.

La comprobación distingue los atributos que intervienen en el dibujo: MOVE
puede añadir align_point a TEXT sin justificar; no se interpreta ese atributo
inactivo como una alteración. Cuando hay justificación sí se comprueba.
Los datos se guardan en DXF y acompañan al historial. La representación pasa
a 7 y se reconstruye con Actualizar, sin preparar migraciones.

## Recorrido nativo hasta PDF

Casa sintética de dos plantas, cuatro recintos, muros, pilares, carpinterías,
mobiliario, forjados, cubierta, memoria y siete vistas derivadas. Se abre en la
ventana real de IngeCAD sobre X11 virtual/OpenGL, perfil Planos 2D. La edición
conserva identidad y Deshacer/Rehacer. Antes de imprimir se actualizan las vistas
pendientes, como indica el manual. La visibilidad por capas prepara las plantas.

Se utiliza PrintDialog y el selector de archivos reales del anfitrión, sin
sustituir el guardado ni usar otro exportador de la geometría del edificio.

| Salida | Papel | Escala / control |
| --- | --- | --- |
| Planta baja y primera | A3 horizontal | 1:50 |
| Sección y alzado | A3 horizontal | 1:100 |
| Memoria de carpintería | A3 horizontal | Ajustar |
| Cuatro alzados interiores | A3 horizontal | 1:100 |
| Perspectiva geométrica | A3 horizontal | Ajustar; sin escala métrica |
| Figura solo en ARQ-VISTA-GUIAS | A3 horizontal | **0 muestras con tinta** |
| La misma figura en capa imprimible | A3 horizontal | **320 muestras con tinta** |

Los ocho PDF se reabren con QtPdf y se comprueba su papel, página y contenido.
El control negativo demuestra que las guías auxiliares no se imprimen; el
positivo descarta que la hoja en blanco proceda de una impresión averiada.
Se conservan capturas, el dibujo final y RESULTADO_PDF.json. No se usan planos
del propietario. La prueba no acredita un binario Windows o macOS.

## Manuales completos

El libro se organiza por tareas, desde instalación y primer proyecto hasta
edición, recintos, mobiliario, cubiertas, vistas, cámara, diagnóstico e impresión.
Incluye las 133 órdenes del inventario generado y los tres modos actuales.
Se retiran las referencias obsoletas de versiones anteriores del anfitrión,
la escalera ausente, clases de mobiliario no admitidas y propuestas históricas
mezcladas con las órdenes actuales. El manual anterior se conserva aparte.

Word, PDF y Markdown proceden del mismo docs/MANUAL.md, con nueve figuras.
El PDF tiene **52 páginas A4**, índice con enlaces y numeración; su lectura
textual no produce avisos de sintaxis. El ZIP de recursos permite abrir el
Markdown con sus figuras sin conexión. El constructor reproducible está en
scripts/construir_manuales.py; sus herramientas no son dependencias del plugin.

El PDF del libro se construye desde HTML autocontenido. Los PDF de planos se
obtienen exclusivamente de la impresión nativa de IngeCAD. Se verifica cada
salida por separado; no se da por buena una por el resultado de la otra.

## Verificación

**5.016 correctas, 6 omitidas y 0 fallos**, con casos únicos consolidados de
53 lotes y la repetición de la comprobación documental afectada. El rechazo
inicial era la etiqueta de versión del manual; se conserva su XML y el de la
repetición corregida. Los ocho casos nuevos cubren alteración/borrado,
traslado conjunto, color, contorno, relleno, texto, reapertura y rechazo de
edición de fuente desde una representación alterada. Dos de ellos fallan
en la base y pasan con el cambio.

Las omisiones requieren los catálogos/IFC externos, el contrato limpio del
productor, R48B en una copia de IngeTrazo o un DXF de prueba externo. Sus
nombres y motivos se mantienen en los XML. No se suman dos veces los casos
de las ejecuciones enfocadas ni el recorrido nativo.

La carga aislada del instalable se comprueba en IngeCAD 0.8.0 e IngeTrazo 0.6.5.1.
El núcleo de polígonos y las validaciones del modelo conservan sus pruebas;
los recintos continúan midiéndose por caras interiores de muros y particiones.

## Entrega y límites

Las cinco fases quedan depositadas por versión en la rama de entregas. La
última contiene cuatro archivos habituales, manual PDF y MD, recursos, informe,
plan, evidencias, parches contra la base y SHA256SUMS. Las fuentes se publican
en su rama de integración; no se sustituye main ni se crean PR o comunicaciones.
El main privado sigue devolviendo 404; se utiliza la última base accesible
entregada, encadenando las versiones verificadas de estas fases.

La comprobación de trazado no valida el contenido de anotaciones libres ni
convierte las vistas en asociativas. Las caras curvas de una serie interior
no se desarrollan automáticamente. La navegación no tiene colisiones.
IFC, normativa, bases BC3 y absorción selectiva del otro módulo mantienen
su alcance y sus planes; no se implementan ni se certifican con esta entrega.
