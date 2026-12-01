# R52: entrega para revisión de Claude

Fecha de cierre: 01-12-2026. Base: ZIP aportado v1.48.53-dev,
SHA-256 `da17aa0390e380e68ec235d5e449d0bbc9acdff452768b6229970e85a8a682bb`.
La instantánea Git local de esa base es `c1ac249`; no se presenta como un commit
obtenido del repositorio privado. No se reaplican R49, R50 ni R51.
La numeración de la siguiente versión queda a la integración de Claude.

## Resultado funcional

El catálogo pasa de 91 a **142 entradas: 127 físicas y 15 ayudas solo 2D**.
Hay 50 piezas físicas nuevas o revisadas: 12 accesibles y 38 juveniles.
`inodoro_accesible` deja de ser el área gráfica antigua; dicha ayuda se conserva
como `area_inodoro_referencia`. Se añade la reserva `transferencia_080_120`.
El círculo de giro, la plaza y el símbolo PMR continúan como ayudas sin material;
una reserva de suelo no es un aparato BIM. La barra anterior ya tenía cuerpo
físico y se conserva. Las otras 90 definiciones de base están selladas por la
prueba de invariantes R51, descontando únicamente el inodoro convertido.

El aseo completo se propone en **14 INSERT**, de los cuales 13 son físicos y
uno es el giro. Transferencias de 0,80 × 1,20, círculo analítico de Ø1,50,
separación real entre ejes de barras de 0,675 m, asiento de 0,47 y asiento
abatible de 0,40 × 0,40. Pruebas a 0°, 30° y 90°, rechazo del caso pequeño,
no interpenetración entre aparatos en cortes horizontales, reversión de fallo
inyectado, un único Deshacer/Rehacer con las mismas identidades y sin duplicados.
El buscador es conservador: no encontrar este conjunto no demuestra que otro
proyecto del aseo sea imposible. No se reordenan objetos manuales existentes.

Atendida la indicación posterior del propietario: revisión visual de fichas
36–38 del manual autonómico, páginas 46–48. Se han añadido asiento anular y
pulsador de gran superficie al inodoro, retorno de las barras abatibles,
articulación para la palanca gerontológica y grifería de ducha con rociador
como pieza propia, sin aumentar la altura del plato enrasado ni colocarle borde.
El espejo inclina la parte superior hacia la persona usuaria. No se copian
imágenes o modelos del manual dentro del catálogo.

Los 38 equipos juveniles cubren todas las familias del encargo, incluidas
impresoras abierta/cerrada, rampas, calistenia, danza aérea, dos estados de mesa
de ping-pong, futbolín con 22 jugadores y mesa húmeda con tres cubetas huecas.
Se reutilizan el monitor y cuerpos de estantería/armario del catálogo existente.
Ninguna biblioteca comercial, de terceros o de SketchUp se utiliza en el núcleo.
Todos los diseños son representaciones genéricas propias, no planos de taller.

## Diseño y correcciones durante la comprobación

- Las cantidades de las piezas nuevas se miden en el marco local del cuerpo;
  la coronación o el montaje no sustituyen a la altura de material. Los parámetros
  nominales permanecen en el modelo. Las cantidades de las piezas previas no se
  cambian. Pruebas específicas de barra, lavabo, espejo y aro.
- Ficha y -BLOQUE comparten opciones, validación y definición física. Los módulos
  de mesa/rack están limitados a 1–4. La ficha conserva detalle y módulos al editar
  un objeto escalado. El texto rechaza opciones específicas sin efecto sobre el
  tipo seleccionado. La clasificación declarada procede del catálogo.
- Se corrigieron el apoyo de las patas del futbolín, ménsulas de los reposabrazos,
  uniones de las barras y el espesor central de la rampa doble. Las pruebas detectan
  cierre incorrecto de aristas y perfil degenerado. Las juntas de montaje no se
  suman como interpenetraciones de material.
- El asiento de ducha se verificó sobre su superficie real de 0,40 × 0,40,
  no sobre una caja que ocultara un asiento más pequeño. El cordón de llamada
  se separó de la articulación de la barra tras detectar el cruce en la prueba.
- Planta, alzados, sección, miniatura y contrato consumen la misma definición.
  Las nuevas piezas tienen entre 5 y 266 caras y como máximo 48 vértices por
  símbolo de planta, dentro del presupuesto de 80. Tubos/anillos usan 8 facetas.

## Verificación

**Batería completa: 3557 correctas, 5 omitidas, 0 fallos, 0 errores; 688,04 s.**
`ARQ_PERFIL=termico`, IngeCAD 0.8.0 e IngeTrazo 0.6.4.2. XML completo y motivos
de omisión en las evidencias. No se ejecutan versiones anteriores.

Las cinco omisiones requieren datos externos ya opcionales: catálogo térmico
instalado, IFC del catálogo constructivo, JSON externo limpio del productor,
copia de IngeTrazo con propuesta R48B y DXF externo de vistas. Ninguna omisión
oculta una pieza de R52. La cadena R52 con el anfitrión publicado se ejecutó
expresamente y no se omitió.

**Pruebas específicas: 97 correctas.** Cada pieza nueva tiene cierre, volumen
positivo, suma de partes, vistas, límite de complejidad, anclaje y escala/reflexión
comprobados. Los volúmenes del bank y la pirámide se comparan con 1/2 y 1/3 del
prisma envolvente. La persistencia DXF recorre todo el catálogo. Las reservas
viajan con su INSERT y se restauran al deshacer el movimiento.

Después de la batería se ha mejorado únicamente la legibilidad de nombres
locales en las tres familias juveniles (`ancho`, `fondo`, `alto`). La equivalencia
del árbol sintáctico tras ese renombrado queda registrada. Se repiten después
las pruebas específicas, integridad, invariantes y análisis estático:
**213 correctas**. El resultado se adjunta en `40_verificacion_tras_legibilidad.txt`.

**Ventanas nativas:** IngeCAD con perfil Planos 2D, Qt xcb y OpenGL válido,
49 piezas recorridas inicialmente; los 12 sanitarios se repiten con el diseño
final. Unión de esos recorridos: las 50 piezas físicas de R52, tres vistas por
ficha e inserción/deshacer/rehacer. Baño final completo, 14 bloques, comprobado
separadamente. Capturas sin planos privados. El rótulo largo del ejemplo se
reduce solo en el dibujo de prueba para no tapar sus aparatos.

**IngeTrazo 0.6.4.2:** ventana nativa, 50 grupos y 51 capturas en el muestrario
R52; baño con 13 grupos físicos y 14 capturas. El contrato leído no se modifica.
Pruebas realizadas en Linux/Xvfb con xcb/Mesa; no se presenta como ensayo de
una instalación Windows ni como validación del convertidor DWG.

**Cadena completa:** DXF, `.arqbim`, escena nativa, IGZ guardado/releído e IFC4:
127 objetos físicos, 127 proxies y cero errores EXPRESS. Error máximo de volumen
frente al contrato: `1.5199998478050702e-05 m³`, dentro de la tolerancia de la
cadena para la representación float32. Las 15 ayudas 2D no se exportan como
material. Cero errores EXPRESS no equivale a certificar toda la información IFC.

La carga aislada del ZIP y su carpeta única de IngeTrazo, la integridad del
paquete y la reaplicación de los parches se registran en la entrega final.

## Normativa, límites e incidencias

Se contrastan **CTE DB-SUA**, **Decreto 135/2018** y **Ley 11/2014 de Extremadura**,
RDL 1/2013, RD 505/2007 y RD 193/2023. La Orden VIV/561/2010 del encargo está
derogada por TMA/851/2021; ésta regula espacios públicos urbanizados, no el aseo
interior. No se transforma una referencia del encargo en una regla vigente.
Fuentes, fecha de consulta, hashes y tabla de aplicación en los documentos
normativos de esta entrega. El manual gráfico explica; el articulado manda.

No se certifican la dotación global, itinerario completo, resistencia de fijaciones,
resbaladicidad, contraste, señal normalizada o funcionamiento de llamada.
El nombre del recinto no concede cumplimiento. Tampoco se calculan cargas,
caídas ni anclajes deportivos/aéreos. Las clases IFC específicas siguen como
intención declarada y proxy explícito del escritor vigente: propuesta local de
alta para Claude, **identificador pendiente**, sin comunicación externa.

Sigue abierta la reserva previa de **SIMETRÍA → Deshacer → exportación** de
portadores INSERT, documentada y reproducible desde R51. No se corrige el
reactor general en este encargo ni se da por resuelta con el resultado verde.
No se han modificado los anfitriones.

## Revisión e integración

Aplicar la serie con `git am` sobre el contenido v1.48.53 indicado, en una rama
limpia de revisión. No reaplicar parciales anteriores ya integrados. Los autores
y confirmadores de los nuevos commits usan exclusivamente la dirección privada
`343099309+Urkoh00@users.noreply.github.com`.

Esta entrega respeta el apartado 0 de R52: **«Sin PR, sin incidencias, sin push»**.
Se entrega para revisión; Claude decide integración y numeración. No se publica
una versión ni se envía la propuesta de clases a terceros.
