# Vistas, fase 4 — v1.49.22-dev

Base: v1.49.21-dev, `a9ecc00248c624a0a71860edb635ecb12c161306`.
Fecha: 14-12-2026. Entrega de desarrollo para revisión e integración.

## Resultado

`ALZADOSRECINTO` designa el contorno o rótulo, muestra los lados numerados en
un croquis y permite elegir cuáles representar. Ofrece distancia del observador,
separación y colocación de la serie con previsualización preparada. El movimiento
del cursor solo traslada los trazos calculados. Cancelar antes de colocar no
escribe; toda la creación se deshace y rehace en una sola acción.

`-ALZADOSRECINTO` usa la misma preparación y validación. Pide números de tramo,
distancia, separación e inserción; no abre cuadros ni selectores de archivo.
Las caras curvas se señalan no disponibles y no se convierten en múltiples
alzados rectos. Sigue disponible ALZADOARQ por línea para su proyección ordinaria.

`VISTASARQ` reúne alzados, secciones, interiores y perspectivas. Filtra nombre,
tipo, definición, recinto o estado. Seleccionar dibujo/guía usa la selección
pública del CAD; no modifica el zoom ni crea un panel con API internas.
La ficha es la existente de cada vista, incluida la cámara de perspectiva.
Actualizar reutiliza la orden existente. Eliminar conserva entidades y grupos
para Deshacer, retira las referencias en grupos del usuario y conserva sus
otras entidades y notas. La variante `-VISTASARQ` lista y ejecuta por texto.

## Geometría y referencias

El contorno es el `footprint` del IfcSpace del contrato actual, limitado por las
caras interiores. No se calcula desde ejes ni desde una caja. Una estancia en L
conserva sus seis lados; las islas conservan sus propios bordes.

La selección de materia proyecta las caras reales sobre la planta del recinto.
No deja que una pared de otra estancia o un objeto situado fuera de una L entre
por la caja envolvente. Las carpinterías del muro anfitrión siguen incluidas.
El perfil de la pared del volumen de aire recorta los trazos: bajo una cubierta
inclinada no se usa un rectángulo de altura máxima. Ese perfil referencia al
recinto y no añade un muro o sólido nuevo al modelo.

`guia_recinto` guarda `space_id`, distancia y anillo. En una cara inequívoca
conserva `wall_id`, lado y ordinal/número de partes del mismo muro. Al actualizar,
vuelve a tomar el tramo de la cara interior actual, también si varía el espesor.
La referencia no depende de la planta que esté activa después de crearla.
Los encuentros entrantes admiten la prolongación real hasta su esquina.
Un paramento colineal compartido incluye sus muros propietarios; no queda vacío
por no tener un único muro. Al cambiar su contorno se pide redefinirlo.
Los bordes libres, de pilar o compartidos conservan extremos explícitos; si dejan de coincidir
se pide redefinirlos. Un cambio de topología, recinto ausente/abierto o identidad
duplicada rechaza el cambio; nunca se elige la pared más próxima.

La cámara, las caras y los datos del recinto forman parte de la huella de entrada.
Cambiar solo su altura también invalida el alzado. La representación pasa a 6.
No se añaden migraciones. Actualizar reconstruye las vistas de esta base.

El vínculo ofrece un agarre de distancia y la misma edición en ficha y paleta.
Desvincular requiere elegir expresamente Por línea. Una transformación nativa
de la guía vinculada se conserva con aviso; no desplaza el recinto.
Las vistas siguen permitiendo editar sus fuentes mediante la fase anterior.

La unión de caras, el contacto y el recorte de segmentos usan el núcleo de
polígonos existente en `geom/polygon.py`, mediante `geom/vistas_recintos.py`.
La batería detectó Shapely en el prototipo: se ha retirado antes de publicar
la entrega. El instalable no añade dependencias a los anfitriones. Las pruebas
analíticas comprueban unión sin duplicar área, huecos, contacto y techos oblicuos.
El arnés R40 incorpora recorridos de las nuevas órdenes y sus variantes.

## Verificación

Caso analítico: ejes de 6 × 4 m y muros centrados de 0,30 m producen caras de
5,70 y 3,70 m, con área interior de 21,09 m². Los cuatro alzados se crean en una
transacción sin alterar el contrato. Al cambiar el espesor sur a 0,40 m, su guía
sigue la nueva cara interior a 0,20 m del eje.

Caso inclinado independiente: techo `z = 2 + x/6` sobre una pared de 6 m;
todos los extremos dibujados quedan bajo ese perfil y se conserva la línea
inclinada. Se ensaya además una cubierta y sus muros mediante el contrato real.
Los casos cubren forma en L, objeto fuera de su área, puerta interior visible,
caras curvas, cambio de altura, referencias ausentes/duplicadas, metros,
desvinculación y reversión completa si falla la segunda vista de la serie.

El recorrido nativo usa IngeCAD en una pantalla X11 virtual con OpenGL válido,
perfil Planos 2D y casa sintética propia. Un clic real designa el rótulo; el
cuadro permite elegir sus cuatro lados; la serie se coloca, deshace y rehace;
el gestor selecciona la guía mediante sus controles. El modelo permanece igual
y el DXF reabierto conserva las referencias y el estado al día.

La batería usa ARQ_PERFIL=termico. Se conservan XML, logs, capturas, DXF y el
recorrido reproducible. Se verifican las cargas aisladas del instalable en
IngeCAD 0.8.0 e IngeTrazo 0.6.5.1; no se modifican los anfitriones.

Resultado final consolidado: **5.008 correctas, 6 omitidas y 0 fallos**.
Se ejecutan los 53 lotes de la batería y se repiten los lotes afectados por la
actualización del inventario, el arnés de órdenes y el recorte sin dependencias.
`CONSOLIDADO.json` cuenta cada caso una sola vez, tomando su última ejecución;
conserva también los XML iniciales para revisar los rechazos encontrados.
Las seis omisiones requieren los catálogos/IFC externos, el contrato limpio del
productor, R48B en una copia de IngeTrazo o un DXF de prueba externo.
No se suman los recorridos repetidos por segunda vez al total.

## Límites y continuación

Se generan proyecciones ortogonales de lados rectos; no desarrollos de paredes
curvas. No se inventa materia en un recinto manual sin paredes. Un borde libre
sin propietario estable necesita redefinirse si cambia. Las notas independientes
se conservan; los detalles generados se sustituyen al actualizar.

El gestor selecciona los grupos y reutiliza el zoom habitual del CAD. No es un
árbol de proyecto acoplado: PluginSpec 0.8 no ofrece una API pública de paneles
acoplables. No altera preferencias de selección, el modelo ni su perfil.

Continúa la última fase de propiedades y documentación hasta PDF. Al cerrarla
se entregan los manuales completos consolidados en Word, PDF y Markdown.
