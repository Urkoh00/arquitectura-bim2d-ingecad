# Cierre de la auditoría 3: diagnóstico, límites virtuales y PDF

Base: v1.48.71-dev (`5812154`). Fecha: 04-12-2026.
Anfitriones ensayados: IngeCAD 0.8.0 e IngeTrazo 0.6.4.2.

## ARQDIAG

El contador incluye las fuentes de mobiliario, cubierta inclinada y vista
derivada. No suma sus símbolos, paños, líneas de proyección ni otras piezas
de representación. El desglose conserva las plantas y la lectura no modifica
el dibujo. La memoria de carpintería sigue siendo un documento derivado,
no un elemento de construcción contado como mueble.

## Particiones virtuales

La importación sincronizada incluye las identidades de las ayudas virtuales.
La comprobación de escena recorre sus contenedores: la raíz de importación
no se interpreta como una pieza sin etiqueta.

El observador usa `ExtensionApp.on_document_changed`, API pública del modelador.
Lee las aristas de cada ayuda y recalcula sus recintos desde los registros de
muros, pilares, armarios y límites superiores. El cálculo del área útil y la
formación de propiedades/cantidades se comparten con el exportador del editor.
No se mantienen dos fórmulas alternativas. Los módulos compartidos se pueden
cargar sin importar IngeCAD; `bundle_roundtrip.py` los incorpora al paquete.

Las estancias se miden por las caras interiores de los muros y particiones
físicos, descontando sus espesores: nunca por sus ejes ni por su cara exterior.
Una partición virtual divide la región sin espesor. Una prueba analítica combina
fachada de 30 cm, partición real de 20 cm y límite virtual, y verifica el área,
las cotas del contorno y el volumen calculados hasta esas caras interiores.

Solo se sustituyen las mallas derivadas que han cambiado. Se conservan los
grupos, sus identificadores, las referencias de selección y las mallas de los
recintos de otra planta. Los muros y la carpintería no se desplazan como efecto
del recálculo. Las cantidades incluyen `NetVolume` y las áreas geométricas y útiles.
Un falso techo del recinto también se regenera cuando cambia su contorno.

Mover y Deshacer/Rehacer usan el historial nativo. La derivación se ejecuta en
la notificación del documento, sin crear otra orden ni sustituir métodos del
anfitrión. La tolerancia de comparación considera la representación float32
local; el contrato conserva sus coordenadas topográficas. Al volver al límite
original se recuperan sus coordenadas exactas. Guardar y abrir IGZ conserva
el contrato actualizado y permite seguir editando.

El contrato de exportación incorpora `roundtrip.options`, copia de los criterios
del proyecto usados por el cálculo. Si falta esta información en una importación,
se pide reexportar antes de recalcular: no se inventan los criterios del proyecto.
No se ha añadido una migración de archivos anteriores.

Los límites degenerados, ramificados, desconectados, no horizontales, duplicados
o que produzcan recintos superpuestos no se aplican como un resultado válido.
Se mantienen los últimos recintos válidos y se marca la actualización pendiente
en el modelo, la ayuda y el panel, con aviso en la barra de estado. Deshacer la
edición inválida restituye el estado. También se detiene el recálculo si hay
cambios de retorno pendientes o geometría dependiente editada manualmente.

No se crea un IfcVirtualElement ni un prisma ficticio. El retorno de la geometría
de las ayudas a IngeCAD mediante `.arqcambios` no forma parte de este cierre;
el archivo IGZ sí conserva la edición. El perfil Planos 2D no ofrece exportación
IFC y el observador no altera los perfiles ni convierte el modelo al cambiarlos.

## Recorrido hasta PDF

`tests/ventana_cierre_pdf.py` construye un modelo sintético de dos plantas y un
nivel de cubierta: muros, puertas y ventanas con marco, manilla y tapajuntas,
pilares, mobiliario, recintos, forjados, cubierta, cotas, sección, alzado y memoria.
Abre el DXF en IngeCAD real con el perfil Planos 2D, edita un muro y comprueba
su identificador al deshacer y rehacer. Las plantas se muestran y apagan mediante
las capas nativas de nivel, sin eliminar elementos del modelo.

Genera cuatro PDF vectoriales A3 horizontales mediante el diálogo nativo de
impresión y el selector real de archivos de Qt: plantas a 1:50, vistas a 1:100
y memoria ajustada al papel. Selecciona la tabla nativa `monochrome.ctb` para
imprimir cotas y textos legibles sobre papel blanco. Se reabren con QtPdf y se
comprueban sus páginas y tamaño. La entrega incorpora los PDF, el DXF y capturas.
Las imágenes de los PDF se inspeccionan visualmente para comprobar el encuadre.

El recorrido visible se automatiza mediante Qt sobre X11/OpenGL por software;
no se presenta como una sesión manual humana. La prueba de CI repite el mismo
guardado con la plataforma Qt `offscreen`, sin exigir un contexto OpenGL.
La escena de IngeTrazo se comprueba además en ventana visible, con tres ciclos
de Deshacer/Rehacer, guardado IGZ y volúmenes analíticos: al trasladar el límite
de x=3 a x=4 m en el recinto 8×5 m, quedan dos áreas de 18,095 m² y dos
volúmenes de 54,285 m³ para la altura de 3 m.

Las pruebas nuevas se concentran en `tests/test_auditoria3_cierre_*.py`.
Los resultados completos, versiones, sumas y reproducción de parches se registran
en la entrega; las tres partes del cierre no requieren modificar anfitriones.
