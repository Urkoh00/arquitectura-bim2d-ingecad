# Informe de ARQBIM-CTEX v1.49.77-dev

31-12-2026 · Entrega limitada a A, B y C para revisión e integración de CLAUDEM.
Rama `codex/v1.49.77-dev`, base `ba060817b5c9214e8150589c0f9202f7464b12d0`.
Se incorpora por merge `faf5561` de `main`, sin rebase: solo cambia `AGENTS.md`
y `docs/COORDINACION_ECOSISTEMA.md`, con las reglas comunes v1.2 aprobadas.

## Estado de la entrega

Bloques A, B y C completados. Se usa la entrega parcial autorizada por el propietario:
D y E quedan fuera de este PR, con su alcance pendiente descrito más abajo.
Las pruebas locales y la matriz Windows/Linux se registran por separado: no se
da por superada una ejecución de CI que todavía no haya terminado.

Se leyó el cierre de la v1.49.76 facilitado por el propietario el 30-12-2026.
El SHA-256 de su dosier coincide con el cierre; sus 397 módulos coinciden con
la base Git. Las 16 pruebas de G1 a G8 y los menores pasan antes de intervenir.
No se repiten esas correcciones ni se modifican los módulos reservados.

## A. Guardas de arquitectura

`tests/guardas_arquitectura.py` inspecciona el código sin importar los anfitriones.
El inventario inicial, explícito y con motivo por entrada, está en
`tests/datos/v14977_guardas_iniciales.json`. Su SHA-256 se fija en la prueba;
no se regenera para admitir una dependencia nueva. Solo se puede retirar una
entrada mediante `RESUELTAS` y la prueba exige retirar las excepciones saneadas.

| Guarda | Excepciones iniciales | Excepciones al cerrar A | Estado |
|---|---:|---:|---|
| Geometría hacia módulos superiores | 6 | 6 | Publicación/traslado en C |
| Lecturas externas fuera de la ayuda acotada | 20 | 20 | Centralización en B |
| Símbolos privados entre módulos | 124 | 124 | Revisión de API en C |
| Campos y dimensiones de los esquemas | Declaraciones incompletas | 0 faltantes detectados | Corregido en A |
| Órdenes sin decisión de perfil | 0 | 0 | 87 nombres de órdenes 2D explícitos, además de MINIMO |
| Diferencias de provincias entre las tres tablas | 0 | 0 | Paridad comprobada |
| Firmas de más de doce parámetros | 12 | 12 | Aviso, sin bloqueo; contextos en E |

Se cubren importaciones relativas/absolutas y alias, métodos de las cámaras
construidas por su factoría, JSON y lecturas de rutas, constructores de registros,
fichas y valores iniciales de escaleras, rampas, ascensores y bajantes. La guarda
de campos distingue las claves principales de las anidadas y respeta el ámbito
del bucle que las escribe; no se amplía el esquema por un falso positivo del analizador.

La conversión de unidades mantiene el desplazamiento escalar de una carpintería
y el vector `grid_link.offset` del pilar mediante una declaración por contexto.
`tramo_armario` es texto. Se completan las dimensiones que faltaban: fijos,
sombras y segunda carpintería, pasamanos, zócalos, diámetro, núcleo, recorrido de
escalera y módulo de pavimento. El peto y los espesores anidados ya se escalaban:
se conservan. Los factores HE y sus magnitudes físicas propias no se convierten
como coordenadas o longitudes del dibujo.

Diferencia intencionada: los datos de exportación de un dibujo en milímetros
corrigen esas magnitudes antes omitidas. El dibujo de origen no se toca. En
metros no se cambia ningún motor de cálculo. Los contratos no cambian de versión.

Pruebas previas a corregir: 18 casos de declaración/conversión fallaron; el
recorrido de escalera y el diámetro se comprobaron también por separado antes
de añadir su declaración. Resultado local al cerrar A: **107 correctas**, con
las guardas, esquemas, regresiones previas de unidades, análisis estático y las
16 pruebas de Claude incluidas. Los registros completos se conservan fuera de
docs para respetar el tope de evidencias del encargo.

## B. Lectura, escritura y transacciones

Las veinte excepciones de lectura quedan retiradas. Biblioteca térmica,
catálogo constructivo, preferencias, BC3, procedencia revisada, CSV de tipos y
GML de parcela pasan por la ayuda acotada. También los metadatos de versión y
el clima MET. Los ZIP del catálogo se abren mediante un descriptor comprobado,
sin copiarlos enteros a memoria; sus miembros mantienen sus propios topes.
El JSON común y el lector de IngeTrazo rechazan claves duplicadas y también
el desbordamiento `1e999`. Una preferencia de tipo incorrecto no se convierte
en una ruta inventada. La procedencia conserva la huella de sus bytes originales.
La escritura sincroniza el temporal antes de sustituir el destino; si falla
fsync, permanece el archivo anterior y se retira el temporal.

PlanoMemoria y VistaArq conservan el diario completo tras un Rehacer fallido,
también sus bloques. SeguirCandados intenta todas las retiradas ante errores
de orden y encadena los fallos de restauración con la causa original. Se prueba
`do → undo → do`, así como fallos antes de reenlazar, a mitad y al componer el grupo.

Enter valida sin redondear el valor inicial. Los lógicos admiten espacios;
los cambios mal formados se rechazan con ValueError antes de indexarlos;
las preferencias de exportación solo se guardan tras el éxito. Las divisiones
por dimensiones degeneradas informan de la magnitud inválida y no inventan cero.
Las franjas sin representación se declaran con aviso. Retirar capas incompatibles
se avisa en el registro, la edición común y el panel de IngeTrazo.

Los eventos de BLOQUE, SOLAR y selección de cubierta capturan los errores de
orden previstos. El temporizador de cotas no reintenta una revisión fallida en
cada pulso. Las omisiones del lector de trazos son locales; detect_all limpia
sus avisos incluso al interrumpirse. El ayudante de desplegables devuelve False
y limpia una selección inexistente; no sustituye un tipo o una planta por el
primer elemento. Se conservan las elecciones predeterminadas explícitas que ya
trataban el caso negativo por su cuenta.

La limpieza de la vista previa de escalera usa los eventos públicos antes de
guardar y al terminar la regeneración. Un guardado durante el gesto recupera el
bloque original sin cambiar los datos; al cancelar, el anfitrión restaura su
instantánea y el plugin elimina el bloque sin uso. No se modifica el anfitrión.

Pruebas previas: 16 fallos de lectura/escritura, 8 de recuperación del diario,
24 de bordes, 2 de omisiones, 2 de vista previa y 4 de tipos de preferencia
reproducidos antes de sus respectivas correcciones. Resultado local conjunto
de cierre: **363 correctas, 3 omitidas**, en 64,63 s. Incluye las 16 de Claude,
lectores, fichas, memoria, vistas, cotas Qt y agarres de escalera. Los archivos
`B_cierre.log` y `B_cierre.xml` se entregan como evidencia; este resultado no
sustituye a la matriz completa de aceptación.

## C. Separación de capas y API pública

La geometría ya no importa servicios superiores: las seis excepciones iniciales
quedan resueltas. Las clases de elementos y la selección pura de datos viven en
`dominio/`, una capa que tampoco puede importar la geometría ni los anfitriones.
Se trasladan, sin duplicar algoritmos, las primitivas de secciones y perfiles,
línea quebrada, recorte de recubrimientos y límites de huecos. Los módulos
originales reexportan su API pública. El paquete de IngeTrazo incluye ambas capas
y carga sus datos por la identidad de su carpeta, sin importar IngeCAD.

La primera parte pasó **85 pruebas**, incluidas guardas, pureza de la copia
compartida, edición en IngeTrazo, pilares y recubrimientos.

La publicación de API retira **121 de las 124 dependencias privadas**. Los
consumidores importan el nombre público; su alias local puede seguir siendo
privado. Las funciones existentes se publican sin copiar el algoritmo: se
conserva temporalmente el nombre anterior y una prueba exige la identidad de
ambas referencias. Las cámaras usan su método público `imagen`, ya existente,
con el despacho a la proyección concreta. La versión se consulta con
`version_actual()` en el momento de producir el documento, sin copiar una
constante al importar: el banco puede fijar la versión del productor como antes.

La guarda de dependencias termina con **tres excepciones exactas**, justificadas
por la zona reservada del encargo:

| Consumidor | Proveedor y símbolo | Motivo para conservarla |
|---|---|---|
| `ruido_hr.py` | `cumplimiento._num` | El consumidor solo se puede modificar para D; esta sustitución corresponde a C. La API pública ya está disponible para su cambio posterior. |
| `cubiertas_huecos_modelo.py` | `cubiertas_huecos._cm` | El proveedor está reservado y no se cambia para publicar su símbolo. |
| `cubiertas_huecos_tools.py` | `cubiertas_huecos._cm` | Mismo proveedor reservado; se admite solo esta llamada y no todo el módulo. |

`tests/test_v14977_api_publica.py` exige exactamente esas tres entradas y un
motivo para cada una; cualquier otra dependencia sigue fallando. El inventario
inicial y su SHA-256 permanecen intactos. Antes de publicar la API fallaron 58
casos y pasaron 11; después pasan los 69, junto con análisis estático y manual
(73 correctas). La verificación conjunta con esquemas y guardas se registra en
`C_cierre.log` y `C_cierre.xml`: **144 correctas**.

El inventario anclado fija LF en `.gitattributes`. Se reprodujo una descarga
con `core.autocrlf=true`: sin la regla cambia la huella al convertirse a CRLF;
con la regla conserva exactamente el SHA-256 inicial. No se modifica la referencia
ni el valor esperado de la prueba. El contraste está en `C_transporte_inventario.json`.

Las reexportaciones de `primero` y `recortar_al_interior` figuran en `__all__`;
no se amplía `ruff_admitido.json`. El manual incluye la fila de la versión y
el estudio de coordinación queda retirado de la raíz, como solicita CLAUDEM.

### Excepciones al cerrar esta entrega

| Guarda | Iniciales | Finales |
|---|---:|---:|
| Capas | 6 | 0 |
| Lecturas externas | 20 | 0 |
| Símbolos privados | 124 | 3, justificadas en la tabla anterior |

Las listas iniciales completas se conservan al final del informe y en el
inventario anclado. `RESUELTAS` enumera las 121 llamadas retiradas, además de las
seis dependencias superiores y veinte lecturas; no admite excepciones nuevas.

## Verificación de aceptación

- Análisis estático y manual: los dos fallos comunicados se reprodujeron antes
  de corregirlos; después pasan sus cuatro pruebas, sin alterar referencias.
- C: 144 pruebas correctas de API, guardas, capas, esquemas, análisis estático y manual.
- La ejecución completa local se interrumpió al alcanzar el límite del disco
  de este entorno. Llevaba 1738 correctas y dos omitidas. No se cuenta como una
  batería completa ni se presenta su interrupción como fallo de producto.
- Esa ejecución produjo un fallo de la prueba de auxiliares con la opción local
  `tmp_path_retention_policy=failed`: al retirar carpetas de pruebas correctas,
  pytest reutiliza la misma ruta y el cargador conserva su módulo por carpeta.
  El caso se reproduce con esa opción; con la política normal pasan las 15
  pruebas del fichero. No se cambia el cargador ni se suprime la prueba. La
  matriz de aceptación usa la configuración normal del repositorio.
- La aceptación completa se comprueba en el PR mediante la matriz existente de
  GitHub: Windows/Linux, nativo 0/1, batería completa, IFC obligatorio, lentas y
  carga del instalable. Su estado y sus registros son evidencia separada de
  los resultados locales anteriores; no se anticipa su resultado.

El contraste de salidas del edificio de seis plantas se guarda aparte. Sus
tiempos, tomados mientras había otras pruebas en marcha, no se usan como una
comparación de rendimiento.

### Coordinación de la batería paralela

La matriz de `8315678` completa Linux con y sin motor nativo. En Windows sin
motor nativo termina con 7249 correctas, seis omitidas y dos errores al construir
el paquete de las pruebas R43. El mensaje de `CalledProcessError` no mostraba
la salida capturada; ahora el montaje de esa prueba informa stdout y stderr,
manteniendo el requisito de retorno cero.

Se reproduce además un fallo de la agrupación: xdist cambia `dist` a `no` en el
trabajador y conserva la selección en `loadgroup`. El hook anterior retornaba
antes de marcar, permitiendo varios constructores del mismo ZIP en paralelo.
Una prueba con dos trabajadores reales demuestra dos escritores antes y uno
después. El hook usa la señal del trabajador y marca antes de componer los
identificadores de xdist. No se suprime ni se rebaja ninguna prueba.

La comprobación conjunta del empaquetado con cuatro trabajadores pasa sus
14 pruebas. La matriz de `2261d6d` termina en las cuatro combinaciones con
7251 correctas, seis omitidas y un fallo: la guarda UTF-8 detecta que la prueba
nueva de agrupación no pasaba `-X utf8` al Python hijo. Se reproduce localmente
(un fallo y dos correctas) y se corrige la llamada, sin modificar la guarda.
Después pasan juntas sus cuatro pruebas, incluida la agrupación real de xdist.
Se repite la matriz completa con esta corrección. Las seis omisiones corresponden
a entradas externas no aportadas, como catálogos reales y un contrato limpio del
productor; no se presentan como casos comprobados.

La repetición de `12d6f2b` completa Linux sin motor nativo, pero el recorrido
`--designar` de Linux con motor nativo termina con señal -11 al abrir CUBEDIT.
El artefacto conserva la traza: `procesar_eventos → abrir → examinar`, tras
47 casos y nueve avisos; no identifica por sí sola el origen último del cierre.
La plataforma Qt `offscreen` usada por ese recorrido avisa de que no admite
QOpenGLWidget. Una comprobación independiente confirma contexto inválido sin
servidor X y contexto válido OpenGL 4.5 con X y renderizado por software.

El recorrido Linux pasa a Xvfb/xcb y exige una plataforma compatible y un contexto
válido; las pruebas unitarias mantienen offscreen. Se registra la plataforma y
el contexto en cada JSON de opciones. La nueva prueba rechaza offscreen antes
de abrir MainWindow: falla con la ayuda anterior y pasa con la comprobación.
La secuencia de cuatro órdenes que precede al cierre completa localmente sus
47 comparaciones con xcb y contexto válido. Esto no sustituye la repetición de
la matriz ni permite declarar resuelto el cierre antes de que termine.
El modo de selección completo pasa sus 146 comparaciones en los cuatro grupos.
La comprobación conjunta del modo, el rechazo de plataforma, UTF-8, análisis
estático y manual pasa nueve pruebas, también separando DISPLAY de las unitarias.
En CI, `e5563aa` no llega a los recorridos Linux: Qt no puede cargar xcb, aunque
libxcb-cursor0 está instalada. Se completa la dependencia directa libX11-xcb y
se añade una comprobación inicial de las bibliotecas enlazadas y del contexto
OpenGL, antes de la batería. Las trazas de carga de Qt se conservan en los hijos
del recorrido. La comprobación local rechaza offscreen y acepta xcb; pasan las
siete pruebas de UTF-8, análisis estático y manual. Los resultados nuevos de CI
se mantienen separados de esas comprobaciones locales.
La comprobación inicial de `aa867be` identifica el faltante real en Linux:
`libxcb-shape.so.0`. Se añade libxcb-shape0 a la preparación del ejecutor. No se
suprime la comprobación del enlazado ni la exigencia de contexto OpenGL válido.

La matriz de `87e6818` completa Windows con motor nativo: 7253 correctas y seis
omitidas, siete IFC obligatorias, trece lentas y la carga del instalable con 84
copias verificadas. Windows sin motor nativo da 7252 correctas, seis omitidas y
un cierre nativo 0xC0000409 sin diagnóstico en la apertura del DXF sencillo.
No se declara corregido ni se atribuye al plugin o al anfitrión sin evidencia.

Se aísla la apertura sin cambiar el código del plugin en la rama de diagnóstico
`codex/diagnostico-ventanas-v14977` (ejecución 53069240162). Diez repeticiones de
DXF/DWG dan veinte casos correctos con offscreen y veinte con la plataforma
Windows y OpenGL por software; no hay omisiones y el cierre no se reproduce.
La plataforma Windows proporciona un contexto válido. El ensayo no identifica
la causa del cierre inicial ni permite presentarlo como resuelto.

Los dos recorridos que muestran MainWindow, opciones y apertura, pasan a usar
el mismo entorno de ventanas: xcb con X en Linux y windows con OpenGL por
software en Windows. Las unitarias conservan offscreen. La apertura registra
su último paso y exige el contexto válido cuando CI configura la plataforma.
Las huellas del dibujo, el reactor y Deshacer/Rehacer mantienen las mismas
comprobaciones. La prueba nueva falla con la ayuda anterior por no registrar
el contexto y pasa con la ayuda actual. Son cambios de aceptación, sin modificar
el núcleo del plugin ni los anfitriones.
La comprobación conjunta local, con nativo 0 y contexto xcb válido, supera once
pruebas: opciones de selección, apertura DXF/DWG, rechazo de offscreen, UTF-8,
análisis estático y manual. Mantiene las 146 comparaciones del modo de selección.
Los procesos del ensayo usan selectores de archivo Qt: el selector nativo de
Windows puede bloquear los QTimer usados para registrar y cerrar diálogos.
Se mantienen los selectores y la prohibición de diálogos en las variantes con
guion; esta configuración pertenece exclusivamente a los procesos de prueba.

### Aplicación de las reglas comunes v1.2

Se conserva MEDICIONESARQ como exportación permanente sin valorar. Comprobar la
coherencia del dato recibido y avisar está permitido; sustituir el dato de su
dueño no. No se añade código compartido ni se modifica otro repositorio. La
incorporación de `ARQ_Origen` al IFC y la ampliación de los datos sintéticos
comunes se tratan como trabajo separado: no forman parte del cierre A–C ni se
presentan aquí como realizadas.

## Medición de partida

Se utiliza una copia separada e intacta de la v1.49.76. Cada repetición abre el
mismo DXF en otro proceso. El contador y la normalización de UUID, fecha y versión
del productor son los del banco existente. Se conservan las magnitudes sin redondear.
En seis plantas las ocho operaciones terminan tres veces con resultado determinista.
El caso mayor tiene doce plantas: 1200 muros, 624 carpinterías y 504 recintos;
se compone con los mismos constructores, sin ampliar la validación del generador
original limitado a seis. La tabla muestra únicamente la medición de partida;
**no hay un resultado «después» ni una mejora de rendimiento atribuida a este PR**.
Los datos originales están en `antes_6.json` y `antes_12.json`, en las evidencias.

| Orden | Antes, 6 plantas (s) | Antes, 12 plantas (s) | Después |
|---|---:|---:|---|
| Regenerar | 4,119940119 | 9,968073501 | No ejecutado: D pendiente |
| CUMPLIMIENTOCTE | 19,455852644 | 39,743790687 | No ejecutado: D pendiente |
| EXPEDIENTEARQ | 23,879616245 | 46,503925180 | No ejecutado: D pendiente |
| Mediciones | 14,026093643 | 24,583855259 | No ejecutado: D pendiente |
| IFC | 13,421227590 | 26,303464843 | No ejecutado: D pendiente |
| IGZ | 29,548364562 | 52,328700887 | No ejecutado: D pendiente |
| Vistas | 14,630736580 | 26,843202475 | No ejecutado: D pendiente |
| Validar | 15,285366528 | 28,244300921 | No ejecutado: D pendiente |

Son medianas de tres repeticiones, presentadas con nueve decimales; los archivos
originales conservan los tiempos medidos. Este formato de tabla no altera datos
del modelo ni sustituye la comparación de salidas que exige D.

## Pendientes

- **D completo:** ámbitos de lectura por orden y cachés acotadas a su ejecución;
  validación/indexación de cubiertas; caché de previsualizaciones por revisión;
  índice de emparejado energético; lecturas de entidades de ruido y pluviales.
  Falta medir después y demostrar igualdad de `.arqexp`, IFC, BC3 y comprobaciones.
- **E completo:** contextos de las firmas largas; guía vigente e historial sin
  pérdida; limpieza del registro y código muerto; tolerancias y edición; huella
  topológica y caché de miniaturas en IngeTrazo. La publicación de la API de C no
  se presenta como cumplimiento de esas tareas.
- **Curvas3DTool:** estudio y propuesta de las dos representaciones, dentro de E.
  No se modifica la herramienta.
- No se generan Word/PDF: el encargo encarga su generación a Claude únicamente
  si lo solicita el propietario. El Markdown sí contiene las novedades.

D y E no se han empezado para evitar otra entrega con bloques incompletos. No
se modifica la zona reservada, el contrato de otro programa ni los anfitriones.
El estudio de coordinación está en el Proyecto y en su entrega independiente.

## Listas iniciales de excepciones

Las listas finales se obtienen restando exclusivamente las entradas resueltas.
Al cerrar A–C solo quedan las tres llamadas privadas enumeradas arriba. Las
listas que siguen describen la base y no se regeneran con el resultado nuevo.

### Capas

- `arquitectura_ingecad/geom/bands.py → arquitectura_ingecad.recubrimientos_pilar`: Dependencia superior heredada; se extrae su parte pura en el bloque C.
- `arquitectura_ingecad/geom/bands.py → arquitectura_ingecad.sections`: Dependencia superior heredada; se extrae su parte pura en el bloque C.
- `arquitectura_ingecad/geom/solids.py → arquitectura_ingecad.openings`: Dependencia superior heredada; se extrae su parte pura en el bloque C.
- `arquitectura_ingecad/geom/vistas.py → arquitectura_ingecad.clases_mobiliario`: Dependencia superior heredada; se extrae su parte pura en el bloque C.
- `arquitectura_ingecad/geom/vistas.py → arquitectura_ingecad.incidencias_ejecucion`: Dependencia superior heredada; se extrae su parte pura en el bloque C.
- `arquitectura_ingecad/geom/vistas.py → arquitectura_ingecad.vistas_quebrada`: Dependencia superior heredada; se extrae su parte pura en el bloque C.

### Lecturas

- `arquitectura_ingecad/bc3.py → leer → ruta.read_bytes()`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/biblioteca_termica.py → cargar → json.loads(origen.read_text(encoding='utf-8'))`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/biblioteca_termica.py → cargar → origen.read_text(encoding='utf-8')`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/bim_export.py → salida_preferida → _ruta_preferencia().read_text(encoding='utf-8')`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/bim_export.py → salida_preferida → json.loads(_ruta_preferencia().read_text(encoding='utf-8'))`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/catalogo_constructivo.py → cargar → json.loads(origen.read_text(encoding='utf-8'))`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/catalogo_constructivo.py → cargar → origen.read_text(encoding='utf-8')`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/clima_referencia.py → carpeta → json.loads(ruta_config().read_text(encoding='utf-8'))`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/clima_referencia.py → carpeta → ruta_config().read_text(encoding='utf-8')`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/clima_referencia.py → clima → ruta.read_text(encoding='latin-1')`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/diagnostico.py → _metadatos_extension → ruta.read_text(encoding='utf-8-sig')`: Metadatos del paquete de extensión instalado, no un dibujo; se revisa el tope en B.
- `arquitectura_ingecad/entrada_revisada.py → cargar_procedencia → json.loads(contenido, object_pairs_hook=_objeto_sin_duplicados)`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/entrada_revisada.py → cargar_procedencia → ruta.read_bytes()`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/mediciones.py → ruta_base → json.loads(ruta_config().read_text(encoding='utf-8'))`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/mediciones.py → ruta_base → ruta_config().read_text(encoding='utf-8')`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/parcelario_ficha.py → formulario.al_importar → archivo.read()`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingecad/plantagen_lectura.py → leer → json.loads(texto, object_pairs_hook=_objeto_sin_duplicados, parse_constant=_constante_no_valida)`: El lector ya limita los bytes; su JSON estricto se centraliza en lectura_acotada.
- `arquitectura_ingecad/version_ingetrazo.py → detectar → ruta.read_text(encoding='utf-8-sig')`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingetrazo/arquitectura_bim.py → read_contract → Path(path).read_text(encoding='utf-8')`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.
- `arquitectura_ingetrazo/arquitectura_bim.py → read_contract → json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=reject)`: Lectura existente que debe canalizarse por lectura_acotada en el bloque B.

### Símbolos privados

- `arquitectura_ingecad/accesibilidad_sua9.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/acs_he4.py → arquitectura_ingecad.cumplimiento → _cuantos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/acs_he4.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/aparcamiento_cte.py → arquitectura_ingecad.cumplimiento → _cuantos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/aparcamiento_cte.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/ayuda.py → arquitectura_ingecad → _VERSION`: Versión del productor del paquete y punto de entrada del empaquetador; solo se lee.
- `arquitectura_ingecad/biblioteca_termica.py → arquitectura_ingecad.parameters_arq → _normaliza_zona`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/cabinets.py → arquitectura_ingecad.openings → _jambs`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/conversion_curves.py → arquitectura_ingecad.convert_tools → _pieces`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/conversion_curves.py → arquitectura_ingecad.convert_tools → _segments`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/conversion_curves.py → arquitectura_ingecad.vendor.walldetect → _gap_kind`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.geom.spaces → _inside`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.vendor.walldetect → _add`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.vendor.walldetect → _contiguous`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.vendor.walldetect → _cross_pt`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.vendor.walldetect → _dot`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.vendor.walldetect → _mul`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.vendor.walldetect → _pairs`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.vendor.walldetect → _perp`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.vendor.walldetect → _sub`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_evidence.py → arquitectura_ingecad.vendor.walldetect → _unit_v`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_openings.py → arquitectura_ingecad.vendor.walldetect → _add`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_openings.py → arquitectura_ingecad.vendor.walldetect → _dot`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_openings.py → arquitectura_ingecad.vendor.walldetect → _gap_kind`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_openings.py → arquitectura_ingecad.vendor.walldetect → _len`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_openings.py → arquitectura_ingecad.vendor.walldetect → _mul`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_openings.py → arquitectura_ingecad.vendor.walldetect → _perp`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_openings.py → arquitectura_ingecad.vendor.walldetect → _sub`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_openings.py → arquitectura_ingecad.vendor.walldetect → _unit_v`: Adaptador existente del proveedor: se revisa su API sin duplicar la geometría.
- `arquitectura_ingecad/conversion_plan.py → arquitectura_ingecad.convert_tools → _flatten`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/conversion_plan.py → arquitectura_ingecad.convert_tools → _on_a_wall`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/conversion_plan.py → arquitectura_ingecad.convert_tools → _pieces`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/conversion_plan.py → arquitectura_ingecad.convert_tools → _segments`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/conversion_ranges.py → arquitectura_ingecad.convert_tools → _segments`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/cotas_exteriores.py → arquitectura_ingecad.cotas → _StyleCommand`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/cotas_exteriores.py → arquitectura_ingecad.geom.spaces → _inside`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/cubiertas_cad.py → arquitectura_ingecad.cubiertas_huecos_cad → _en_dibujo`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/cubiertas_huecos_modelo.py → arquitectura_ingecad.cubiertas_huecos → _cm`: El módulo propietario está reservado; requiere una API posterior autorizada.
- `arquitectura_ingecad/cubiertas_huecos_tools.py → arquitectura_ingecad.cubiertas_huecos → _cm`: El módulo propietario está reservado; requiere una API posterior autorizada.
- `arquitectura_ingecad/cumplimiento.py → arquitectura_ingecad.planta_recintos → _ascensores`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/cumplimiento_tools.py → arquitectura_ingecad → _VERSION`: Versión del productor del paquete y punto de entrada del empaquetador; solo se lee.
- `arquitectura_ingecad/datos_cte_tools.py → arquitectura_ingecad.bim_dialogs → _dialog`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/defensas.py → arquitectura_ingecad.geom.solids → _a_absolutas`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/defensas.py → arquitectura_ingecad.geom.solids → _desplazar`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/defensas.py → arquitectura_ingecad.geom.solids → _origen_local`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/defensas.py → arquitectura_ingecad.geom.solids → _snap`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/defensas.py → arquitectura_ingecad.geom.solids → _spec_local`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/element_sheets.py → arquitectura_ingecad.bim_dialogs → _dialog`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/element_sheets.py → arquitectura_ingecad.bim_dialogs → _spin`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/escaleras.py → arquitectura_ingecad.escaleras_trazado → _linea`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/exchange.py → arquitectura_ingecad → _VERSION`: Versión del productor del paquete y punto de entrada del empaquetador; solo se lee.
- `arquitectura_ingecad/expediente.py → arquitectura_ingecad → _VERSION`: Versión del productor del paquete y punto de entrada del empaquetador; solo se lee.
- `arquitectura_ingecad/expediente.py → arquitectura_ingecad.parameters_arq → _raw`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/expediente.py → arquitectura_ingecad.superficies → _acumular`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/expediente.py → arquitectura_ingecad.superficies → _subtotales_vacios`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/ficha_procedimiento_simplificado.py → arquitectura_ingecad → _VERSION`: Versión del productor del paquete y punto de entrada del empaquetador; solo se lee.
- `arquitectura_ingecad/fotovoltaica_he5.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/geom/curved_drafting.py → arquitectura_ingecad.geom.drafting → _add`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/geom/curved_drafting.py → arquitectura_ingecad.geom.drafting → _cross`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/geom/curved_drafting.py → arquitectura_ingecad.geom.drafting → _dot`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/geom/curved_drafting.py → arquitectura_ingecad.geom.drafting → _mul`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/geom/curved_drafting.py → arquitectura_ingecad.geom.drafting → _sub`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/geom/spaces.py → arquitectura_ingecad.geom.polygon → _interior_probe`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/grid_tools.py → arquitectura_ingecad.grids → _xdata`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/guias_tools.py → arquitectura_ingecad.guias → _llano`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/habitabilidad.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/he_limites_espacio.py → arquitectura_ingecad.he_global_modelo → _atravesar`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/he_limites_espacio.py → arquitectura_ingecad.he_global_modelo → _cortar`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/he_limites_espacio.py → arquitectura_ingecad.he_global_modelo → _dentro`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/he_limites_espacio.py → arquitectura_ingecad.he_global_modelo → _huella_solidos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/he_limites_espacio.py → arquitectura_ingecad.he_global_modelo → _solapan`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/he_limites_espacio.py → arquitectura_ingecad.he_global_modelo → _solidos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/he_limites_espacio.py → arquitectura_ingecad.he_global_modelo → _tramos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/ifc_directo.py → arquitectura_ingecad.mediciones → _elemento`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/ifc_energia.py → arquitectura_ingecad.geom.solids → _fix_tjunctions`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/iluminacion_he3.py → arquitectura_ingecad.cumplimiento → _cuantos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/iluminacion_he3.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/iluminacion_tools.py → arquitectura_ingecad.iluminacion_datos → _corto`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/incendio_bomberos.py → arquitectura_ingecad.cumplimiento → _cuantos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/incendio_bomberos.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/incendio_fachadas.py → arquitectura_ingecad.cumplimiento → _cuantos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/incendio_fachadas.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/incendio_instalaciones.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/incendio_si.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/incendio_zonas.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/isometrias.py → arquitectura_ingecad.alzados_edificio → _puntos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/legacy_tools.py → arquitectura_ingecad → _VERSION`: Versión del productor del paquete y punto de entrada del empaquetador; solo se lee.
- `arquitectura_ingecad/linea_archivos.py → arquitectura_ingecad → _VERSION`: Versión del productor del paquete y punto de entrada del empaquetador; solo se lee.
- `arquitectura_ingecad/mediciones.py → arquitectura_ingecad → _VERSION`: Versión del productor del paquete y punto de entrada del empaquetador; solo se lee.
- `arquitectura_ingecad/memoria_modelo.py → arquitectura_ingecad.biblioteca_termica → _plano`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/muros_edicion.py → arquitectura_ingecad.geom.drafting → _cross`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/muros_recintos.py → arquitectura_ingecad.geom.spaces → _perimeter`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/parcelario_ficha.py → arquitectura_ingecad.bim_dialogs → _dialog`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/particiones_he.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/perspectiva_edicion.py → arquitectura_ingecad.geom.perspectiva.Camara → _imagen`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/perspectiva_edicion.py → arquitectura_ingecad.geom.perspectiva.CamaraParalela → _imagen`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/preseleccion_tools.py → arquitectura_ingecad.catalogo_constructivo → _crear_tipo`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/radon_hs6.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/rampas.py → arquitectura_ingecad.rampas_trazado → _en_arco`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/rampas.py → arquitectura_ingecad.rampas_trazado → _rect_orientado`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/rampas_pasamanos.py → arquitectura_ingecad.escaleras_pasamanos → _sin_alineados`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/rampas_pasamanos.py → arquitectura_ingecad.escaleras_pasamanos → _tubo`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/rayo_sua8.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/registro_ordenes.py → arquitectura_ingecad → _VERSION`: Versión del productor del paquete y punto de entrada del empaquetador; solo se lee.
- `arquitectura_ingecad/roundtrip_model.py → arquitectura_ingecad.exchange → _filling`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/roundtrip_model.py → arquitectura_ingecad.exchange → _proteccion`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/roundtrip_model.py → arquitectura_ingecad.exchange → _sombras_fijas`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/ruido_hr.py → arquitectura_ingecad.cumplimiento → _num`: El módulo está reservado salvo el barrido del bloque D; esta dependencia se conserva.
- `arquitectura_ingecad/saneamiento_cte.py → arquitectura_ingecad.cumplimiento → _cuantos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/saneamiento_cte.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/seguridad_sua.py → arquitectura_ingecad.cumplimiento → _cuantos`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/seguridad_sua.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/slabs.py → arquitectura_ingecad.geom.regiones → _crosses`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/slabs.py → arquitectura_ingecad.geom.solids → _snap`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/space_envelope.py → arquitectura_ingecad.geom.solids → _a_absolutas`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/space_envelope.py → arquitectura_ingecad.geom.solids → _origen_local`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/space_envelope.py → arquitectura_ingecad.geom.solids → _snap`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/space_envelope.py → arquitectura_ingecad.geom.spaces → _perimeter`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/superficies.py → arquitectura_ingecad.superficies_calculo → _hull`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/tipologias_tools.py → arquitectura_ingecad.bim_dialogs → _dialog`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/unidades_tools.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/ventilacion_hs3.py → arquitectura_ingecad.cumplimiento → _num`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/vistas_estado.py → arquitectura_ingecad.geom.vistas → _recortar`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.
- `arquitectura_ingecad/wall_tools.py → arquitectura_ingecad.muros_edicion → _EPS`: Dependencia privada heredada; se publica o se sustituye por su API pública en C.

### Firmas largas

- `arquitectura_ingecad/architectural_v10.py → edit_wall`: 26 parámetros.
- `arquitectura_ingecad/conversion_plan.py → _conversion_detectar_tramos`: 15 parámetros.
- `arquitectura_ingecad/conversion_plan.py → _conversion_emitir`: 23 parámetros.
- `arquitectura_ingecad/conversion_plan.py → _conversion_leer_fuentes`: 21 parámetros.
- `arquitectura_ingecad/fichas_carpinteria_lectura.py → actualizar_carpinteria`: 68 parámetros.
- `arquitectura_ingecad/fichas_carpinteria_lectura.py → cambiar_clase_carpinteria`: 16 parámetros.
- `arquitectura_ingecad/fichas_carpinteria_lectura.py → cambiar_referencia_carpinteria`: 15 parámetros.
- `arquitectura_ingecad/fichas_carpinteria_lectura.py → elegir_tipo_carpinteria`: 47 parámetros.
- `arquitectura_ingecad/fichas_carpinteria_lectura.py → leer_carpinteria`: 55 parámetros.
- `arquitectura_ingecad/geom/esqueleto_cubierta.py → _iterar_frentes`: 16 parámetros.
- `arquitectura_ingecad/incendio_instalaciones.py → dotacion`: 14 parámetros.
- `arquitectura_ingecad/muros_recintos.py → create_space`: 14 parámetros.
