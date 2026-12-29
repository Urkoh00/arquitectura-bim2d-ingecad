# Informe de v1.49.73-dev — cierre de la 72 y adaptación a IngeCAD 0.8.2.1

29-12-2026. Rama `codex/v1.49.73-dev`, propuesta para revisión de Claude, sin fusionar.
Base integrada: `ebffa4b3a01135cfadb1a767cc6e017570523d7a`.

## Estado de los bloques del encargo

- **A: terminado, integrado y entregado.**
- **B: terminado y aceptado en Windows y Linux.**
- **C: terminado y aceptado en Windows y Linux.** La respuesta de Claude del 28-12 resuelve la pausa mediante una referencia reproducible autorizada. Se mantiene el esquema `/1`; no se añaden comprobaciones normativas.

## A. Cierre de v1.49.72

El ensayo de `6a8dfcb` descubrió en Linux una carrera al copiar bytecode que otro
proceso podía reemplazar. `21dd096` excluye `__pycache__` y `*.pyc` de las cinco
copias de fuentes afectadas; la regresión falla antes del cambio. No cambió los
módulos de la aplicación.

[CI 52170470638](https://github.com/Urkoh00/arquitectura-bim2d-ingecad/actions/runs/52170470638),
commit `21dd09687cf4dee99a3d49ab0ffb3f5bfdcc5900`:

| Plataforma | Batería | Cadena IFC | Instalable |
| --- | --- | --- | --- |
| Linux | 6904 correctas, 6 omitidas | 7 correctas | Construido y comprobado |
| Windows | 6904 correctas, 6 omitidas | 7 correctas | Construido y comprobado |

Esta CI utilizó **IngeCAD 0.8.1**, commit `42a39660198e48f44cd427f967174fe8cc7f7da6`,
e IngeTrazo 0.6.6. El ensayo de 0.8.2.1 corresponde a B.

Tras el verde se fusionaron PR #4 (`4f108e3`) y PR #3 (`ebffa4b`), mediante
commits de fusión. La comparación de archivos con el commit ensayado está vacía.
`integraciones/v1.49.72-dev` conserva el integrado.

[Entrega A: ZIP, SHA256SUMS e informes](https://github.com/Urkoh00/visor-unificado-bim/tree/deliveries/igz01-coordenadas/entregas/ARQBIM_CIERRE_v1.49.72-dev_2026-12-27).
El ZIP se construyó desde `ebffa4b` y se comprobó con `scripts/comprobar_paquete.py`:
76 copias verificadas y tres cargas correctas. SHA-256:
`1afcf201d01ca2992115ce2c0ad4266df429e70f8a091526cb4ec2d16081e6f3`.

## B. Opciones de la línea de órdenes

Objetivo: **IngeCAD 0.8.2.1**, etiqueta oficial, commit
`6ba2c2fb8447da6d3f2255c856b027559fb57ad4`, e **IngeTrazo 0.6.6**.
No se han modificado los anfitriones ni enviado comunicaciones a sus repositorios.

`anfitrion.preparar_opciones` adapta el aviso al `shown_options` público del
anfitrión. Añade pistas explícitas inequívocas, conserva los nombres completos y
`#n`, y evita las palabras reservadas de referencias a objetos. Un conmutador
no mezcla su estado Sí/No con la abreviatura. Una barra de una etiqueta numerada
se presenta como `∕`, sin alterar el valor que recibe su campo: `PYL 78/48` y
`Alicante/Alacant` siguen siendo una opción cada uno. El adaptador conserva la
explicación completa en la línea y el rótulo abreviado junto al cursor.
Los códigos de los nombres numerados, como «(RHS)» y «(EPS)», se conservan;
se separan tipográficamente de la pista que interpreta el anfitrión. Repetir
un aviso ya preparado tampoco altera el nombre del catálogo.

La prueba usa **MainWindow, ToolController, CommandLine y sus botones reales** con
Qt `offscreen`. Cada botón se compara con el nombre escrito: estado de la
herramienta, siguiente aviso, mensajes, diálogos, metadatos BIM, parámetros e
historial. No compara solo que el handler devuelva True. Recorre todas las
órdenes registradas sin un límite de 14 opciones, continúa por las preguntas
siguientes y prueba por separado la selección de fuentes y los puntos guiados.
Las fichas iniciales válidas se aceptan mediante su botón real antes de recorrer
las opciones de dibujo. En el recorrido guiado, las coordenadas se introducen
después de completar la configuración textual con valores válidos; el censo
completo ya comprueba esa configuración.
Las variantes con guion tienen una aserción que prohíbe tanto fichas como
selectores de archivo, también al pasar a otra herramienta.

### Resultado antes del cambio y correcciones adicionales

El primer recorrido de seis órdenes reunió **228 comparaciones, 51 avisos y
208 diferencias de efecto**. Está conservado en
`docs/evidencias_v14973/botones_foco_antes.json`. Era un recorrido dirigido a
las causas conocidas, no un censo completo de la versión anterior.

El recorrido ampliado detectó además:

- Rótulos descriptivos que perdían la palabra significativa («punto de Inserción»,
  «altura de Texto», capas de muro/pilar/carpintería). Se conserva su clave declarada.
- EJES/REJILLA y EDITAREJE anunciaban opciones que requerían un argumento junto
  al nombre. Ahora piden el dato y reutilizan la validación que ya tenían.
- ARMARIOBIM no atendía Fin. Usa el mismo cierre que Intro.
- RECINTO ofrecía Retroceder sin puntos y CUMPLIMIENTOCTE mostraba una instrucción
  numérica como si fuese una opción. Solo se ofrecen las acciones disponibles.
- SUPERFICIES conserva el agrupado por planta y la escalera textual da prioridad
  a las acciones del trazado, como su orden con ficha.
- La opción Armario de `-CARPINTERIA` arrancaba `ARMARIOBIM` con ficha. Continúa por
  `-ARMARIOBIM`, sin cambiar la geometría ni los campos compartidos.
- En BLOQUE, el resumen de ancho, fondo y giro ocupaba el primer par de corchetes:
  el anfitrión lo convertía en un botón y no ofrecía las acciones del mueble.
  Las medidas se muestran entre paréntesis y las acciones siguen entre corchetes.
- MUROPARALELO anunciaba Distancia sin pedir su valor: ahora lo solicita y rechaza valores negativos o no finitos. FORJADO solo ofrece la clase antes de introducir el primer punto. CURVAS3D muestra sus valores predeterminados entre ángulos; el botón anterior enviaba 100 para el incremento 1.00. Cada corrección tiene su prueba previa fallida.
- Desactivar el plugin retiraba un filtro del antecesor del viewport, aunque
  estaba instalado en el viewport. La retirada usa su dueño real y tolera los
  eventos que ya estaban encolados.

Las pruebas nuevas de entrada de valores fallan en los **nueve casos** al
aplicarlas a las fuentes anteriores. Evidencia roja y verde en
`docs/evidencias_v14973/opciones_valor_*.log`. Las referencias congeladas y el
registro de avisos estáticos admitidos no se han regenerado.

### Abreviaturas que eran ambiguas

Un nombre completo y una abreviatura inequívoca conservan su respuesta. Una
abreviatura que nombraba varias opciones se rechaza con un mensaje; no se elige
la primera. Entre los casos comprobados:

| Aviso | Clave anterior ambigua | Opciones que se distinguieron |
| --- | --- | --- |
| DATOSCTE textual | R, A, F | Radón/Rayo/Ruido; Aparcamiento/Agua caliente; Fachadas/Fotovoltaica |
| TIPOLOGIAS textual | A, E | Asignar/Actualizar; Editar/Exportar |
| ALZADOARQ | O, A | cOtas/Obsoletas; Actualizar/Alcance |
| SECCIONARQ | O | cOtas/Obsoletas |
| LINEASAMURO | P | Procedencia/Paralelismo |
| ARMARIOBIM y otros avisos con Ficha/Fin | F | Ficha/Fin |

La prueba previa de LINEASAMURO que escribía `p` ahora escribe `paralelismo`:
`p` ya era ambigua con Procedencia. Mantiene la misma comprobación del valor
0,02 y de los muros, pilar, puerta y capas creados. La prueba del mensaje completo
solo admite las nuevas pistas entre paréntesis: sigue comprobando que no se
pierda ninguna palabra ni se recorte el aviso de la línea.

### Temas y documentación

Se revisaron los **83 iconos** y las fichas de muro, carpintería, escalera,
cubierta y tipologías, la línea de opciones y la validación de parcela en claro
y oscuro. Las **16 capturas reales** están en
`docs/evidencias_v14973/capturas.json` y esa carpeta.

El texto de validación de parcela tenía contraste 3,46 en el caso que fallaba:
ahora usa la paleta efectiva y una relación mínima de 4,5. El icono de perspectiva
se perdía en oscuro: utiliza el trazo que el anfitrión adapta a ambos temas. Las
pruebas alternan el tema con la ficha abierta y renderizan el icono real.

Se actualizaron versión, README, guía rápida, guía del código, CHANGELOG y
novedades del manual. La CI queda anclada a las versiones indicadas y ejecuta
también las cinco pruebas lentas.

## Resultados de verificación

**Aceptación completa: sin fallos en Windows y Linux.**
[CI 52466339526](https://github.com/Urkoh00/arquitectura-bim2d-ingecad/actions/runs/52466339526),
commit ensayado `a4deba8e965e89d6320c4206e27c51a9a8d9b161`.

| Plataforma | Batería completa | IFC obligatorio | Lentas | Instalable |
| --- | --- | --- | --- | --- |
| Linux | 6958 correctas, 6 omitidas | 7 correctas, 0 omitidas | 5 correctas, 0 omitidas | 76 copias y 3 cargas correctas |
| Windows | 6958 correctas, 6 omitidas | 7 correctas, 0 omitidas | 5 correctas, 0 omitidas | 76 copias y 3 cargas correctas |

Los seis casos omitidos dependen de material externo: biblioteca térmica real,
IFC del catálogo, contrato limpio del productor, propuesta aislada R48B,
forjados reales del catálogo y dibujo de vistas aportado mediante variable.
No se han añadido omisiones. Los nombres y motivos exactos están en
`docs/evidencias_v14973/aceptacion/ci_a4deba8.json`.

Los tres recorridos usan ventanas reales con Qt `offscreen`. En **cada sistema**:

| Recorrido | Órdenes | Avisos | Comparaciones | Diferencias |
| --- | --- | --- | --- | --- |
| Censo completo | 178 | 556 | 2672 | 0 |
| Con fuente seleccionada | 29 | 40 | 146 | 0 |
| Con puntos guiados | 61 | 379 | 1816 | 0 |

Las órdenes se repiten entre modos; esas columnas no son un censo de órdenes
adicionales. Los dos ZIP originales de Actions, con sus XML y los resultados
por grupo, se conservan en `docs/evidencias_v14973/aceptacion/`, con sus SHA-256.
Así las pruebas siguen accesibles después de que caduquen los artefactos de CI.

Los intentos anteriores no se cuentan como aceptación. La ejecución de
`3c6a8a6` pasó todos los bloques en Linux, pero Windows detectó una espera fija
insuficiente en una prueba de cámara. El test conserva las aserciones y espera
la señal real del temporizador, con límite de cinco segundos. El caso de
250 ms falla antes y pasa después; hay 34 pruebas dirigidas correctas y la
nueva batería completa también pasa. El cierre nativo observado en un ensayo
anterior de Linux no se ha repetido en esta aceptación; no se le atribuye una
causa definitiva. Sus registros y los diagnósticos del arnés se conservan.

El último commit de cierre solo incorpora documentación y evidencias: las
fuentes de la aplicación, las pruebas y la configuración de CI son idénticas
a las de `a4deba8`. No se repite una CI por ese cambio documental; el commit
ensayado y sus resultados quedan identificados expresamente.

Ya comprobado localmente:

- 16 controles dirigidos a las regresiones de CI, sin fallos.
- 69 opciones en 11 avisos de MURO, PILAR, RECINTO y ESCALERAARQ después de aceptar
  sus fichas iniciales por el botón real: sin diferencias.
- Cinco pruebas lentas, incluida la reproducción de los ejemplos, sin fallos.
- Siete pruebas obligatorias de la cadena IFC, sin omisiones ni fallos.
- 146 opciones después de seleccionar la fuente: 40 avisos, sin diferencias.
- 236 opciones y 60 avisos de `-CARPINTERIA`, incluido el paso a `-ARMARIOBIM`,
  sin diferencias y sin abrir ninguna ficha ni selector de archivo.
- 33 comparaciones en cuatro avisos de BLOQUE y -BLOQUE, sin diferencias tras
  corregir los corchetes informativos; 88 pruebas de opciones, inserción,
  catálogo y colocación junto a paredes correctas. Los dos casos nuevos fallan
  antes del cambio. Véanse `bloque_botones.json` y `medidas_mueble_*.log`.
- En dos DXF sintéticos congelados antes de B, el expediente y el BC3 se conservan
  **byte a byte**. Se fijaron en ambos escritores la fecha, la versión del generador
  y el título del documento para comparar el contenido. Son 59 comprobaciones en
  la vivienda y 56 en el bloque; se conservan las huellas de modelo.
  Véase `docs/evidencias_v14973/exportaciones_B.json`. Son casos propios de
  regresión, no las fuentes de los ejemplos documentales de C.

La repetición local de la batería completa se detuvo para evitar agotar el espacio del
contenedor por las copias de las pruebas, sin contarla como aceptada. Se retiró
solo su directorio temporal exclusivo, conservando el registro. La aceptación
completa se ha ejecutado en las dos máquinas de GitHub.

El bucle de prueba de Qt despacha expresamente `DeferredDelete`, porque no hay
un `exec` exterior. También libera las fichas iniciales de la medición anterior
después de cancelar su herramienta; conserva las fichas visibles y permite leer
sus campos tras `exec`. Ambas correcciones tienen pruebas que reproducen la
acumulación anterior. Son cambios del arnés, no del ciclo de vida de las fichas
en la aplicación. La CI conserva los XML y los recorridos como artefactos.

La primera batería local extensa quedó invalidada por una colisión entre
limpiezas de directorios temporales de ejecuciones de pytest simultáneas. Se
repite con un `--basetemp` exclusivo. En CI, la primera ejecución completa de B
identificó las regresiones descritas arriba; Windows detectó además que el arnés
intentaba borrar su propio directorio de trabajo. El arnés sale de ese directorio
antes de limpiarlo, también al producirse una excepción. No se relajaron las
comprobaciones para ocultar estos fallos.

## C. Datos para MEMORIAS-CTEX

### Referencia reproducible autorizada

La pausa queda resuelta con `RESPUESTA_A_CODEX_v1.49.73-dev_ejemplos_reproducibles_2026-12-28.md`
y el generador adjunto. Claude confirma que el DXF de la vivienda sencilla no
se guardó y su recinto tenía una identidad aleatoria que no se publicó. No se
puede recuperar esa identidad del expediente.

**Los ejemplos pasan a generarse de forma reproducible; el modelo es el mismo,
con otras identidades.** Se conserva el generador en un commit anterior a C y
las salidas de la base `ebffa4b` en `tests/referencias_v14973_C/`. La ejecución
con la rama antes de C reproduce las mismas huellas y solo difiere en la
versión del generador. El modelo DB-HR original también se pudo reproducir
con las identidades publicadas; la referencia de esta entrega usa el nuevo
generador para ambos casos, según la respuesta recibida.

| Modelo | Huella en la base y en C | Comprobaciones |
| --- | --- | --- |
| Vivienda sencilla | `9ea1cfef0585542e5150592f2d59baf1351e990034b96fba4c649fe822bd1555` | 59 |
| Edificio DB-HR | `81114ae1fb7677ef415d9b80fb035de125df8587e11548db9003da69e02a3b9b` | 56 |

Dos ejecuciones producen expedientes idénticos byte a byte. Se conservan además
los DXF sintéticos y su biblioteca en `docs/ejemplos_arqexp/`. No hay material
privado. La prueba retira solo las claves nuevas, la fila Habitabilidad, la
versión, fecha y huella de contenido: el resto coincide exactamente con la
base, incluida la huella de modelo. No se regeneran referencias para ocultar
un cambio de comportamiento.

### Datos añadidos

| Solicitud | Resultado de la implementación |
| --- | --- |
| 001 | Habitabilidad identifica el Decreto 10/2019, DOE 33 de 18-02-2019; `revisado` sigue `null`, con el motivo del cotejo pendiente. Solo las alturas estaban confirmadas el 07-11-2026 |
| 002 | Cada fila de envolvente enlaza familia y nombre mediante `tipologia_de`, como el recuento de soluciones. Sin tipo, se exportan sus capas; sin ambas cosas, se explica. Seis filas del DB-HR enlazan a Fachada |
| 006 | Cada recinto lleva su identidad, unidad y uso deducido sin sustituir el declarado. A–D contienen dos recintos cada una. Los subtotales incluyen el grupo sin asignar y conservan las superficies medidas por la cara interior |
| 007 | Alturas descendentes de 0 y 3 m, ascendentes de 0 m. Comparten las fórmulas que usan SI 3 e instalaciones. `por_planta` es `null` con motivo: el cálculo no genera esa tabla |
| 008 | Demandas de 42 y 168 l/día a 60 °C, sin pérdidas, y ocupaciones equivalentes de 1,5 y 6 personas. Desglose de viviendas y dormitorio supuesto identificados |
| 004 y 005 | Contrato y fragmento relleno validado de las claves ya existentes de huecos y fuego. No se añaden campos ni se atribuyen prestaciones a los modelos de prueba |

`datos_calculo` recoge los valores durante la evaluación existente. No se
analizan cifras redactadas ni se crea otro motor normativo. El llamador normal
de CUMPLIMIENTOCTE conserva su resultado; el expediente solicita además los
datos numéricos. La lectura continúa compartiendo un solo barrido por cálculo.

La vivienda sencilla aporta los doce valores mensuales de energía. **El DB-HR
no declara provincia ni altitud**: conserva la serie en `null`, con su motivo,
como su comprobación pendiente; no se le asigna Badajoz ni se modifica el modelo.
El porcentaje global de pérdidas no se convierte en un reparto mensual en kWh.
La centralización no declarada sigue `null`; el resultado explica el criterio
sin reducción que ya aplica el cálculo. Estas condiciones no se ocultan bajo
un valor cero.

### Recorridos de CUMPLIMIENTOCTE y EXPEDIENTEARQ antes y después

| Modelo | Comprobaciones en la base 72 | Comprobaciones en la 73 | Informe CTE completo | BC3 |
| --- | --- | --- | --- | --- |
| Vivienda sencilla | 59 | 59 | Idéntico, incluida la cabecera | Idéntico byte a byte |
| Edificio DB-HR | 56 | 56 | Idéntico, incluida la cabecera | Idéntico byte a byte |

La comparación de EXPEDIENTEARQ retira solo las adiciones autorizadas de C y
las claves de fecha, versión y huella de contenido: el resto coincide con la
referencia de la base 72, incluida `huella_modelo`. La prueba del informe usa
`cumplimiento.evaluar` y `lineas_texto`, las funciones de CUMPLIMIENTOCTE;
no presenta ese contraste de datos como una prueba manual adicional de interfaz.

Las comprobaciones de los dos ejemplos, incluidos sus textos, son idénticas
a las de la base. También se conserva el informe completo de la línea de
órdenes, incluida su cabecera: la edición autonómica pendiente se añade solo
al expediente, sin cambiar la lista de ediciones revisadas del informe CTE. Los dos BC3 también se conservan **byte a byte**, fijando la fecha,
versión y título en los escritores de comparación. Hay pruebas de conservación,
datos ausentes, serie mensual compartida, límites de exportación y ejemplos
repetidos. Evidencia: `docs/evidencias_v14973/C/contraste.json` y sus registros.

### Documentación y límites

- Contrato `/1` actualizado; acepta expedientes anteriores sin `datos_calculo`.
- Ejemplos `.arqexp`, DXF y generador conservados; fragmento de tipologías relleno
  separado de los modelos para no alterar su huella.
- Respuesta completa, con índice, estado, fecha y versión para las once solicitudes:
  `docs/SOLICITUDES_ARQBIM-CTEX_v1_respuesta.md`.
- 002, 006, 007 y 008: aportado, con los datos ausentes expresamente declarados.
- 001, 004 y 005: aportado en parte. Faltan el cotejo completo, el desglose de
  vidrio y marco y la justificación íntegra de fuego, respectivamente.
- 003, 009, 010 y 011: limitaciones a desarrollar, sin versión prevista. El
  expediente no incorpora propiedades por capa, total de plazas, resultados
  completos de instalaciones ni un vínculo de ruta/huella con el BC3.

Manual actualizado en Word, PDF y Markdown desde una sola fuente, con sus
99 figuras. Se mantiene un único PR para B y C, sin fusionar. La aceptación de
Windows y Linux está cerrada en la ejecución y el commit indicados; Claude revisa
e integra el PR.


## IngeCAD 0.8.3: primera comprobación posterior al encargo

La versión oficial 0.8.3 se publicó durante el cierre, en el commit
`383536be9f1b76920c63a2e69fb69c52da5f1dd9`. Sobre sus fuentes han pasado
39 pruebas dirigidas en Linux de opciones, temas, retirada del plugin,
ficha de cámara y ejemplos del expediente. No se cargó la biblioteca nativa
Rust: este ensayo no comprueba su lectura/escritura acelerada ni acredita una
compatibilidad completa con 0.8.3. La aceptación de este encargo sigue siendo
la solicitada con 0.8.2.1; no se ha sustituido silenciosamente su objetivo.

Para la adaptación siguiente interesa comprobar especialmente el guardado DWG
con datos BIM y registros de extensión, el guardado en segundo plano, las
operaciones nativas con Deshacer/Rehacer y las capas ocultas en referencias a
objetos. Las mejoras de imágenes/PDF y rendimiento descritas por IngeCAD son
resultados del anfitrión, no mediciones realizadas sobre nuestro plugin.
