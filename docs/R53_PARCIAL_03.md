# R53 parcial 03 — rejilla, unidades y pluviales pendientes

Propuesta para Claude, 2-12-2026. Base recibida: v1.48.61-dev. Esta base ya contiene
los parciales 01/02, la edición múltiple y las correcciones de auditoría. No se
reaplican. Claude asigna versión e integra; el paquete no es una publicación de producto.

## Rejilla: trazo y referencia

El mismo eje nativo se recorta un 5 % del radio antes de entrar en cada burbuja
habilitada; si el rótulo es más largo, se reserva además su proyección sobre el
eje para no atravesar el texto. No se oculta bajo otra línea ni se crea un eje paralelo de referencia.
La polilínea sigue siendo designable y editable con las órdenes de IngeCAD.
`axis_reference` guarda extremos lógicos y extremos dibujados. Si una orden nativa
transforma el trazo, la referencia se reproyecta por sus parámetros afines sobre
él. El cálculo de cruces y el vínculo del pilar usan esa referencia original.
Al regenerar se actualiza el testigo sin redondear identidades.

EDITARCOTA conserva sus modos Siguiente, Anterior y Repartir. No se añaden alias
ni atajos con modificadores. Cambiar una separación conserva identificadores,
desfases de los pilares, cotas y prolongaciones, con un único Deshacer/Rehacer.
Un eje demasiado corto para sus burbujas se rechaza; hay que reducir su radio.
La referencia, el recorte y los vínculos se guardan en DXF y viajan al contrato.

## EXPORTARBIM: copia mm→m confirmada

Con `$INSUNITS=4`, la orden informa del factor y remite a UNITS (alias UN) y a la
ayuda de unidades de IngeCAD. Sin confirmación no exporta. En la ficha aparece una
casilla desmarcada «Confirmo: escalar ×0,001 y exportar una copia de todo el modelo»;
Aceptar permanece deshabilitado hasta marcarla. En -EXPORTARBIM se pregunta por
texto y la respuesta predeterminada es No; no se abren cuadros ni selectores.
Una invocación con argumentos puede pasar `--escalar-mm` después de la ruta.

La conversión usa una copia profunda del DXF: escala geometría nativa, registros
BIM, niveles y configuración guardada. Después resuelve la cubierta y el contrato
en metros. No se retocan solo los vértices ni se dividen cantidades ya calculadas:
áreas y volúmenes se vuelven a medir sobre la geometría convertida. Se ensayan
muros, pilares, forjados, carpinterías, recintos, mobiliario, cubierta, rejilla y
límites virtuales. Alturas, espesores, desfases, inserciones y referencias quedan
en las mismas unidades, incluidos los desfases vectoriales pilar/eje de la
instantánea de retorno. Los UUID BIM y las referencias entre elementos se mantienen.
Los paños conservan sus identificadores al recalcular; el catálogo implícito se
hace explícito solo en la copia para conservar también los UUID de sus niveles.

No cambia el dibujo original, sus propiedades, sus unidades ni su historial. La
copia tiene una identidad DOCUMENTAL distinta, derivada del GUID del origen: esto
impide aplicar al original en milímetros una propuesta de retorno expresada en
metros. No cambia la identidad de ningún elemento BIM. Para volver a sincronizar
se debe trabajar con un origen convertido realmente a metros, no forzar ese retorno.

Pendientes, ángulos, conteos, normales, coeficientes térmicos y magnitudes que ya
declaran otras unidades (DN en mm, intensidad en mm/h) no se escalan. La flecha de
facetado es una tolerancia del modelador expresada explícitamente en metros y
mantiene esa unidad, igual que la tolerancia de soldadura. La conversión supone
que las dimensiones del modelo en el dibujo marcado en mm son homogéneas; no
deduce escalas ni corrige datos que mezclen unidades. Otras unidades no admitidas
siguen requiriendo preparar el dibujo en IngeCAD; no se convierten por aproximación.

## Pluviales: capacidad fuera de tabla

Las tablas y sus límites numéricos no cambian. `CapacidadFueraDeTabla` distingue
una capacidad excedida de intensidad inválida, sección desconocida, pendiente
inválida o geometría sin desagüe. Solo la capacidad excedida pasa a Pendiente;
los demás errores se propagan para corregir la entrada.

Se conserva la subdivisión declarada por máximo tramo y mínimo de recogidas.
Ya no se duplican recogidas automáticamente hasta que un diámetro quepa en tabla.
Si el trazado así obtenido supera la capacidad, la red completa queda pendiente:
no se dibujan sólidos de una red parcial ni se inventa DN o sección dimensionada.
La cubierta y sus mediciones permanecen. Se conservan las referencias/UUID de la
última red válida para poder reutilizarlas cuando la propuesta se resuelva.

El estado `drainage.sizing_status` se calcula y se guarda con la fuente. La ficha,
la orden, el cuadro y el CSV avisan. El contrato contiene el estado y el motivo
bajo `params.roof_source.drainage` y la medición de pluviales de `ARQ_Cubierta`;
no contiene piezas hidráulicas ficticias. Los perfiles cambian qué campos se
ofrecen, no el cálculo ni el modelo. Una edición y su regeneración siguen siendo
una sola operación deshacible, incluida la transición resuelto↔pendiente.

## Validación y límites

La entrega incluye pruebas rojo→verde, batería completa, capturas nativas y
reaplicación por git am sobre el ZIP61. Los resultados y las omisiones se enumeran
en el informe y en RESULTADOS_VERIFICACION.json. Solo modelos sintéticos.

No se alteran los rechazos de patios con desniveles ni aleros incompatibles del 02.
No se repiten la Parte A 001/003 ni las correcciones de auditoría. No se modifica
IngeCAD/IngeTrazo ni se añaden dependencias del núcleo. El recorrido de una vivienda
de dos plantas hasta PDF y las mejoras posteriores de biblioteca siguen siendo
trabajos posteriores; no se declaran realizados por estas pruebas.
