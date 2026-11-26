# Vistas derivadas y estado — R32 (26-11-2026)

Propuesta sobre v1.48.28-dev para revisión de Claude. No cambia la geometría
del modelo, el contrato `.arqbim` ni sus clases IFC.

## Uso

SECCIONARQ y ALZADOARQ conservan **Actualizar**, que regenera todas las vistas.
La opción nueva **Obsoletas** regenera solo las desactualizadas, en un paso de
Deshacer. -SECCIONARQ y -ALZADOARQ usan esas mismas funciones, sin ventanas.
Si no hay vistas pendientes, no se ejecuta ningún comando ni se añade historial.

ARQVALIDAR avisa «N vistas obsoletas (Actualizar)». PROPIEDADESARQ y el doble
clic sobre un detalle o la marca abren la ficha de su vista: nombre, tipo,
identificador y **Estado: al día / obsoleta**, todos de solo lectura. La acción
Actualizar vista regenera únicamente esa vista. -PROPIEDADESARQ muestra el
mismo estado y pregunta Conservar / Actualizar vista, sin cuadro ni selector.
No se convierten las líneas de sección en otra fuente editable.

## Fuente, alcance y huella

El ancla guarda `input_fingerprint`, `dependency_ids` y `scope` con los IDs de
elementos y niveles incluidos. La versión del registro pasa a 2. La huella usa
SHA-256 del JSON canónico UTF-8, claves ordenadas, listas de elementos y niveles
ordenadas por ID y números finitos. No se cuantizan medidas ni se usa round().

Se seleccionan los sólidos del contrato que intersectan los semiespacios de
la cámara: franja entre los extremos y profundidad, con el plano de corte en
las secciones. Es la cámara existente: el alzado ve también delante de su línea,
mientras la sección solo ve detrás. No se modifica esa definición geométrica.
La prueba recorta las caras, por lo que también funciona con cámaras giradas.

Se incluyen sólidos que otro objeto oculta: retirar el objeto delantero puede
descubrirlos. Las dependencias se vuelven a seleccionar al consultar el estado;
también se detectan objetos nuevos, eliminados o que entran/salen del alcance.
Un elemento intersectado depende de su registro completo, no de una copia
recortada editable de ese muro. Un cambio exterior que modifica un encuentro
dentro de la vista debe invalidarla, pues sí cambia la geometría que se ve.

La instantánea combina registros fuente y caras efectivas del mismo contrato
que dibuja la vista. Así detecta tanto editar una propiedad como un movimiento
CAD reconciliado por el modelo. No incluye otras vistas, su inserción en papel,
el nivel activo ni elementos separados que quedan fuera de la cámara.
Incluye los niveles de los elementos afectados y las cotas de nivel impresas;
un nivel de referencia intermedio cuenta aunque no tenga un muro propio. En
una vista vacía se muestran todos los niveles, como ya hacía el dibujante.

No se usa una bandera persistida «obsoleta». El estado se calcula al consultar
la ficha, ARQVALIDAR o la actualización selectiva. Por ello Deshacer/Rehacer del
modelo recupera el estado sin escribir la vista ni crear una segunda operación.
Si no se puede comprobar un modelo inválido, se muestra obsoleta y el motivo;
no se afirma que esté al día. Una huella ausente exige Actualizar.

## Transacciones y límites deliberados

Se reutilizan VistaArq y actualizar: se conservan el ancla, el ID y los enlaces
view_id. La sustitución de detalles, el registro con la nueva huella y los
estilos de capa participan en la transacción existente. Deshacer recupera
detalles y huella anteriores; Rehacer recupera la vista actualizada. La lectura
del estado no cambia capas de muros, alturas, sólidos ni cantidades.

No se añade un reactor que recalcule todas las vistas tras cada orden CAD.
Construir el contrato y comprobar la visibilidad puede ser costoso en modelos
grandes. La auditoría comparte una lectura del modelo entre vistas; el estado
se obtiene de la realidad actual cuando se necesita. Un índice incremental
barato sería un trabajo posterior, con sus pruebas de alcance y transacciones.

Propuesta visual opcional, **sin implementar**: un aviso junto a la marca de
corte, activable por el usuario y derivado del mismo diagnóstico. No alterar
colores, textos ni estilos del plano de oficio; no guardar otra bandera que
pueda quedar desincronizada. Esta entrega usa el aviso y la ficha solicitados.

## Verificación

Las pruebas cubren ambos tipos de vista, cambios de muros, carpinterías,
pilares, forjados y niveles, cambios fuera del alcance, alta y baja de objetos,
huellas sin redondeo, números no finitos, persistencia DXF, fichas por perfil,
variante sin ventanas, identidad y Deshacer/Rehacer de actualización selectiva.
El control sobre la base sin cambios falla por ausencia real de la huella y
por no resolver la ficha de la vista, sin errores de preparación.

El recorrido de ventana se entrega con sus capturas originales y registro de
órdenes. Es una prueba Linux/Qt nativa; no se presenta como ensayo en Windows.
No se modifica IngeCAD ni IngeTrazo y no se usó ninguna biblioteca de SketchUp,
ni SDK ni OpenSKP. No se incluye material privado ni el Lisp del estudio cancelado.
