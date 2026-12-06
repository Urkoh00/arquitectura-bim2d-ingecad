# Perspectiva geométrica — usabilidad

Candidata **1.48.87-dev**, 6-12-2026. Base **1.48.86-dev**,
`c9cb9f6c12754fdc6a500c163ca2f9ba2b0dda33`.

## Alcance autorizado

Tras la biblioteca y los alzados guiados, el propietario confirma abordar la
perspectiva geométrica del conjunto. Se implementa sobre los sólidos físicos
existentes, sin copiar código ni bloques de la referencia estudiada. Se excluye
la generación fotorrealista. IngeCAD 0.8.0 e IngeTrazo 0.6.4.2 no se modifican.

## Uso

PERSPECTIVAARQ y su variante textual reciben observador y objetivo en planta
y un punto de inserción. Ojo/Objetivo dan alturas sobre la planta elegida;
Angulo, Alcance y Marco regulan el encuadre. El marco tiene proporción 4:3 y
valor inicial de 10 unidades de dibujo de ancho. Es una imagen SIN ESCALA;
no sirve para medir las dimensiones físicas por su tamaño aparente. Las
medidas y superficies del modelo no cambian al crearla.

La cámara se vincula al identificador de su planta; no limita el modelo a esa
planta. Cambiar la activa no cambia su referencia. Actualizar y Obsoletas
regeneran perspectivas, alzados y secciones con una transacción compartida.
Se conservan identidades, inserción y anotaciones independientes. Una planta
inexistente o configuración inválida producen un aviso de lectura y rechazo
sin pérdida del dibujo anterior. La ficha muestra los ajustes; cambiar el
encuadre se hace creando otra perspectiva.

La previsualización procede del mismo cálculo que el dibujo. El ratón solo
desplaza segmentos, sin contrato nuevo ni entidades temporales. Las variantes
con guion no abren diálogos ni selectores. Los nombres se responden literalmente
aunque coincidan con una opción. Los parámetros no se registran en los objetos.

## Geometría y límites

La base de cámara admite inclinación: derecha horizontal, arriba perpendicular
y frente hacia el objetivo. Recorta antes de dividir contra el volumen de visión,
incluido el cercano de 0,05 m y el lejano (100 m iniciales, en la dirección de
mirada). La transformación central y profundidad recíproca conservan planos
y permiten reutilizar la ocultación de vistas ortogonales. No hay muestreo de
aristas ni geometría alternativa; conserva los huecos y piezas del contrato.

Los objetos físicos de la biblioteca se ven desde sus sólidos. Las ayudas
solo 2D no se extruyen. Una pared o cubierta opaca oculta lo que queda detrás;
no se borra para mostrar interiores. El recorte junto a un sólido puede dejar
una abertura, sin inventar una tapa. No se permiten observador y objetivo en
la misma posición de planta, ni proyección vertical cenital. El ángulo admite
10–120 grados. No se añaden materiales de render ni vistas asociativas.
Los recintos siguen medidos por las caras interiores de muros y particiones.

## Verificación prevista en la entrega

Pruebas analíticas de escala aparente, orientación, ocultación, huecos,
recortes, cámara inválida y conservación de caras. Sesión del plugin: cámara
persistente, ausencia de deriva en lecturas, dependencias, actualización mixta,
fallo inyectado y rollback, notas, Undo/Redo, cancelación y paridad textual.
Recorrido xcb/OpenGL con capturas exterior/interior y DXF realmente cerrado y
reabierto en otro Document. Batería completa, paquete aislado y parches
reaplicados contra la base, con árbol idéntico. Los resultados efectivos se
registran en el informe y sus XML; las entradas externas opcionales omitidas
se identifican por nombre y razón.
