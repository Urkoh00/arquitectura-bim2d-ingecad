# Auditoría del plugin y adaptación v1.49.18-dev

Fecha: 13-12-2026. Base revisada: v1.49.17-dev,
`864e182ca7101f09fb68bdc5bc12a77082d78c34`.
La entrega es de desarrollo; la publicación de la primera fase se aplaza.
Se incorporan los tres modos acumulativos y se mantiene un único modelo.

## Método y alcance

Se inventarían todos los módulos de IngeCAD y de la extensión, excluyendo la
copia generada `arq_shared`. Se analiza su AST, imports y familias de operaciones
y se ejecutan todos los archivos de pruebas, además de casos nuevos analíticos,
lectura/escritura real de DXF/IGZ, escritor IFC oficial y controles Qt.
El inventario JSON de evidencias permite localizar cada módulo revisado.

El análisis estático comprueba nombres no definidos, variables locales mal
resueltas, mutable defaults, llamadas en argumentos por defecto y `exec` textual.
Se distingue `QDialog.exec()` de ejecutar código. La revisión manual se centra
en las rutas que afectan a identidad, persistencia, cantidades, perfiles,
validación de entradas, lectura de contratos, Deshacer/Rehacer y aplicación
normativa. No se asigna gravedad a una búsqueda textual sin reproducir el caso.
Esta auditoría de software no es una certificación normativa ni una prueba de
compatibilidad con todas las aplicaciones de cálculo o todos los binarios de los
anfitriones. La verificación local es Linux, con Qt real en modo offscreen.

## Hallazgos confirmados y correcciones

| Id | Prioridad | Evidencia en v1.49.17 | Solución en v1.49.18 |
| --- | --- | --- | --- |
| A18-01 | Alta, disponibilidad | El modelo de escaleras admitía cantidades arbitrarias de contrahuellas antes de generar listas de peldaños; una entrada de millones podía agotar memoria. | Presupuesto de 10.000 por elemento, coherente con la ficha; se rechaza antes de crear geometría. Es un límite del editor, no del CTE. |
| A18-02 | Media, datos | `normalizar({'risers': 16.5})` producía 16, alterando silenciosamente la escalera. | Conteo entero explícito, sin redondeo ni truncamiento. |
| A18-03 | Media, datos/normativa | `public='no'` y `mirrored='False'` se convertían en verdadero; podían cambiar una condición normativa o el sentido del trazado. | Se exigen booleanos reales; no se interpreta texto ambiguo. |
| A18-04 | Alta, indicación normativa | El aviso de pasamanos de una escalera de 1 m sin ascensor indicaba un solo lado. DB-SUA 1, 4.2.4 exige ambos. | Se consideran anchura y ausencia de ascensor. La comprobación de existencia de pasamanos sigue en REVISAR. |
| A18-05 | Media, alcance normativo | El ancho general de 1 m se marcaba CUMPLE por una fila implícita de tabla 4.1, sin uso ni ocupación. | Se comunica REVISAR cuando faltan esos datos; se menciona tabla 4.1 y DB-SI 3. No se inventa una fila. |
| A18-06 | Media, BIM | Todos los muebles y equipos físicos se enviaban como proxy aunque el escritor vigente admite clases concretas. | Lista explícita de diez clases concretas; se conservan cantidades, piezas, planta, geometría e identidades. Clases abstractas mantienen proxy con declaración y aviso. |
| A18-07 | Media, usabilidad | El plugin impedía exportar USDZ con hijos ocultos por un defecto ya corregido del escritor oficial. | Se usa el filtro nativo actual; se conservan la escena y la escritura atómica. |
| A18-08 | Media, verificación | CI fijaba anfitriones anteriores al objetivo y podía instalar pytest/Qt incompatibles con IngeTrazo vigente. | CI apunta a IngeCAD con 163/174 e IngeTrazo 0.6.5.1; dependencias según sus requisitos, sin biblioteca de SketchUp. |

A18-01 a A18-05 tienen reproducción de datos sobre la fuente original y/o prueba
que falla sin la corrección. No se provoca una reserva real de millones de
peldaños para probar una falta de límite. A18-06 y A18-07 son adaptaciones a
capacidades verificadas del anfitrión, no defectos históricos atribuidos a un
escritor que aún no las ofrecía.

Durante la integración se detectaron y corrigieron dos regresiones propias:
el filtro de clases de alzados omitía los nuevos muebles concretos y una carga
por ruta de la extensión no debía exigir `arq_shared` al importar solo su cabecera.
Las pruebas originales que los detectaron se conservan y se repiten; no se
eliminan ni se cambian para admitir pérdida de vistas o una carga incompleta.

## Cambios de producto solicitados

**Modos.** 2D, 2D+BIM y 2D+BIM+Normativa están en PARAMETROSARQ, pestaña General.
El modo se guarda como preferencia de aplicación y se activa al reiniciar: es
una limitación de los menús estáticos de la API pública, sin sustituir funciones
privadas del anfitrión. Cambiar solo el modo no escribe el DXF, no modifica
geometría ni añade un paso a Deshacer. Cancelar no guarda la preferencia.
Los datos de BIM y normativa se conservan al bajar de modo. La verificación
resistente se ofrece en el modo Normativa; la geometría sigue disponible según
el modo de modelado. `ARQ_PERFIL` es una opción de pruebas, no la vía normal.

**Escaleras.** Ficha gráfica para crear y editar, vista previa desde el mismo
modelo, aspa de arranque, valores calculados de solo lectura y contenido
normativo únicamente en el modo correspondiente. Hay scroll sin ocultar los
botones de aceptar/cancelar. Doble clic y PROPIEDADESARQ editan el INSERT
existente. Se conservan id, handle, reflejo y posición tras transformaciones CAD;
la operación se deshace y rehace. Se prueban traslación y simetría; el escalado
CAD no es una modificación paramétrica de peldaños y debe hacerse por medidas
en la ficha. Un marco inclinado se rechaza antes de modificarlo. La variante -ESCALERAARQ reutiliza validación,
inserción y PreguntasTexto: tampoco sus opciones abren cuadros modales.

**Mobiliario IFC.** IfcFurniture, IfcSanitaryTerminal, IfcElectricAppliance y el
resto de clases concretas declaradas y admitidas se mantienen en el contrato y
el escritor. La clasificación procede del catálogo, no del nombre libre. Una
mampara declarada con una clase abstracta no se convierte en otra clase por
suposición. Las ayudas 2D siguen sin producir sólidos ni cantidades falsas.
Las vistas y las interferencias reconocen las nuevas clases. El código compartido
sigue generado a partir de una única fuente.

## Contraste oficial de escaleras

Fuente consultada: [DB-SUA oficial](https://www.codigotecnico.org/pdf/Documentos/SUA/DBSUA.pdf),
consultado el 13-12-2026. SHA-256 del PDF consultado:
`3cfb5bbb135e8f02faebd8b844e03e8947994c18d4c9e675a7d2aa37d1cd5958`.

Se contrastan 4.1, 4.2.1, 4.2.2, tabla 4.1 y 4.2.4: 0,80 m/0,20 m/0,22 m en
uso restringido; huella 0,28 m, contrahuella 0,13–0,175/0,185 m y relación
0,54–0,70 m en uso general, con sus condiciones; altura de tramo 2,25/3,20 m;
anchura dependiente de uso/ocupación; pasamanos a ambos lados sin ascensor.
Se conservan los límites ya correctos. No se modelan por esta entrega todas las
barandillas, prolongaciones, evacuación ni excepciones de intervención: el mensaje
de la ficha declara su alcance parcial. La integración del programa traducido
se detalla en `INTEGRACION_NORMATIVA.md`; todavía no se ha recibido ese Python.

## Ámbitos de la batería y comprobaciones

| Ámbito | Comprobación |
| --- | --- |
| Muros y recintos | Rectos/curvos, uniones, caras interiores, particiones virtuales, cantidades analíticas y niveles. |
| Carpintería y mobiliario | Símbolos, herrajes, piezas 3D cerradas, cotas, montaje y memoria; clasificación física y ayudas sin volumen. |
| Escaleras | Rechazo de datos ambiguos/enormes, formas recta/L/U, ficha y variante textual, espejo CAD, edición e historial. |
| Persistencia | XDATA/diccionarios, DXF, IGZ, fuentes/derivados, identidad y transformación; empaquetado con un directorio por anfitrión. |
| Transacciones | Rollback al fallar, recursos compartidos, capas bloqueadas, selección, cambio de elevaciones, Deshacer/Rehacer. |
| IngeTrazo/IFC | Geometría estanca y cantidades; muebles concretos releídos en IGZ y exportados/validados con reglas EXPRESS en IFC4 e IFC4X3_ADD2. |
| Interfaz | Controles Qt reales, cancelación, tres modos, ausencia de diálogo en variante con guion y capturas reproducibles. |
| Seguridad de datos | Contrato con límite de 64 MiB, profundidad, valores finitos, clases y relaciones; escritura atómica y sincronización preparada en copia. |

No se han modificado los anfitriones. IngeCAD `6be5400…` incluye 163 y 174;
IngeTrazo v0.6.5.1 corresponde a `aa5370f…`. Python 3.12.14, Qt 6.11.3,
pytest 9.1.1, ezdxf 1.4.5 y las bibliotecas de prueba documentadas.
La cobertura funcional y el análisis estático complementan la lectura: no
permiten afirmar que toda combinación geométrica esté libre de errores.

## Resultado final

**4.896 pruebas correctas, 6 omitidas, 0 fallos y 0 errores**: 4.902 casos en
52 lotes. Se ejecutan todos los archivos de pruebas del árbol final. Los lotes
que detectaron fallos durante la integración se repiten con las correcciones;
se conserva la primera pasada, incluidos los errores, como evidencia.
Se actualizan únicamente las expectativas que cambiaron por decisión explícita:
modos publicados, variante de escalera, clases IFC y mensajes de alcance parcial.
Se mantienen las comprobaciones físicas, de identidad, esquema e historial.

Inventario final: 230 módulos del núcleo/extensión. El análisis estático de
riesgos seleccionados no produce diagnósticos; esto no equivale a afirmar que
no exista deuda de estilo en el código histórico. Los módulos nuevos y sus
pruebas se revisan también con Ruff. Las seis omisiones requieren bibliotecas
externas del usuario, JSON de otro productor, dibujo externo o la copia de
IngeTrazo con R48B aplicada; no se sustituyen por resultados inventados.

Las capturas de las tres formas de escalera y de las opciones proceden de Qt
real en offscreen. No se presentan como una sesión de un instalador Windows.

## Reservas que permanecen abiertas

1. **BIM: NetArea de IfcCovering en el escritor oficial.** Caso sintético incluido
   en evidencias: el contrato obtiene 6,48 m² y 4,80 m² de caras de recubrimiento;
   el metrado nativo entrega 11,543198 m² y 8,539999 m². El comparador lo señala
   como diferente; no se reescribe una cantidad para ocultar el problema. Los
   volúmenes del caso se contrastan aparte. Reproducible con
   `pytest tests/test_r50_cadena.py -k cantidades`; se entrega .arqbim/IGZ/IFC/CSV
   sintético. Requiere corrección del anfitrión o un mecanismo público acordado.
2. **BIM: semántica multicapa pendiente (R48B).** El escritor oficial no acepta
   aún toda la propuesta de capas: se conserva la definición y el aviso; no se
   aplican parches a IngeTrazo para fingir compatibilidad. La prueba que necesita
   esa copia modificada queda omitida y se identifica expresamente.
3. **Normativa y superficies útiles.** El descuento normativo de escaleras en
   SUPERFICIES sigue siendo manual: disponer de un objeto 3D no aplica por sí
   solo ese criterio. Se corrige el aviso antiguo que decía que no se modelaban.
   La superficie geométrica por caras interiores se conserva; el cuadro no debe
   usarse como justificación normativa sin esa revisión. El modo completo ofrece las comprobaciones parciales actuales,
   no un certificado. Faltan el Python traducido y su revisión de tablas,
   supuestos, fuentes oficiales, ámbito estatal/autonómico y casos analíticos.
4. **Plataformas.** Los ensayos locales usan fuentes oficiales y Qt offscreen;
   no equivalen a probar instaladores Windows/macOS ni todos los visores IFC.
   La CI actualizada permite repetir la batería en Linux y Windows.

Por las reservas 1–3, no se recomienda anunciar IFC o cumplimiento integral como
prestaciones certificadas. Es coherente retrasar la publicación y mantener
v1.49.18-dev como versión de desarrollo para pruebas, con estos límites visibles.

## Prioridad de continuación

Primero cerrar el metrado de recubrimientos y la propuesta de capas por la vía
pública, con estos casos mínimos; después incorporar por módulos el programa
normativo y sus fuentes oficiales; finalmente recorrido de aceptación en los
binarios objetivo, exportación de planos/PDF y contraste IFC con aplicaciones
externas. Evitar sumar nuevas funciones antes de resolver esas reservas.
