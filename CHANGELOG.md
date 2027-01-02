# Historial de ARQBIM-CTEX (antes «Arquitectura») para IngeCAD (EXPERIMENTAL)

## 1.49.78-dev — 02-01-2027 (revisada e integrada por CLAUDEM)

- Cada hueco del IFC directo lleva `Qto_OpeningElementBaseQuantities` con ancho y alto
  declarados, área y profundidad del anfitrión o del nicho, sin redondeos; el volumen
  se omite. `docs/EXPORTACIONES_v1.md` explica la longitud del eje frente a la del
  muro resuelto (`GrossFootprintArea / Width`). Juego común regenerado.
- `scripts/dividir_auditoria.py`: la AUDITORIA se entrega también en partes, con índice y SHA-256.

- El IFC directo identifica el dibujo mediante `ARQ_Origen` en `IfcProject`:
  huella del modelo compartida con EXPEDIENTEARQ, generador y esquema del expediente.
  EXPORTARBIM y la API usan el mismo cálculo; no cambian los GlobalId ni el `.arqbim`.
- Juego común de once casos IFC y `.arqexp`, inventados y reproducibles, con cantidades
  por GlobalId y función, superficies, ausencias, estados y entradas dañadas. Menos de
  1 MiB; cada programa los lee con su código y conserva los datos sin modificarlos.
- Lecturas compartidas dentro de la orden, sin conservar consultas entre dibujos;
  previsualizaciones de PILAR y MOVERCARP reutilizadas por revisión. Los cambios
  de cota, edición, Deshacer y Rehacer mantienen su comportamiento.
- Índices de cajas y emparejado energético, con validación única al resolver
  cubiertas. Las dieciséis salidas del banco de seis y doce plantas y sus
  entidades finales conservan exactamente las huellas de la línea de partida.
- Contextos explícitos de fichas y conversión, guía vigente con historial íntegro,
  cuatro firmas largas justificadas y formateo en un commit separado.
- Crear similar conserva la albardilla; los recintos reconocen contornos cíclicos;
  las tipologías duplicadas se numeran y Deshacer de parcelas conserva XDATA ilegible.
  Espesores decimales sin truncar y tolerancias documentadas.
- Huella de reimportación sensible a la topología y límites de memoria y disco
  para miniaturas. Incorporadas las reglas de coordinación v1.3 mediante merge.

## 1.49.77-dev — 31-12-2026 (revisada e integrada por CLAUDEM)

- Guardas AST de capas, lecturas y símbolos privados: inventario inicial explícito,
  con motivos y huella fija; las excepciones solo pueden retirarse.
- Perfil decidido para todas las órdenes y paridad de provincias de las tres
  tablas climáticas; las firmas de más de doce parámetros avisan sin bloquear.
- Esquemas completos para los campos que escriben los constructores y fichas.
  Longitudes y puntos disjuntos; el vínculo de un pilar a sus ejes conserva su vector.
- Conversión desde milímetros: fijos, sombras, segunda carpintería, pasamanos,
  zócalos, diámetro de bajantes, núcleo y recorrido de escaleras y módulo de
  pavimento se convierten como medidas físicas. Los factores HE y los conteos no cambian.
- Lecturas con topes y JSON estricto también en preferencias y en IngeTrazo;
  el catálogo ZIP se abre desde disco. Escritura atómica con sincronización del temporal.
- Rehacer fallido conserva el diario de planos y vistas; los candados intentan
  todas sus retiradas. Enter mantiene la precisión de los valores iniciales.
- Mejor diagnóstico de datos y selecciones inválidos; los errores de cotas no
  se repiten en cada pulso. La vista previa de escalera se retira al guardar o cancelar.
- Geometría y dominio sin dependencias de servicios superiores. API pública
  compartida y consumidores actualizados, con tres llamadas reservadas justificadas.
- Rendimiento (D) y mantenibilidad general (E) pendientes de una entrega posterior;
  no se atribuyen mejoras de tiempo a esta propuesta.


## 1.49.76-dev — 30-12-2026

Hallazgos verificados de la auditoría de Google AI Studio sobre la v1.49.75 (`VERIFICACION_auditoria_Google_v1.49.75-dev`).

- IngeTrazo: editar una carpintería actualiza también su segunda carpintería (`-doble`) y sus sombras fijas (lamas, aletas, toldo). Lo que la propuesta ya no trae queda marcado como pendiente, no desfasado.
- Ancho bloqueado con Tab de una puerta con fijos laterales: se descuentan los fijos, como al dibujarla.
- Paleta: un tipo de muro sin orden de capas no recibe «cara dibujada» (R29-E). El muro tampoco conserva el orden del tipo anterior: `edit_wall(orden_capas='')` lo retira.
- Ficha de niveles: «Añadir nivel» con una fila seleccionada ya no lee una fila a medias.
- Sincronización tras una orden nativa: la regeneración se retira ante cualquier error, no solo ante ValueError.
- DB-HE: una puerta opaca con fijos acristalados no figura como «NO APLICA» en su ficha, en coherencia con qsol,jul.
- Cubierta: una pieza (ventana o buhardilla) guardada sin un dato que añada una versión posterior toma su valor inicial y se sigue leyendo. Una clave desconocida se rechaza con su nombre.
- DATOSCTE: la validación aplica los mismos mínimos y máximos que la ficha (por ejemplo, el 100 % de aporte solar).
- Perfiles: FUEGOARQ, CLASESSUA, ILUMINACIONARQ y UNIDADUSO pasan a «2D+BIM+Normativa».
- Menores: guarda en las opciones del anfitrión; el esqueleto de cubierta identifica los anillos por su posición; los límites de espacio del IFC comprueban la referencia escrita; la descarga de la biblioteca térmica se importa antes de sustituir la copia; aviso de un comentario STEP sin cerrar; el catálogo de niveles de la copia en metros va troceado; una medida de hueco ausente es un error de datos.

## 1.49.75-dev — 29-12-2026

Indicaciones 002 a 005 de la auditoría de Grok, verificadas por Claude.

- Sincronización tras una orden nativa: si los candados de cotas se contradicen después de regenerar, la regeneración se retira antes de avisar. IngeCAD no guarda un seguimiento que falla, y lo regenerado quedaba sin Deshacer. El aviso sale siempre, haya cubiertas o no, y explica que Deshacer retira el cambio nativo.
- Cubierta automática: rechaza con un mensaje claro los contornos de más de 500 lados antes de calcular el esqueleto, cuyo coste crece con el cubo de los lados.
- HEGLOBAL y CUMPLIMIENTOCTE: qsol,jul sigue tomando FF = 0,25 cuando no se declara la fracción de vidrio, como permite el DB-HE (Anejo A), pero lo indica en el alcance de la fila y en el informe, con el número de huecos. El estado no cambia.
- ifc_directo: la clave de los conjuntos de capas se escribe como tupla explícita, válida en cualquier versión de Python; una prueba impide volver a usar esa sintaxis de la 3.11.

## 1.49.74-dev — 29-12-2026 (revisada e integrada por Claude)

- IngeCAD 0.8.3 e IngeTrazo 0.6.6 anclados; matriz Windows/Linux con el motor nativo compilado y desactivado.
- Ida y vuelta DXF/DWG de los dos ejemplos reproducibles y seis plantas: identidad, datos BIM fragmentados, desborde XRECORD, parcela, marcos, niveles y parámetros; sin avisos de pérdida por entidades del plugin.
- Apertura real en segundo plano, primera orden, reactores y Deshacer/Rehacer; selección de bloques, referencias de capas ocultas y renombradas, geometría de muro/carpintería y orden de dibujo tras editar.
- Tabla de impacto de los 56 commits de IngeCAD; no cambia ninguna comprobación normativa.
- Esquema JSON público del expediente y contraste de huellas consecutivas; asignaciones `ARQ_Partidas` con función, sin cantidades de presupuesto.
- Contraste IFC/BC3 con `Decimal`, `ROUND_HALF_UP` y las precisiones de partes, dimensiones y cantidades del registro `~K`, solo dentro de la prueba.
- FICHAENERGIA y -FICHAENERGIA: HTML imprimible y CSV con datos, fuentes y ausencias del mismo modelo de envolvente que HEGLOBAL.
- Opción IFC energética, desactivada por defecto: límites de segundo nivel y prestaciones comunes desde el modelo HE, con control de cierre y áreas. Importación en programas de certificación pendiente del ensayo del propietario.
- CI sin duplicar push de rama y PR; evidencias tres días, instalable siete, construcción de entrega solo en main/etiquetas y Release con SHA-256 solo al etiquetar.

## 1.49.73-dev — 28-12-2026 (propuesta en revisión)

- Adaptación de los botones de opciones a IngeCAD 0.8.2.1 en el adaptador común:
  listas numeradas, estados de conmutadores y abreviaturas únicas.
- Rutas de entrada de valores de EJES, REJILLA y EDITAREJE; cierre de ARMARIOBIM
  y opciones dependientes del estado de RECINTO y CUMPLIMIENTOCTE.
- Retirada correcta del filtro del menú al desactivar el plugin.
- Contraste de validación de parcela e icono de perspectiva en temas claro y oscuro.
- CI anclada a IngeCAD 0.8.2.1 e IngeTrazo 0.6.6 y recorrido real de botones.

- EXPEDIENTEARQ: vínculo con las soluciones constructivas, identidad y unidad de los recintos, alturas de evacuación y demanda de ACS del cálculo existente; sin cambiar las comprobaciones ni el BC3.
- Edición de Habitabilidad identificada, con el cotejo completo pendiente. Ejemplos con identidades y fechas reproducibles, conservando sus DXF, y respuesta a las once solicitudes de MEMORIAS-CTEX.
- MUROPARALELO pide su distancia; FORJADO solo ofrece la clase antes de dibujar; BLOQUE separa sus medidas de las opciones y CURVAS3D muestra sus valores predeterminados sin botones falsos.

## 1.49.72-dev — 23-12-2026

- CUMPLIMIENTOCTE, EXPEDIENTEARQ y MEDICIONESARQ comparten un barrido de lectura por cálculo; el índice termina con la orden, también ante un error.
- `anfitrion.py` reúne los accesos opcionales a internos y filtros del anfitrión. La propuesta de API pública queda documentada para revisión, sin enviarla.
- Registro, fichas, interacción con muros y regeneración separados por responsabilidad. La validación de espesores y muros paralelos funciona sin Qt. Se conservan las órdenes y los textos.
- Auditorías y transformación de registros descompuestas en funciones por responsabilidad, contrastadas con referencias anteriores al cambio.
- Treinta criterios numéricos de 28 módulos reunidos en `geom/tolerancias.py` sin cambiar valores ni fusionar dominios; funciones compartidas con nombres públicos en español y alias internos.
- Guardia AST de los imports del código compartido y prueba de las propuestas de IngeTrazo sin ejecutar los imports del editor. Parametrizaciones preparadas para Pytest 10.
- Respaldo completo y clon de validación conservados, tras caracterizar su atomicidad y medir su coste. Estudio de errores de las aproximaciones térmicas y de captura, sin modificar esos motores.
- Medidas, huellas, pruebas y límites: `INFORME_v1.49.72-dev.md`.

## 1.49.71-dev — 23-12-2026

Auditoría externa de la 1.49.70 (dictamen único, con contraste del informe de Grok). Claude comprobó cada hallazgo contra el código; se corrigen los confirmados de prioridad P0, la deriva documental y las erratas.

- **Lecturas con tope** (`lectura_acotada.py`): ningún fichero de terceros se lee sin conocer antes su tamaño, ni se descomprime sin tope de salida. Un gzip o un ZIP pequeño y malicioso (una «bomba») ya no puede llenar la memoria al importar el catálogo térmico (`BIBLIOTECAHE importar`), el catálogo constructivo o una base BC3 en ZIP. El catálogo constructivo limita además cada miembro y la suma leída, y no sigue enlaces simbólicos al recorrer una carpeta.
- **Descarga del catálogo térmico** (`BIBLIOTECAHE descargar`): ya no apunta a la rama `master` del repositorio de origen, sino al commit `b836b1e` (el último que cambió el fichero, de 17-09-2020). Comprueba su SHA-256 antes de escribir nada, limita los bytes descargados y guarda la copia de forma atómica. Si el fichero no coincide, se conserva la copia anterior y se indica importar desde la Herramienta Unificada.
- **JSON estricto** en la biblioteca de tipologías, el JSON de plantas generadas y el `.arqcambios`: tope de tamaño, sin NaN ni infinitos, sin claves duplicadas y sin anidamiento que agote la pila.
- **ARQPARCELA** se guarda troceado en grupos de 200 caracteres ASCII, como el dato BIM principal; antes iba en un solo grupo, que el DXF limita a 255 bytes. Por decisión del propietario, el formato anterior no se lee: una parcela guardada así aparece sin datos y hay que volver a guardarlos.
- **Escrituras atómicas:** GML de la parcela, `.arqcambios` de IngeTrazo (antes con un temporal de nombre fijo) y BC3 de mediciones (que ya lo era, ahora con la ayuda común `escritura.abrir_atomico`, que admite bytes).
- **Erratas:** `setEnabled` sobrescrito en el diálogo de exportación BIM, «total» repetido en las opciones de cotas, «nueve apartados» en DATOSCTE (son diez), cabecera de `ruido_hr.py` desfasada, `DATA_KEY` y una errata en la guía del código. Los anexos R47 y R35 quedan marcados como históricos: sus huellas de PDF son las de su fecha y las vigentes están en `normativa_fuentes.py`.
- **No se cambia, por ser intencionado o ya documentado:** las modificaciones de escena de IngeTrazo fuera del historial (`_arq_virtuales.py`), el `round()` de `vendor/walldetect.py` (código de terceros que solo normaliza la entrada) y la caché de miniaturas (acotada por el catálogo).
- **Pendiente** (prioridades P1 a P3 del dictamen): reunir en un adaptador los cinco usos de internos de IngeCAD y Qt y proponer al anfitrión puntos de extensión oficiales; extender la lectura compartida a más recorridos; respaldo incremental; tabla única de tolerancias; y dividir los ficheros más grandes.
- Pruebas: `tests/test_v14971_auditoria.py`.

## 1.49.70-dev — 23-12-2026

Entrega de Codex (PR #2, rama `codex/v1.49.70-dev`), revisada e integrada por Claude. No cambia ninguna orden, opción, texto de ficha ni dato geométrico: las huellas de contenido de las ocho operaciones medidas coinciden antes y después, en una planta y en seis.

- **Lectura compartida por cálculo** (`indice_orden.py`, `calculos_orden.py`): cada cálculo de lectura recorre el dibujo una vez y comparte esa lectura con sus módulos. El índice vive solo mientras dura el cálculo, se libera al terminar (también si hay un error) y no se usa durante las escrituras. CUMPLIMIENTOCTE, EXPEDIENTEARQ y MEDICIONESARQ pasan por él sin cambiar sus motores.
- **Armarios:** el análisis de cada recinto ya no vuelve a recorrer el dibujo buscando frentes de armario; era el mayor coste.
- **Recorridos del dibujo en el edificio de seis plantas** (antes → después): CUMPLIMIENTOCTE 1297 → 11, EXPEDIENTEARQ 1816 → 16, MEDICIONESARQ 795 → 4, IFC e IGZ 532 → 1, ARQVALIDAR 1050 → 1, VISTASARQ 538 → 7 y regenerar muros 275 → 21. Los que quedan están en los motores reservados (`cumplimiento.py`, `expediente.py`, `planta_recintos.py`) o en las escrituras.
- **Excepciones silenciadas:** de las 25, siete registran ahora una incidencia de sesión (`incidencias_ejecucion.registrar`) y 18 explican en su línea por qué son esperadas.
- **Funciones complejas:** se dividen las cinco mayores (`carpentry_form`, `conversion_plan.analyse`, `_esqueleto` de cubiertas, `crear_herramientas` de vistas y `validate_contract` de IngeTrazo), con sus salidas de referencia guardadas antes. Quedan 44 por encima de 25, listadas en `INFORME_v1.49.70-dev.md`.
- **Pruebas:** edificio sintético de seis plantas (`tests/escenario_grande.py`) con cada elemento en su planta, marcado como `lenta` y fuera de la batería habitual (`python -m pytest -m lenta tests/test_v14970_escenario.py`); referencias de caracterización en `tests/referencias_v14970/`; banco de medida `scripts/medir_rendimiento.py`.

## 1.49.69-dev — 23-12-2026

Avisos de MEMORIAS-CTEX (23-12, 12:07). El encargo de Codex (deuda técnica) pasa a ser la 1.49.70-dev, sobre esta.

- **Planta en el BC3.** El aviso decía que todos los muros y recintos de los pisos salían en «Planta baja». La causa estaba en el generador de pruebas con el que se hizo el BC3 de ejemplo: creaba los elementos de los pisos con su cota, pero asignados a la planta baja con desfase. Un dibujo hecho con la planta activa no lo sufre. Ahora el generador asigna cada elemento a su planta (`escenario_v14928.nombre_de_planta`), y el ejemplo del DB-HR tiene dos plantas en el catálogo.
- **Aviso en MEDICIONESARQ** si la cota de un muro, pilar, forjado (su cara superior) o recinto cae en otra planta que la asignada, con la orden NIVELASIGNAR para corregirlo. Los huecos ya tomaban la planta de su cota.
- Comentario de `expediente._soluciones`: el recuento por tipología es de la 1.49.68, no de la 1.49.69.
- **Normativa** (aviso de MEMORIAS-CTEX, 12:49): la Parte I del CTE (14-06-2022) y la familia del DB-SE (DB-SE, SE-C, SE-F y SE-M de 20-12-2019; SE-AE de abril de 2009; SE-A de enero de 2008) tienen su edición registrada, según codigotecnico.org (`normativa_fuentes.EDICIONES_CITADAS`). No se cotejan con la huella de su PDF porque el plugin no usa sus tablas, y el texto lo dice. Solo la norma autonómica de habitabilidad queda sin edición.
- Ejemplos regenerados. Pruebas: `tests/test_v14969_plantas_en_mediciones.py` y `tests/test_v14969_avisos_memorias.py`.

## 1.49.68-dev — 23-12-2026

Avisos de MEMORIAS-CTEX (23-12, 11:25). El encargo de Codex pasa a ser la 1.49.69-dev.

- **Elementos por tipo:** el expediente contaba los elementos por el nombre guardado en el elemento, y los forjados y cubiertas con tipología asignada por identidad salían con 0 elementos. Ahora el tipo se resuelve igual que en las comprobaciones (`tipologias.tipologia_de`).
- **`validar` no se interrumpe** si `documento` es una lista o un objeto: lo devuelve como error. La normativa con `documento` que no es texto también es un error. Prueba de que no lanza con valores raros en cada ruta.
- **Ejemplos regenerados** (`ejemplo_v1.arqexp`, `ejemplo_v1_DBHR.arqexp`). El contrato dice con qué versión se generó cada uno y cuántas comprobaciones trae, y una prueba lo vigila.
- Pruebas: `tests/test_v14969_avisos_memorias.py`.

## 1.49.67-dev — 23-12-2026

DB-HR completo por la opción simplificada. La 1.49.66-dev es la entrega de Codex (ideas del plugin de maxQtu), integrada antes.

- **`hr_separacion_horizontal`** (tabla 3.3): forjados entre unidades de uso distintas, por la tabiquería del edificio (fábrica con apoyo directo, con bandas elásticas o entramado, con las condiciones de fachada 1H y 2H). Ruido de impactos (ΔLw) si debajo hay un recinto protegido. Entrevigado de poliestireno sin declarar: se supone, +4 dB de ΔLw (nota 4).
- **Valores entre paréntesis** de las tablas 3.2 y 3.3: los encuentros con recintos de instalaciones, de actividad y garajes ya no quedan sin comprobar. Las parejas de la nota (7) solo valen para garajes. Impactos de un recinto de actividad o instalaciones solo si está encima de uno protegido o habitable.
- **`hr_cubiertas_suelos`** (tablas 2.1 y 3.4): cubiertas planas (forjados de clase cubierta) e inclinadas sobre recintos protegidos, con el porcentaje en planta de sus ventanas de tejado, y forjados sin recinto dibujado debajo como suelos al aire exterior.
- **Fachadas a patio:** si toda la fachada de un recinto da a recintos exteriores llamados «patio», Ld 10 dBA menor (2.1.1).
- **Trasdosado por una cara:** 4 dBA más de mejora (3.1.2.3.4, 2).
- **`hr_reverberacion`** (2.2 y 3.2): αm mínimo del techo de aulas (sin y con butacas), restaurantes y comedores (expresiones 3.27 a 3.29), aulas y salas de más de 350 m³ NO APLICA, salas de conferencias al método general, y absorción ≥ 0,2 m²/m³ de las zonas comunes de residencial público, docente y hospitalario con puertas a recintos protegidos. Sale REVISAR: el plugin calcula lo que se pide y el técnico confirma el material.
- **Datos acústicos nuevos** en TIPOLOGIAS: trasdosado por una cara y condición 1H/2H en muros; entrevigado de poliestireno y RA,tr en forjados; RA,tr de las ventanas de tejado en cubiertas. Van en `prestaciones` del `.arqexp`.
- La fila `hr` queda solo para el ruido y las vibraciones de las instalaciones.
- Todas las tablas nuevas cotejadas con `comprobar_fuentes` (todas «bien»). Pruebas: `tests/test_v14967_ruido_hr_completo.py`.

## 1.49.66-dev — 23-12-2026

Encargo de ideas pendientes, inicialmente numerado 1.49.64; se adapta a la base acústica v1.49.65 (4cae613) por indicación del propietario. Claude revisa e integra.

- Proyecciones opcionales de otras plantas, con huella, capas propias y actualización deshacible; fuera del contrato y de las referencias de IngeTrazo.
- Prueba de conservación de notas manuales al actualizar vistas: el comportamiento existente ya las conserva.
- Ayuda con Ejecutar, doble clic y `-AYUDAARQ ejecutar ORDEN`, respetando los perfiles.
- `SELECCIONARQ` y variante textual: filtros de atributos y selección nativa, sin historial.
- Revisión informativa al preparar una hoja y en la impresión nativa, sin veto.
- Cotas de pendiente desde superficies reales y continuación de cadenas en una transacción. El barrido reutiliza COTAMUROS.
- Evaluación externa de esqueleto recto, sin integración ni dependencias nuevas en el núcleo. Manual ampliado con capturas propias.
- Revisión de Claude al integrar: el aviso de impresión se omite, sin excepción, si el cuadro del anfitrión cambia de disposición.

## 1.49.65-dev — 23-12-2026

Protección frente al ruido (DB-HR), etapas 1 y 2 del estudio del 23-12-2026. La 1.49.64-dev está encargada a Codex y se integrará encima.

- **Datos acústicos en las tipologías** (`acustica.py`, `tipo["acustica"]`): sistema (fábrica con apoyo directo, con bandas elásticas o entramado), masa y RA del elemento base, mejora ΔRA del trasdosado, RA,tr de fachadas, cubiertas y ventanas, RA de puertas y mejoras ΔLw y ΔRA de suelos flotantes y techos suspendidos, con su referencia. Se editan en `TIPOLOGIAS` y `-TIPOLOGIAS` (campos `ac_*`). Lo declarado prevalece sobre el catálogo; nunca se supone un dato.
- **DATOSCTE, pestaña Ruido:** Ld del mapa de ruido, o 60 dBA sin datos oficiales en área residencial (DB-HR, 2.1.1), y si domina el ruido de aeronaves (+4 dBA).
- **CUMPLIMIENTOCTE, opción simplificada** (`ruido_hr.py`), con las tablas 2.1, 3.1, 3.2 y 3.4 y los apartados 3.1.2.3.4.4 y 3.1.2.4 transcritos del DB-HR comentado de 20-12-2019 y cotejados con `comprobar_fuentes` (todas «bien»):
  - `hr_tabiqueria` (tabla 3.1);
  - `hr_separacion_vertical` (tabla 3.2, tipos 1, 2 y 3, según la tabiquería del edificio; las notas de los forjados se verifican con sus tipologías y las demás dejan REVISAR con su texto);
  - `hr_puertas` (30 dBA desde un recinto protegido, 20 dBA desde uno habitable en vivienda u hospital);
  - `hr_medianerias` (45 dBA);
  - `hr_fachadas` (por recinto protegido, con el porcentaje de huecos de su fachada vista desde dentro, esquinas incluidas, y la tabla 3.4).

  La clase del DB-HR de un recinto de vivienda se deduce de su uso si no está declarada, y se dice. Un uso que el DB-HR no regula da `hr_simplificada` NO APLICA. La fila `hr` sigue como NO COMPROBADO para la tabla 3.3, las cubiertas, los recintos de instalaciones o de actividad, la reverberación y el ruido de instalaciones.
- **Expediente `.arqexp`:** `prestaciones` añade `RA_tr_dBA`, `sistema_acustico`, `mejora_RA_dBA`, las mejoras de forjados, `masa_calculo_kg_m2` y `referencia_acustica`; `RA_origen` y `masa_origen` admiten `declarado`. Las filas `hr_*` van en `comprobaciones`. Se actualizan el contrato y el ejemplo (56 comprobaciones).
- Pruebas: `tests/test_v14965_ruido_hr.py`.

## 1.49.63-dev — 23-12-2026

- **Expediente `.arqexp`** (petición de MEMORIAS-CTEX): cada solución lleva `prestaciones`:
  - masa superficial: calculada con capas × densidad de la biblioteca térmica, o la declarada por el catálogo;
  - RA: solo el declarado; el plugin no lo calcula;
  - Lnw en forjados;
  - cada valor con su origen, o `null` con su motivo.

  Se actualizan el contrato y el ejemplo.
- **Tipos de muro del catálogo:** conservan la masa y el RA que declara el catálogo (`catalogo.masa_kg_m2`, `catalogo.RA_dBA`). Antes `normalise_type` los descartaba.
- **Auditoría independiente de Codex (v1.49.60): reservas A60-01 a A60-06, todas confirmadas y resueltas:**
  - **A60-01:** `huella_modelo` incluye el catálogo de niveles.
  - **A60-02:** nueva `huella_contenido` (SHA-256 de lo exportado sin `fecha` ni `generador`). Cambia cuando cambia un resultado por una fuente externa, como la biblioteca térmica. `validar` detecta un fichero editado a mano.
  - **A60-03:** los detalles conservan la identidad de rampas, escaleras y cualquier entidad BIM, no solo la de los cinco tipos térmicos.
  - **A60-04:** las entidades con datos BIM ilegibles se declaran en `incompletos` (bloque `entidades`) con su manejador y su capa.
  - **A60-05:** `validar` comprueba los tipos de cada clave, `generador`, las huellas y cada comprobación y su detalle. Devuelve errores, nunca excepciones.
  - **A60-06:** `EXPEDIENTEARQ` exige metros y no escribe nada si el dibujo está en otra unidad.

  Sus pruebas están en `tests/test_v14963_auditoria_codex_expediente.py`.
- **Manual (modelo nuevo, de Codex):** 50 capturas de fichas en 18 capítulos y un atlas. El PDF va en A4 con índice enlazado, marcadores y etiquetas, y el Word en A4 con márgenes fijos (`construir_manuales.configurar_papel_word`).

## 1.49.62-dev — 22-12-2026

Auditoría externa de la v1.49.60 («Aprobado con observaciones, 0 bloqueantes»):

- **011** — MEDICIONES: traer una partida sin grupo señalado, o una partida que ya no está asignada, da un aviso en el cuadro en lugar de un `IndexError`.
- **011** — Las lecturas de capas de `guias`, `wall_network`, `fases_tools` y `leyenda_cad` pasan por `capas_dxf`. Una prueba exige que toda lectura directa compruebe antes, en la misma línea, que la capa está en la tabla.
- **007** — SOLAR: un `ZeroDivisionError` de otro evaluador también se convierte en aviso. El de IngeCAD (`CalcError`) ya era un `ValueError`.
- **005** — `grids` usa `primero()`. En la extensión de IngeTrazo, la búsqueda de nivel y el recorrido de contorno ya no pueden lanzar `StopIteration`.
- **005** — `_arq_virtuales.actualizar` sigue fuera de `History`, a propósito. El motivo queda en su docstring y en la guía del código.

## 1.49.61-dev — 22-12-2026

- **Expediente `.arqexp`** (observación del lector de MEMORIAS-CTEX): `normativa` tiene una fila por cada documento citado en `comprobaciones`. Sin edición registrada (CTE, DB-SE, Habitabilidad), `edicion` y `revisado` van a `null` y la fila lleva `motivo`. `validar` rechaza un documento citado sin fila. Se actualizan el contrato (`docs/CONTRATO_ARQEXP_v1.md`) y el ejemplo.

## 1.49.60-dev — 22-12-2026

Identidad única `arquitectura_ingecad` (decisión del propietario: el programa aún no está en producción):

- **IngeTrazo:** `DATA_KEY`, `scene.plugin_data` y `group.ext` pasan de `"arquitectura"` a `"arquitectura_ingecad"`. Un `.igz` guardado con versiones anteriores ya no se reconoce como modelo de Arquitectura: hay que volver a exportarlo. ARQDIAG comprueba la clave nueva.
- **Carpetas del usuario** (`carpetas_usuario`): `IngeCAD/arquitectura_ingecad` y `.cache/arquitectura_ingecad`. La primera vez se traslada la carpeta antigua con su contenido; si no se puede, se sigue usando la antigua.
- Siguen igual el `APPID` de los XDATA del DXF (`ARQINGECAD`) y el formato `.arqbim`.

## 1.49.59-dev — 22-12-2026

Correcciones de la auditoría externa (informes de las v1.49.24 y v1.49.56):

- **001** — `escala_dibujo.escala` en las doce vistas previas señaladas y en la planta del esquema de cubiertas: sin división por cero (dibujo sin extensión) ni escala negativa (cuadro menor que sus márgenes). En la paleta, alargar un muro sin longitud da un aviso.
- **002** — `AgarresVista.drop` devuelve `None` cuando la vista ha perdido su ancla, en lugar de un paso de Deshacer sobre el detalle.
- **003** — `capas_dxf`: una entidad en una capa que no figura en la tabla del DXF ya no lanza un error opaco en muebles en pared, edición de vistas, cotas editables, sincronización, conversión y fases. Las cotas editables toman el tamaño de píxel con respaldo.
- **005** — 72 `next()` sin valor por defecto pasan a `incidencias_ejecucion.primero`, que da un `ValueError` con mensaje. Los 13 restantes tienen guarda y una prueba los fija.
- **007** — El reactor se llama como el plugin (`IDENTIFICADOR`).
- **008** — El dosier `AUDITORIA_FUENTES` anexa los `docs/*.md` que cita el código y explica que `arq_shared/` es una copia generada.
- No se cambian, con su motivo en la nota de cierre: la clave de datos `"arquitectura"` de los ficheros (compatibilidad), la actualización de recintos virtuales de IngeTrazo tras Deshacer (estado derivado) y el SOLAR con `1/0` (ya se rechaza).

## 1.49.58-dev — 22-12-2026

- **Expediente del proyecto** (`expediente`, órdenes `EXPEDIENTEARQ` y `-EXPEDIENTEARQ`), fase 0 de MEMORIAS-CTEX:
  - contrato `arqbim-ctex.expediente/1` en JSON (`.arqexp`): datos de partida, niveles, superficies, soluciones con sus capas y su uso, U por elemento de la envolvente, filas de CUMPLIMIENTOCTE, ediciones de la normativa;
  - los elementos van por su identidad BIM, no por el manejador del DXF;
  - `huella_modelo`: SHA-256 de los metadatos BIM y de los parámetros, independiente de la fecha y del orden de las entidades;
  - un bloque ilegible va a `incompletos` con su motivo; `no_incluido` dice lo que el contrato v1 aún no lleva;
  - `validar` comprueba la forma antes de escribir; la escritura es atómica y no deja nada que deshacer.

## 1.49.57-dev — 22-12-2026

- **Preselección con el catálogo autonómico** (`preseleccion_clima._autonomico`, `_con_u_declarada`), tras importar las exportaciones del propietario (17 forjados y 11 particiones nuevos):
  - un material sin equivalente en el Ministerio se evalúa con los datos del catálogo (`catalogo_constructivo.material_termico`), en una copia de trabajo de la biblioteca, que no se guarda;
  - si tampoco trae λ (fábricas cerámicas con «ResistenciaTermica = T»), se juzga con la U que declara el catálogo, señalada y sin condensaciones;
  - no se escriben equivalencias nuevas de fábricas: ningún ladrillo del Ministerio reproduce la U declarada por el catálogo (rangos y densidades distintos).

## 1.49.56-dev — 22-12-2026

- **Exportación por familias** (`familias_exportacion`), tras el vídeo 11:
  - diez familias; casillas en la ficha de EXPORTARBIM, `familias=` por línea y en -EXPORTARBIM;
  - `filtrar` quita lo que depende de lo quitado (anfitrión ausente), recorta las uniones a los muros que quedan y avisa de que la exportación es parcial (`partial_export`);
  - el peto, el pavimento sobre plots y la estructura de la cubierta van con las cubiertas.
- **`BIBLIOTECAHE descargar`** (`biblioteca_termica.descargar`): trae la copia pública del catálogo de la Herramienta Unificada que mantiene el IETcc-CSIC y la importa; conserva los materiales añadidos desde el catálogo autonómico. No se distribuye con el plugin.
- **Preselección por clima** (`preseleccion_clima`, orden `PRESELECCIONHE` y `-PRESELECCIONHE`):
  - recorre las composiciones del Ministerio y las soluciones del catálogo autonómico por elemento, y los vidrios con los marcos;
  - en las plantillas del Ministerio («AT», «Aquí va el aislante») calcula el espesor de aislante para la U límite de la zona, en escalones de 1 cm; descarta las que no tienen capa de aislante o superan el máximo;
  - comprueba con `higrotermia.comprobar`: U, fRsi y condensaciones con el clima de la provincia;
  - APTA, DESCARTADA con motivo o SIN DATOS; crea el tipo de muro de la elegida.
- El catálogo autonómico (IVE) no se puede completar desde el plugin: su aplicación exige iniciar sesión y no publica sus datos ni condiciones de uso. Se sigue importando con CATALOGOEC desde los IFC que exporte el usuario.

## 1.49.55-dev — 22-12-2026

Tras el vídeo 11 del plugin estudiado (exportación por niveles).

- **Capas por familia y planta en IngeTrazo** (`arquitectura_bim._capas_por_planta`):
  - cada grupo pasa a «familia · planta», en la carpeta de la familia (`Layer.folder` y `layer_folders`);
  - hereda color, visibilidad y opacidad; la capa de la familia se retira si nadie la usa.
- **Plantas 2D de referencia** (`plantas_referencia.por_nivel`, `plan_references` en el contrato, `_crear_plantas_referencia`):
  - segmentos por nivel, de las capas del nivel y de los elementos y líneas derivadas que lo citan; arcos y curvas aproximados a 1 cm;
  - sin textos, cotas, sombreados, ejes de muro ni capas apagadas;
  - orden canónico, para que el contrato no dependa del orden de las entidades;
  - en IngeTrazo, un grupo de aristas sin etiqueta IFC por planta, 1 mm sobre su cota, en la carpeta `ARQ-PLANTAS`;
  - identidad `planta-<nivel>` para la reimportación (`_arqbim_sync`), y `check_scene` las excluye.
- La prueba de la escalera en IngeTrazo busca su capa por carpeta.

## 1.49.54-dev — 22-12-2026

- **Pavimento horizontal sobre plots** (`cubiertas_acabado`): `modelo["raised_finish"] = {"thickness", "gap", "module", "material"}`, solo en cubierta plana.
  - Ocupa la cubierta menos la franja del peto; cara superior horizontal a `gap + thickness` sobre lo más alto de la cubierta bajo él (vértices de los trozos y de los paños que caen dentro).
  - Exporta un `IfcCovering` FLOORING (`cubiertas_cad._acabado`) con cota, plots mínimo y máximo, módulo y plots estimados; en IngeTrazo, capa ARQ-CUBIERTAS.
  - Avisos (DB SUA 1, 3.2.1): peto por debajo de 0,90 m sobre el pavimento, o de 1,10 m con más de 6 m de desnivel; pavimento que llega a lados sin peto.
  - Campos «Pavimento sobre plots» en la ficha; rótulo en planta con la cota (`roof_finish_tag`).
- Estudio de los vídeos 11 (conexión con IngeTrazo) y 01 (interfaz): `claude/ESTUDIO_videos_11_y_01_exportacion_por_niveles_e_interfaz_2026-12-22.md`.
- Probado con IngeTrazo 0.6.6 (cubierta en L con formación, peto, pavimento y pluviales): 0 errores; el IFC lleva `IfcCovering` FLOORING.

## 1.49.53-dev — 22-12-2026

- **Formación de pendientes de la cubierta plana** (`cubiertas_formacion`), tras la indicación del propietario sobre la cubierta «mal llamada plana»:
  - `modelo["formation"] = {"slope", "drains": [{"id", "xy"}]}`, solo en el modo plano;
  - cada cazoleta recoge su celda de Voronoi recortada por el contorno; la celda se divide en triángulos desde la cazoleta, con el pie de la perpendicular de cada lado como vértice, y cada vértice queda a pendiente × distancia: paños planos de pendiente entre `slope` y `slope·√2`, limahoyas hacia la cazoleta y limatesas a la misma cota a los dos lados;
  - identidades de paño deterministas (`uuid5` de cubierta, cazoleta y orden);
  - cara inferior horizontal (`plano_inferior`) y cuña de formación en `medir`;
  - se rechaza una celda que no se ve desde su cazoleta y, por ahora, los patios;
  - aviso fuera del 1 al 5 % (DB HS 1, tabla 2.9) en `avisos_pluviales`, la comprobación y el Pset.
- **Orden `CAZOLETA`** (`cubiertas_formacion_tools`): pone o quita cazoletas por punto, un Deshacer cada una; opciones `Quitar`, `Poner` y `Pendiente`. Campo «Formación de pendientes» en la ficha de la cubierta. En planta, cuadrado con aspa (`roof_drain_mark`).
- **Pluviales con formación**: una cazoleta y su bajante por punto de recogida (`_descriptores_formacion`), DN por la tabla 4.8 y mínimo de sumideros de la tabla 4.6 del DB HS 5; mientras falten, la red queda pendiente sin impedir la cubierta.
- **Clases IFC de la red de pluviales**: canalón `IfcPipeSegment` GUTTER, bajante `IfcPipeSegment` RIGIDSEGMENT, cazoleta `IfcWasteTerminal` ROOFDRAIN (antes `IfcBuildingElementProxy`). La extensión de IngeTrazo admite `IfcWasteTerminal`. IngeTrazo 0.6.6 aún no escribe el `PredefinedType` de clases fuera de su perfil de entrega: sale sin él.
- Probado con IngeTrazo 0.6.6 (cubierta en L con tres cazoletas, peto y pluviales): 0 errores.

## 1.49.52-dev — 22-12-2026

- **Peto por lados.** `parapet["edges"]` elige los lados del contorno exterior (sin él, todos); inglete entre lados con peto y testero recto en sus extremos (`cubiertas.franja_peto`). Casilla «Lado n: con peto» en la ficha. La coronación queda a la altura indicada sobre lo más alto de la cubierta bajo el peto.
- **Avisos del peto en inclinada** (`cubiertas.avisos_peto`, en `avisos_pluviales`, la comprobación y el Pset `Aviso`): más de 0,25 m, o delante de un alero (canalón oculto).
- **Peto en cualquier cubierta.** Admite vuelo y cubiertas inclinadas (`cubiertas.celdas_peto`):
  - va por el borde con su vuelo;
  - cada trozo de la franja se apoya en la cara superior de su faldón, como celda afín de `solido_afin.frontera`;
  - coronación horizontal a la altura indicada sobre lo más alto de la cubierta en su contorno;
  - el interior se trocea por triángulos, porque puede ser cóncavo.
- **Meseta partida en U** (`PARTIDAS_U`, `abanico_u`):
  - semirrectas desde el centro del extremo del ojo; en diagonal, a las dos esquinas exteriores (3 peldaños); en abanico, cada 36° (5 peldaños);
  - fondo igual a la anchura; HALF_WINDING_STAIR;
  - las contrahuellas se cortan con los bordes y el eje del trazado, así que los pasamanos las siguen.
- **Generar plantas** (botón en NIVELES, acción `generar` en -NIVELES), tras el vídeo 07:
  - `levels.generar_plantas` da nombres y cotas por número de plantas sobre y bajo rasante, altura libre y canto, con el nivel de cubierta;
  - `combinar_generadas` conserva la identidad y el código del nivel que ya está a cada cota.
- Probado con IngeTrazo 0.6.6 (petos con vuelo y en una inclinada en L con piñón): 0 errores.

## 1.49.51-dev — 22-12-2026

- **Nombre visible ARQBIM-CTEX**: ARQuitectura y BIM, unidos por el guion a CTEX, que junta CTE (Código Técnico de la Edificación) y EXtremadura con una sola E. «ARQBIM» solo es muy común. El identificador interno (`arquitectura_ingecad`), las capas y los datos guardados no cambian. El paquete pasa a llamarse `ARQBIM-CTEX_IngeCAD_v<versión>.zip`.
- **Escalera en L con la meseta partida** (`corner` = `diagonal` o `abanico`), tras el vídeo 05: dos o tres peldaños que convergen en la esquina interior. Las contrahuellas son radios del arco del eje (`eje_y_lineas`), así que los pasamanos las siguen. Se exporta como QUARTER_WINDING_STAIR y se comprueba como tramo compensado.
- **`BORDEFORJADO`**: borde de cada lado del forjado (`edges`), recto, escalonado (escalones y retranqueo) o descolgado (descuelgue y ancho). `slabs.solido_con_bordes` parte el canto en bandas y resta las franjas retranqueadas; los descuelgues son prismas bajo la cara inferior.
- **`DEFENSA`**: barandilla de **listones** (8 cm, 55 % de huecos) y **vuelo de la albardilla** (`coping_overhang`, 3 cm de partida). Las caras largas se desplazan por el inglete, de modo que dos albardillas en esquina se encuentran sin solaparse.
- **Cubiertas**, tras el vídeo 06:
  - **peto perimetral** de la cubierta plana (`parapet`): IfcWall PARAPET propio, con su cara interior dibujada en planta;
  - **tejas en planta**: rayado en el sentido de la pendiente o trama de tejas por faldón, en la capa `ARQ-CUB-TEJAS`;
  - **material delante de la pendiente** en los rótulos de las flechas.
- Probado con IngeTrazo 0.6.6 (forjado con bordes, listones, albardilla, peto y escalera en abanico): 0 errores.

## 1.49.50-dev — 22-12-2026

Tras los vídeos 05, 08 y 09 del plugin estudiado (solo comportamiento).

- **`ISOMETRIAARQ`**: isometrías NE, NO, SE y SO del edificio en fila, con líneas ocultas quitadas y un solo Deshacer. Son perspectivas con `proyeccion = isometrica`: mismo registro, gestor, `Actualizar` y eliminador de ocultas que la cónica. `geom/perspectiva.CamaraParalela`: mirada a 35,26°, medida real en los ejes del edificio, marco ajustado a la imagen. Las esquinas salen de las fachadas y se nombran por el norte del proyecto.
- **`DEFENSA`**: barandilla de **vidrio** (vidrio continuo de 2 cm bajo el pasamanos) y **vallado de malla** de simple torsión (postes cada 2,50 m y malla entre ellos; IfcRailing USERDEFINED; sin aviso del DB-SUA 1).
- **Albardilla del antepecho** (`coping`): plana o con caída a izquierda o derecha, sobre la huella del antepecho; `IfcCovering` USERDEFINED «Albardilla» propio, con `host` en el antepecho y su medición. Se quita si la defensa deja de ser un antepecho.
- Probado con IngeTrazo 0.6.6: vidrio, vallado y albardilla sin errores.

## 1.49.49-dev — 22-12-2026

- **Guías simétricas** (`GUIA` → `Simétricas`), tras el vídeo 03 del plugin estudiado: dos guías por un punto a ± un ángulo (`30`) o una pendiente (`8%`) de una recta de referencia (guía, línea, tramo de polilínea o cara de muro); un solo Deshacer.
- **Círculos de guía** (`GUIA` → `Círculo`): centro y radio, por un punto o escrito. Son CIRCLE de IngeCAD (`add_circle`) en la capa del grupo; `GUIAS` los cuenta, oculta y borra con las rectas.
- **`ESQUINAMURO`**, tras el vídeo 02: cierra dos muros rectos en L de una vez, como un empalme de radio cero. Cada muro se designa por la parte que se conserva; los dos llegan al cruce de sus líneas de referencia (uno se alarga, el otro se recorta), conservan su identidad BIM y sus carpinterías, y el cambio es un solo Deshacer.

## 1.49.48-dev — 22-12-2026

- **Ventanas en planta** (tras el vídeo 04 del plugin estudiado): el cerco se dibuja visto desde arriba, de jamba a jamba y con su fondo, en la misma banda que el marco 3D. El fondo automático del cerco de ventana pasa de 5 a 7 cm (`openings.VENTANA_FONDO`), limitado por el espesor del muro; los fondos dados no cambian.
- **Rampas:** pasamanos sobre **montantes** (4 cm, cada 1,50 m como mucho) o **barandilla de barrotes** (16 mm, 10 cm libres), que van de la pisada a la cara inferior de cada pasamanos sin atravesarlo (`railing_type`; IFC `HANDRAIL` o `BALUSTRADE`).
- **Zócalo de protección** de 5 × 10 cm en los lados elegidos (`kerb`, `kerb_height`): sólido cerrado, cara interior en planta e `IfcRailing` propio `USERDEFINED` «Zócalo de protección».
- **Pendiente transversal** (`cross_slope`), comprobada (≤ 2 % en itinerario accesible) y exportada en `ARQ_Rampa`; no inclina el sólido.
- **DB-SUA:** zócalo ≥ 10 cm en los lados libres (REVISAR cuando falta, porque el plugin no sabe qué lado va contra un paramento) y barrera de protección con desnivel de más de 55 cm (DB-SUA 1, 3.1).
- Probado con IngeTrazo 0.6.6 (rampa en U con barandilla y zócalos, curva con montantes): 0 errores.

## 1.49.47-dev — 21-12-2026

- **Rampas en L, en U y curvas** (`RAMPAARQ`, opción `TIpo`): dos brazos iguales con meseta de giro (cuadrada en L, de media vuelta con ojo en U), o un arco con el radio de su eje. Las piezas se sueldan en un solo sólido cerrado (`rampas_trazado`).
- **Pasamanos en 3D** de todas las rampas: por los bordes de la pisada, también en las mesetas, prolongados en horizontal; segundo pasamanos a 0,70 m en itinerario accesible. Un `IfcRailing` por lado con `host` en la rampa (`rampas_pasamanos`, que reutiliza el tubo del pasamanos de la escalera).
- **DB-SUA 1, 4.3:** meseta de cambio de dirección (anchura; giro de 1,50 m si es accesible), pendiente de la curva en el borde interior, radio ≥ 30 m en itinerario accesible, altura (0,90–1,10 m) y prolongación (0,30 m) del pasamanos.
- IFC: `QUARTER_TURN_RAMP`, `HALF_TURN_RAMP` y `SPIRAL_RAMP`. Probado con IngeTrazo 0.6.6: 0 errores.

## 1.49.46-dev — 21-12-2026

- **Rampas BIM rectas** (`RAMPAARQ`, `-RAMPAARQ`), idea del estudio del plugin «Arquitectura» de maxQtu (sin su código). Desnivel y pendiente dan la longitud; si pasa de la longitud máxima de tramo (9 m accesible, 15 m en general), tramos iguales con mesetas. Superficies horizontales de arranque y llegada, pasamanos declarados, espesor de losa.
- Un solo sólido cerrado (sección longitudinal extruida), con DESPLAZA, GIRA, SIMETRÍA y ESCALA, ficha con la sección dibujada, edición y doble clic.
- **DB-SUA 1, 4.3:** pendiente (12/16 %; 10/8/6 % en itinerario accesible según el tramo), longitud de tramos, anchura, mesetas, superficies horizontales y pasamanos. Fila «SUA 1 · Rampas» en `CUMPLIMIENTOCTE`.
- **IfcRamp** en el contrato, en la extensión de IngeTrazo (capa `ARQ-RAMPAS`) y en el IFC directo (`STRAIGHT_RUN_RAMP`, `TWO_STRAIGHT_RUN_RAMP`, `Pset_RampCommon` con `RequiredSlope` en radianes), interferencias y mediciones (m² de pisada).

## 1.49.45-dev — 21-12-2026

- **Nombre visible ARQBIM-CTEX** en el gestor de plugins, los menús, el menú del botón derecho, los títulos de las fichas, la ayuda, el IFC directo (`IfcApplication`), los informes, el BC3, el manual y los paquetes (`ARQBIM-CTEX_IngeCAD_v….zip`). El identificador `arquitectura_ingecad`, el paquete, el APPID de XDATA, las capas `ARQ-*` y los ajustes guardados no cambian: los dibujos anteriores siguen valiendo.
- **Guías de construcción** (`GUIA`, `GUIAS`): rectas XLINE de IngeCAD en capas `ARQ-GUIA-*` que no se imprimen, por grupos (General, Estructura, Distribución, Fachadas, Replanteo). Dos puntos, horizontal, vertical, ángulo, pendiente en %, paralelas con distancias acumuladas, normal, dividir en N partes y sobre la cara de un muro. Un Deshacer por guía o serie; mostrar, ocultar y borrar por grupos. No son elementos BIM.
- **IngeCAD 0.8.1** (rama `release-0.8.1`): con el nivel 3 del contrato (`api_version=3`), el selector de nivel es un `BarControl` junto a la capa actual, sin temporizador, y `on_deactivate` retira los filtros del menú contextual, de Tab y de cotas. Tab lo da el propio IngeCAD (`Tool.on_tab`). Con IngeCAD 0.8.0 todo sigue como antes (se detectan los campos).
- **Corregido con IngeCAD 0.8.1:** las opciones de varias palabras que empiezan como una orden del plugin («tipo de apertura», «punto de inserción») se cortaban en el primer espacio, porque el autocompletado de órdenes añade ahora su sugerencia («TIPOLOGIAS») y el plugin leía el texto con ella. Se lee solo lo tecleado.
- Verificación: batería completa con IngeCAD 0.8.1 (`648bde8`) e IngeTrazo 0.6.6: 6353 correctas, 0 fallos, 6 omitidas. Con IngeCAD 0.8.0, las 443 pruebas de las partes tocadas pasan.


## 1.49.44-dev — 21-12-2026

- IngeTrazo 0.6.6 pasa a ser la versión ensayada (`VERSION_ENSAYADA`, CI y manual). No se mantiene compatibilidad con versiones anteriores.
- Los escenarios R48 y R50 toman la versión ensayada en lugar de un literal; una prueba exige que coincida con el IngeTrazo de la batería.
- Manual: aviso sobre la tabla BIM nueva de IngeTrazo 0.6.6, que no muestra la planta ni el tipo de los elementos del plugin y repite los errores de cantidades del IFC de IngeTrazo (incidencia T-23 del registro).
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.6: 6334 correctas, 0 fallos, 6 omitidas.

## 1.49.43-dev — 18-12-2026

Alcance, fuentes y pruebas en `docs/USABILIDAD_Y_CARACOL_v1.49.43.md`.

- Cotas de la selección: distancia libre de un muro a sus vecinos paralelos («Vecino A» y «Vecino B»). Escribir otra mueve el muro con sus esquinas y sus muros en T. Candado: el muro sigue a su vecino tras cualquier edición, en el mismo Deshacer. COTAVECINO lo hace por texto.
- Menú del botón derecho: sección «Arquitectura» con las órdenes que valen para lo seleccionado.
- FICHAARQ y -FICHAARQ: ficha única para un elemento, para varios iguales (se aplica solo lo cambiado) o para cada grupo de una mezcla.
- Escalera de caracol: planta, sólido, DB-SUA 1 de tramo curvo, pasamanos, hueco e IFC (`SPIRAL_STAIR`).
- Escalera por su recorrido: agarres de punto nuevo y PUNTOESCALERA para añadir o quitar puntos.
- PROYECTOARQ: en Extremadura, la zona climática sale del municipio (documento reconocido CTE-DR-052/16), que prevalece sobre la tabla del Anejo B; y el radón dice que no hay exigencia cuando el municipio no figura en el apéndice B.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6332 correctas, 0 fallos, 6 omitidas. Además, las 189 pruebas que usan IngeTrazo pasan con IngeTrazo 0.6.6 (1 omitida).

## 1.49.42-dev — 18-12-2026

Corrección de la 1.49.41, con los climas oficiales aportados por el propietario. Detalle en `docs/SOMBRA_GEOMETRICA_v1.49.41.md`, apartado «v1.49.42».

- Corregido: los ficheros oficiales de los climas de referencia (`zonaC3.met`, `zonaC3c.met`, `zonaAlfa1c.met`…) no se reconocían, y el cálculo geométrico pasaba a las tablas. Ahora se reconocen por su nombre o su primera línea; se sigue admitiendo la forma del documento (`C3_peninsula`).
- Corregido: en el IFC directo, el obstáculo remoto se contenía en una planta del edificio. Ahora se contiene en la parcela (`IfcSite`).
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6286 correctas, 0 fallos, 6 omitidas.

## 1.49.41-dev — 18-12-2026

Alcance, fuentes y pruebas en `docs/SOMBRA_GEOMETRICA_v1.49.41.md`.

- DB-HE 1: Fsh;obst por cálculo geométrico con el clima de referencia del CTE (julio): unión de las sombras sobre el vidrio de jambas y dintel, balcones, aleros, lamas, aletas, obstáculos remotos y el resto del edificio; directa, difusa y reflejada. El toldo y las demás protecciones móviles no entran. Sin clima, tablas del DA con el motivo.
- BIBLIOTECAHE climas: carpeta de los `.MET` de los climas de referencia, para todos los proyectos.
- OBSTACULOARQ y -OBSTACULOARQ: edificios vecinos como prismas que dan sombra; `IfcShadingDevice` «Obstáculo remoto», fuera de las mediciones.
- Doble carpintería: segunda carpintería exterior en el mismo hueco (ficha, ficha por texto, planta, 3D, IFC con dos rellenos, memoria) y U del conjunto según UNE-EN ISO 10077-1.
- BIBLIOTECAHE perfil: perfil de obstrucción de cada hueco, para los programas de certificación.
- Listado de la envolvente: Fsh geométrico, sus componentes, lo que quita cada elemento, el clima y la doble ventana.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6282 correctas, 0 fallos, 6 omitidas.

## 1.49.40-dev — 18-12-2026

Alcance, fuentes y pruebas en `docs/SOMBRAS_v1.49.40.md`.

- Lamas fijas (horizontales o verticales), aletas laterales y toldo en puertas y ventanas: ficha, ficha por texto, planta, alzados, 3D, IFC (`IfcShadingDevice` JALOUSIE, USERDEFINED y AWNING), mediciones y memoria de carpintería.
- BALCON y -BALCON: forjado de la clase «balcón» con su barandilla, balaustrada o antepecho, en un solo Deshacer.
- DB-HE 1: el voladizo se mide en el dibujo (balcones, forjados que vuelan y aleros de cubierta) y las lamas fijas cuentan con la tabla 18 del DA DB-HE/1. Varias sombras: el menor Fsh.
- Listado de la envolvente: columnas de cada sombra, la causa del Fsh aplicado y las medidas del voladizo.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6256 correctas, 0 fallos, 6 omitidas.

## 1.49.39-dev — 17-12-2026

Alcance, fuentes y pruebas en `docs/FIJOS_BROCHALES_Y_AGARRES_v1.49.39.md`.

- Fijos laterales y montante superior en puertas y ventanas: ficha, planta, alzados, 3D, IFC, memoria de carpintería, mediciones, habitabilidad y DB-SUA 2.
- ESTRUCTURACUBIERTA: brochales en los huecos de ventanas de tejado y buhardillas, que recogen los pares cortados; ESTRUCTURAVERIFICAR los comprueba.
- MEMORIACARP: ventanas de tejado (marca T) y de buhardilla, con su ficha y su rótulo en planta.
- Habitabilidad y DB-HS 3: las ventanas de la cubierta iluminan y ventilan el recinto de debajo.
- Escaleras por su recorrido: sus puntos se arrastran con agarres, con vista previa y un solo Deshacer.
- Corregido: un par cortado por un hueco sin brochal se daba por apoyado en ESTRUCTURAVERIFICAR.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6230 correctas, 0 fallos, 6 omitidas.

## 1.49.38-dev — 17-12-2026

Alcance, fuentes y pruebas en `docs/TEJADOS_Y_SECCIONES_v1.49.38.md`.

- VENTANATEJADO y BUHARDILLA: piezas sobre el faldón con su hueco en la cubierta; planta, alzados, 3D, IFC (`IfcWindow` SKYLIGHT, huecos y rellenos), mediciones y DB-HE 1.
- Las piezas siguen a Mover, Copiar, Borrar y a su cubierta; si dejan de caber, se avisa y no se exportan.
- SECCIONARQ, opción Q: sección quebrada por tramos paralelos, con agarres y datos en la ficha.
- COTASVISTA y opción O de SECCIONARQ y ALZADOARQ: cotas de alturas de huecos, plantas o forjados y total.
- ESTRUCTURACUBIERTA: pares y correas se interrumpen en los huecos, con aviso de los brochales que faltan.
- Corregido: tras deshacer una simetría de una cubierta, la orden siguiente podía fallar con «Contorno CAD de cubierta alterado».
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6185 correctas, 0 fallos, 6 omitidas.

## 1.49.37-dev — 17-12-2026

Alcance, fuentes y pruebas en `docs/ESCALERAS_v1.49.37.md`.

- ESCALERAARQ: escalera por su recorrido, pulsando puntos por el centro o por un lado, con los peldaños que faltan y ajuste del último tramo.
- Peldaños compensados en las esquinas, también en L y en U; DB-SUA 1 de los tramos curvos, en uso general y restringido.
- Pasamanos y barandillas en cada lado: planta, 3D, IFC (`IfcRailing`), mediciones y comprobación del DB-SUA 1, 4.2.4.
- El hueco del forjado se abre al colocar la escalera, la sigue y se cierra con ella, en el mismo Deshacer.
- La ficha de la escalera enseña el valor y el límite de lo que no cumple.
- Corregido: las novedades del manual seguían siendo las de la 1.49.35.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6106 correctas, 0 fallos, 6 omitidas.

## 1.49.36-dev — 17-12-2026

Alcance, fuentes y pruebas en `docs/CONTRAVENTANAS_Y_PERSIANAS_v1.49.36.md`.

- Contraventanas, mallorquinas y persianas en puertas y ventanas: planta, alzados, 3D, IFC (`IfcShadingDevice`), mediciones, memoria de carpintería y tipologías.
- La protección móvil del DB-HE 1 y el puente térmico del capialzado salen del elemento dibujado.
- Ficha de carpintería: la apertura y la protección se eligen sobre dibujos, y la ficha cabe en una pantalla corriente.
- IFC y `.arqbim`: nombres útiles en muros, carpinterías y recintos. Antes todos los muros se llamaban «Muro».
- Extensión de IngeTrazo: admite `IfcShadingDevice`, en la capa ARQ-PROTECCIONES.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6027 correctas, 0 fallos, 6 omitidas.

## 1.49.35-dev — 17-12-2026

Alcance, fuentes y pruebas en `docs/DE_UNA_VEZ_v1.49.35.md`.

- COPIARPLANTA y -COPIARPLANTA: copia una planta, o lo seleccionado, a otros niveles, con identidades nuevas y alturas ajustadas.
- COTAEXTERIOR: huecos, quiebros y total de todas las fachadas de la planta activa; siguen al edificio.
- ETIQUETAARQ: etiquetas de carpinterías, muros y pilares que leen el elemento y lo siguen; opción para rotular todas las carpinterías.
- ALZADOARQ, opción U: los cuatro alzados del edificio, con el nombre de su orientación.
- MURO, opción U: cuatro muros por dos esquinas o por sus medidas, sin repetir el muro común.
- Corregido: COTAMUROS medía a la vez todas las plantas superpuestas; ahora acota la activa, en su capa.
- Corregido: un muro de varias plantas mostraba en cada una los huecos de las demás.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5991 correctas, 0 fallos, 6 omitidas.

## 1.49.34-dev — 17-12-2026

Alcance, fuentes y pruebas en `docs/IFC_DIRECTO_Y_LINEASAMURO_v1.49.34.md`.

- EXPORTARBIM escribe el `.arqbim`, el IFC4 o los dos, a elección. La elección se recuerda.
- IFC escrito por el plugin, sin IngeTrazo ni bibliotecas: huecos y rellenos, capas y tipos, uniones de muros en esquina y en T, propiedades, cantidades, rejillas, fases y particiones virtuales, con los identificadores del modelo.
- LINEASAMURO: puertas y ventanas sobre muros sin interrumpir, capas en otros idiomas y códigos normalizados, multilíneas, polilíneas con grosor, rellenos que rodean recintos, descarte de peldaños y avisos de escala y paralelismo.
- LINEASAMURO: el edificio se resuelve una vez y no una por ventana; un plano de 180 muros pasa de 12 a 3 segundos.
- LINEASAMURO: en la vista previa, un clic cambia un hueco o quita un muro.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5953 correctas, 6 omitidas, 0 fallos.

## 1.49.33-dev — 16-12-2026

Alcance, fuentes y pruebas en `docs/MEDICIONES_BC3_v1.49.33.md`.

- MEDICIONESARQ y -MEDICIONESARQ: mediciones del modelo por tipos de elemento, asignación de partidas de una base BC3 y exportación en FIEBDC-3, sin precios.
- Lectura de bases `.bc3` o `.zip`, con búsqueda por código, resumen y texto.
- Cada partida descuenta los huecos como dice su texto; se puede cambiar a mano.
- Cada línea de medición lleva el identificador de su elemento en el `.arqbim`.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5858 correctas, 6 omitidas, 0 fallos.

## 1.49.32-dev — 16-12-2026

Alcance, fuentes y pruebas en `docs/CTE_HE345_v1.49.32.md`.

- ILUMINACIONARQ y -ILUMINACIONARQ: uso HE 3, potencia, iluminancia, control y luz natural de uno o varios recintos.
- DB-HE 3: VEEI, potencia por superficie, control y aprovechamiento de la luz natural con las ventanas del modelo.
- DB-HE 4: demanda de agua caliente (Anejo F), energía mensual (Anejo G) y contribución renovable de cada sistema.
- DB-HE 5: potencia mínima según la superficie construida y la cubierta no transitable.
- DATOSCTE: apartados Agua caliente y Fotovoltaica.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5808 correctas, 6 omitidas, 0 fallos.

## 1.49.31-dev — 16-12-2026

Alcance, fuentes y pruebas en `docs/CTE_HS5_RESIDUALES_v1.49.31.md`.

- BAJANTEARQ y -BAJANTEARQ: bajante de aguas residuales BIM, con símbolo y rótulo en cada planta; IfcPipeSegment en el contrato y el IFC.
- DB-HS 5: unidades de desagüe de los sanitarios del dibujo, ramales, distancias a la bajante, diámetro de las bajantes, ventilación y colector general, separativo o mixto.
- DATOSCTE: apartado Saneamiento.
- Corregido: una cubierta sin red de pluviales salía «CUMPLE» en el panel.
- Corregido: PROPIEDADESARQ no reconocía el símbolo de un ascensor en las plantas superiores.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5722 correctas, 6 omitidas, 0 fallos.

## 1.49.30-dev — 16-12-2026

Alcance, fuentes y pruebas en `docs/CTE_SUA_HE6_v1.49.30.md`.

- DB-SUA 1: resbaladicidad de suelos y escaleras según uso y humedad (tablas 1.1 y 1.2).
- DB-SUA 2, 1.3: vidrios en áreas con riesgo de impacto, según el desnivel entre los dos lados.
- DB-SUA 8: superficie de captura del modelo, riesgo y nivel de la instalación; Ng se declara.
- DB-SUA 9, 1.2.3: plazas de aparcamiento accesibles. DB-HE 6: conducción y estaciones de recarga.
- CLASESSUA: clase de vidrios y suelos; el vidrio, también en TIPOLOGIAS. Viajan en el contrato y el IGZ, no en el IFC. DATOSCTE: apartados Aparcamiento y Rayo.
- Corregido: mover o editar una carpintería, o partir su muro, borraba su fase y su resistencia al fuego.
- Corregido: al partir un muro, el segundo trozo perdía la fase, la resistencia al fuego y la tipología.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5590 correctas, 6 omitidas, 0 fallos. Detalle en el documento de la versión.

## 1.49.29-dev — 16-12-2026

Alcance, fuentes y pruebas en `docs/CTE_RADON_INCENDIO_v1.49.29.md`.

- Registro de fuentes del CTE: edición, huella y página de cada tabla del código, cotejadas con los PDF oficiales. El informe dice qué ediciones usa.
- DB-HS 6: zona de radón de 4049 municipios (apéndice B) y comprobación de la barrera, la cámara y la despresurización.
- DB-SI 2: distancia entre huecos de sectores distintos, franja EI 60 y reacción al fuego de fachadas y cámaras ventiladas.
- DB-SI 4: dotación de instalaciones de la tabla 1.1 por uso, con el aparcamiento aparte.
- DB-SI 5: vial, espacio de maniobra y huecos de acceso por fachada.
- DATOSCTE y -DATOSCTE: datos del CTE que no están en el dibujo. PROYECTOARQ ofrece los municipios de la provincia. TIPOLOGIAS admite la reacción al fuego de las fachadas.
- Corregido: cambiar las capas de un tipo con `TIPOSMURO Nombre = …` borraba su descripción y su resistencia al fuego.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5541 correctas, 6 omitidas, 0 fallos. Detalle en el documento de la versión.

## 1.49.28-dev — 16-12-2026

Alcance, fuentes y pruebas en `docs/FUEGO_ASCENSORES_v1.49.28.md`.

- FUEGOARQ y TIPOLOGIAS: clase de resistencia al fuego de muros, puertas, pilares, forjados y ascensores; `FireRating` en el contrato y el IFC.
- CUMPLIMIENTOCTE compara lo declarado con lo exigido: DB-SI 1 (muros, forjados, puertas y ascensores), SI 2 (medianeras) y SI 6 (estructura).
- ASCENSORARQ: ascensor BIM con hueco, cabina, uno o dos embarques y paradas; símbolo en cada planta, descuento de superficie, interferencias con forjados e IfcTransportElement.
- DB-SUA 9, 1.1.2: cuándo hace falta ascensor y si el del modelo es accesible en todas las plantas. La escalera reconoce el ascensor como alternativa.
- DB-HE 1, tabla 3.2: U de cada forjado entre unidades por las capas de su tipología; la de HEGLOBAL solo suple a los que no tienen.
- Corregido: se pedía EI 60 entre una vivienda y las zonas comunes de su mismo sector.
- Corregido: un garaje bajo rasante se tomaba por la planta de acceso, y el hueco sin puerta de un ascensor, por una salida a la calle.
- Corregido: al cambiar la cota de una planta, las escaleras no movían su referencia de bloque.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5433 correctas, 6 omitidas, 0 fallos.

## 1.49.27-dev — 16-12-2026

Resuelve las limitaciones conocidas del plugin que recogía el manual de la v1.49.26. Alcance, fuentes
y pruebas en `docs/LIMITACIONES_v1.49.27.md`.

- Se retiran las órdenes heredadas sin terminar ARMARIO, ELEMENTOS, HIPERVINCULO, URL, LISTATEXTOS y SELATRIB.
- Condensaciones: clima de los doce meses de las 52 capitales y balance anual del agua (DA DB-HE/2).
- Superficies: la escalera y los huecos de forjado se descuentan de la útil; superficie construida por planta (norma 11.3 del RD 1020/1993); círculo libre de cada recinto.
- UNIDADUSO: vivienda, zona común u otro uso de cada recinto, y vivienda accesible.
- VENTILACIONARQ: caudales equilibrados y aberturas del DB-HS 3, guardados en los recintos.
- CUMPLIMIENTOCTE: particiones entre unidades (DB-HE 1, tabla 3.2), n50 (Anejo H), DB-HS 3, DB-SI 1 y 3, DB-SUA 9 y habitabilidad de Extremadura (Decreto 10/2019).
- BLOQUE: los muebles automáticos no tapan ventanas; el baño accesible tampoco.
- COTAMUROS: las cadenas siguen a los muros en el mismo paso de Deshacer y respetan lo que el usuario borra o cambia.
- VERTPOLY: enclaves interiores dibujados, descontados, validados y escritos en el GML.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5359 correctas, 6 omitidas, 0 fallos.

## 1.49.26-dev — 16-12-2026

Corrige los hallazgos de la auditoría completa de la v1.49.25 (seis partes). Alcance y pruebas en
`docs/AUDITORIA4_v1.49.26.md`.

- Motor: encuentros, contornos, recintos y sólidos se resuelven junto a un origen local; el resultado es el mismo en UTM y con giro. Exportar un pilar metálico en UTM ya no bloquea IngeCAD.
- En UTM, los pilares colocados en encuentros ya no funden recintos, y el mobiliario girado, los recintos con pilares exentos y las barandillas se exportan igual que junto al origen.
- Un número no finito en un elemento no detiene el resto del dibujo; el aviso nombra el elemento y su capa.
- ESCALA conserva la sección de catálogo de los perfiles; SIMETRÍA conserva la hoja principal; las correderas mantienen su carril exterior.
- Copiar una rejilla crea otra con las mismas marcas y vincula sus pilares.
- Pluviales: el reparto de bajantes aceptado se conserva al mover, girar, reflejar y copiar; una red pendiente se avisa en CUBEDIT, ARQVALIDAR y EXPORTARBIM.
- Cubiertas en T con los hombros alineados; apoyos de la estructura en UTM.
- CTE: condensaciones con el clima de enero de la provincia (DA DB-HE/2); fachadas compartidas a medias y techos de varias cubiertas en K; medianeras con su límite; más exigencias declaradas como no comprobadas.
- LINEASAMURO lee bloques reflejados y, con aviso, giros levemente deformados; los avisos dicen cuántos objetos y en qué capa.
- BLOQUE amuebla con los muebles contra la pared y paso libre delante, también en estancias giradas.
- El rótulo junto al cursor es breve; la línea de órdenes conserva el mensaje completo y todas sus letras.
- SOLAR avisa por el ángulo del vértice medido; VERTPOLY no escribe el GML de una parcela con enclaves.
- IngeTrazo: cambiar colores o agrupar no bloquea ni duplica la reimportación; los elementos movidos se nombran; un cambio en modelos grandes es inmediato.
- Manual reescrito por tareas, con «Limitaciones conocidas»; guía rápida corregida. El ZIP deja de incluir los manuales Word antiguos.
- Verificación: batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5314 correctas, 6 omitidas, 0 fallos.


## 1.49.25-dev — 14-12-2026

- Auditoría Google de v1.49.24 contrastada contra el código y los anfitriones vigentes.
- ESCALERAARQ rechaza desniveles inválidos sin excepciones fuera de control ni opciones parciales.
- SOLAR conserva la coma decimal en operaciones gracias al filtro público de entrada 0.8 y al calculador de IngeCAD.
- CUMPLIMIENTOCTE distingue el documento y propietario del panel; protege la selección y la exportación al cambiar de dibujo.
- Localizar selecciona y encuadra también desde PluginContext, además de ToolContext.
- Informe con falsos positivos, documentación presente y propuesta no aplicada para cancelar agarres sin pasos vacíos.
- Verificación: 5.127 correctas, 6 omitidas y 0 fallos; recorrido X11, manual completo Word/PDF/Markdown y evidencias.

## 1.49.24-dev — 14-12-2026

- Auditoría Google de v1.49.18 contrastada sobre la última entrega v1.49.23.
- Escaleras en el reactor y sincronización CAD: copias con identidad propia, bloqueos y Deshacer/Rehacer.
- Escala uniforme coherente de escaleras, desfase vertical y aviso de deformaciones no representables.
- La entrada textual inválida vuelve al campo de escalera y las medidas rechazan booleanos.
- Paleta y cotas comparten la protección de encuentros; ARQVALIDAR usa tolerancia y contornos cíclicos.
- GML valida identificadores y rechaza DTD; construcción de manilla vertical comprueba ambos límites.
- Índice de materiales reutilizado por contraste, sin cambiar equivalencias ni fórmulas.
- Manual completo Word, PDF y Markdown actualizado; informe con evidencias y límites de la comprobación.
- Verificación final: 5.092 correctas, 6 omitidas y 0 fallos; ocho PDF y recorridos visibles en ambos anfitriones.

## 1.49.23-dev — 14-12-2026

- Las vistas detectan alteraciones o piezas ausentes en su trazado derivado; Actualizar recupera el modelo y conserva notas.
- Mover el grupo completo de papel conserva su estado; guías y anotaciones independientes quedan separadas.
- Manual completo consolidado en Word, PDF y Markdown, con nueve figuras y las 133 órdenes vigentes.
- Recorrido nativo hasta ocho PDF, con control negativo de guía no imprimible y positivo de capa imprimible.
- Verificación: 5.016 correctas, 6 omitidas y 0 fallos; sin modificar los anfitriones.

## 1.49.22-dev — 14-12-2026

- ALZADOSRECINTO: elección numerada de las caras interiores y creación de una serie en un Deshacer.
- Referencias a recinto/muro/lado/tramo, recorte por el volumen de aire y techo real.
- VISTASARQ: filtro, estado, selección de dibujo/guía, ficha, actualización y borrado reversible.
- Variantes -ALZADOSRECINTO y -VISTASARQ por texto, sin ventanas ni selectores.
- Curvas y referencias ambiguas se rechazan expresamente; no se inventan desarrollos ni materia.

- Batería consolidada: 5.008 correctas, 6 omitidas y 0 fallos; recorrido nativo y dependencia externa retirada.

## 1.49.21-dev — 13-12-2026

- Referencias persistentes desde piezas proyectadas a sus elementos canónicos.
- Los segmentos unificados conservan todos sus propietarios, sin elegir el primero.
- Doble clic, propiedades y paleta editan la fuente y regeneran esa vista en un Deshacer.
- Elección explícita de fuentes compartidas, también por texto sin ventanas.
- Guardas de vista desactualizada, fuentes ausentes/duplicadas, capas bloqueadas y fichas antiguas.
- Reversión completa si falla la proyección; las notas independientes se conservan.
- Comprobación analítica de superficies por caras interiores al cambiar el espesor.

## 1.49.20-dev — 13-12-2026

- Edición de cámaras existentes desde su ficha, paleta y variante textual.
- Recorrido geométrico provisional con teclado, rueda y orientación con ratón.
- Previsualización de aristas desde las caras leídas una vez, sin escribir el modelo.
- Aplicar regenera la misma perspectiva en un Deshacer; Cancelar conserva lo guardado.
- Guía no imprimible con agarres de observador, objetivo y traslado conjunto.
- Planta y alturas relativas explícitas, recortes y campo visual validados por la misma definición.
- Verificación propia: 4.958 correctas, 6 omitidas y 0 fallos, más recorrido nativo.

## 1.49.19-dev — 13-12-2026

- Guías editables de secciones y alzados: extremos, centro, mirada y profundidad.
- Ficha, paleta y variante textual comparten validación y una sola transacción.
- Separación entre guía en planta y dibujo colocado; guía auxiliar no imprimible.
- Previsualización por línea con recorte visible y proyección calculada al confirmar.
- Transformaciones nativas de guías libres, incluidos espejos, con Deshacer/Rehacer.
- Los alzados por cara mantienen su referencia salvo desvinculación expresa.
- Manual actualizado: guías, modos de trabajo y escaleras BIM existentes.
- Verificación propia: 4.931 correctas, 6 omitidas y 0 fallos, más recorrido nativo.

## 1.49.18-dev — 13-12-2026

- Tres modos persistentes en Opciones generales: 2D, 2D+BIM y 2D+BIM+Normativa;
  se aplican al reiniciar, conservando el modelo y los datos de todos los modos.
- Ficha de escaleras rectas/L/U con vista previa y edición sobre el INSERT
  existente; variante -ESCALERAARQ completamente textual, con validación común.
- Rechazo de conteos fraccionarios, booleanos ambiguos y cantidades de peldaños
  que exceden el presupuesto geométrico del editor.
- Corrección de la indicación de pasamanos sin ascensor según DB-SUA 1, 4.2.4;
  anchura general pendiente de uso y ocupación, sin fila normativa implícita.
- Clases concretas de mobiliario y equipos en contrato/IFC; se conservan vistas,
  interferencias, cantidades y ayudas 2D. Proxy para clases abstractas.
- USDZ con ocultos filtrados por el escritor nativo actual y escritura atómica.
- Entorno de CI actualizado; auditoría y reservas documentadas con casos mínimos.
- Verificación propia: 4.896 correctas, 6 omitidas, 0 fallos en 52 lotes.
- La primera publicación sigue aplazada. Esta es una entrega de desarrollo,
  no una certificación IFC ni normativa. Véase docs/AUDITORIA_v1.49.18.md.

## 1.49.17-dev — 13-12-2026

- Integración revisada de la propuesta 1.49.16 sobre 1.49.15, sin reaplicarla dos veces.
- Pruebas independientes para Deshacer de cotas, escalado de cubiertas planas y niveles ajenos.
- Excluye la caché de Ruff del paquete de fuentes, con reproducción antes/después.
- Arneses R48/R50 actualizados al objetivo 0.6.5.1 y al USDZ que ya omite hijos ocultos; no se modifican los anfitriones.
- Verificación propia: 4.875 correctas, 6 omitidas, 0 fallos, en 51 lotes. Véase `docs/REVISION_v1.49.17.md` para el alcance y las evidencias.

## 1.49.16-dev — 12-12-2026

- `cotas`: al deshacer `COTAMUROS`, `_en_uso` consultaba `dimstyle` en todas las
  entidades de `dibujo.blocks` (incluido `*Model_Space`); una `LWPOLYLINE` no lo
  admite y lanzaba `DXFAttributeError`. Ahora solo se consultan las entidades que
  admiten el atributo (`dxf.is_supported`). Igual en ezdxf 1.3.0 y 1.4.5.
- `level_layers.suffix`: con capas gestionadas por nivel, un elemento nuevo cuyo
  nivel no está en el catálogo lanzaba `StopIteration` sin mensaje. Se devuelve el
  sufijo anterior, que no encuentra capas propias (comportamiento anterior a 1.49.07).
- `esquemas_modelo.LONGITUDES`: `flat_thickness` y `flat_overhang` quedan
  clasificadas como longitudes.
- Pruebas actualizadas a decisiones posteriores del código (`CUBIERTAARQ` exige
  metros; `roundtrip` nulo en la copia escalada, M-24; manilla en planta;
  `crear_similar` de puertas; aviso de límites virtuales) y a la ventana padre que
  exige `bim_dialogs.available`. Prueba nueva `test_nivel_ajeno_sin_catalogo.py`.
- Primera batería completa con el anfitrión real (IngeCAD 0.8.0, IngeTrazo 0.6.4.2):
  4.866 correctas, 9 omitidas; 0 fallos (la base 1.49.15 daba 22).

## 1.49.15-dev — 08-12-2026

- Forjados del catálogo del IVE: `CATALOGOEC tipo FJ…` crea una tipología
  de forjado del dibujo (capas de arriba abajo, pavimento incluido, con
  masa, RA, Lnw, fuego y las U declaradas como datos informativos), y
  `CATALOGOEC forjados [biblioteca]` lleva todos al dibujo (un Deshacer)
  o a la biblioteca de tipologías del usuario.
- Contraste con la biblioteca del Ministerio (HULC), que prevalece: cada
  capa lleva el nombre del material de HULC por nombre, por notación
  («menor que», kg/m3, «-Canto») o por una equivalencia escrita con su
  motivo (hormigón armado, losas macizas y alveolares, terrazo, LDPE,
  entrevigados). U del forjado en las tres condiciones del IVE (exterior
  descendente, no habitable ascendente y descendente) frente a la
  declarada. Los cantos que HULC no tiene (270 mm) se interpolan entre
  los vecinos; los materiales que faltan se añaden a la biblioteca
  térmica del usuario sin sustituir ninguno.
- `BIBLIOTECAHE complementar ruta`: añade los materiales de otro .bdc
  (librería de CALENER-GT) que falten en el catálogo importado, que
  prevalece. Con ella la lana mineral de impacto (0,032) del IVE tiene
  equivalente («Lana mineral MW32»).
- Resultado con los 31 forjados del IVE: la U de HULC coincide con la
  declarada (±0,005) en unidireccionales, reticulares y losas macizas;
  difiere en las losas alveolares (resistencia tabulada propia del IVE),
  en FJ0130CE (el IVE usa λ 0,95, el «Forjado cerámico» genérico) y en
  FJ0235OE (el IVE calcula el EPS enrasado 350 con la λ del entrevigado
  de hormigón 300). Sin datos: FR picón 300 y FR recuperable 400.

## 1.49.14-dev — 08-12-2026

- Utilidades: el submenú «Parcela y terreno» pasa a «Utilidades» y suma
  dos órdenes traducidas y mejoradas de rutinas LISP del usuario.
- FORMATO (alias FP): hoja DIN A4 a A0 o personalizada a escala 1:E en el
  espacio modelo, con ficha, recuadro de márgenes UNE-EN ISO 5457, rótulo
  con formato y escala, inserción por esquina o centro, giro con el ratón
  o en grados (la rutina original solo giraba 90° después de dibujar) y
  varias hojas seguidas. Capa ARQ-FORMATO; cada hoja, un Deshacer.
- SOLAR (alias SL): levantamiento por triangulación con cinta. Base
  designada o nueva, distancias desde A y B (con operaciones y coma
  decimal), lado con vista previa, rótulos legibles fuera del triángulo,
  superficie de cada triángulo (Herón estable) y total, aviso de triángulo
  mal condicionado (ángulo < 20°), encadenado sobre los lados nuevos,
  medidas de control y deshacer el último. Sin cambiar el SCP.
- Fases: prueba de que el Status llega al IFC de IngeTrazo en ventanas,
  forjados y escaleras (además de muros, pilares y puertas).

## 1.49.13-dev — 08-12-2026

- Menú: nuevo desplegable «Forjados y cubiertas» (FORJADO, HUECOFORJADO,
  CUBIERTAARQ, CUBEDIT, CUBCSV, subestructura y pluviales) y nuevo
  desplegable «Carpinterías y armarios». CARPINTERIA es la única orden de
  carpintería: puerta, ventana, hueco o armario se eligen en su ficha (el
  tipo Armario, o la opción AR, pasa a ARMARIOBIM). PUERTAARQ, VENTANAARQ y
  HUECOARQ eran CARPINTERIA con el tipo ya elegido; salen del menú y de la
  barra, pero siguen registradas como atajos. La barra gana Armario,
  Forjado y Cubierta.
- NIVELES: espesor genérico de forjado por planta. Sin un forjado real
  seleccionado, el campo de espesor ya no queda desactivado: edita el
  espesor genérico de la planta, la figura acota con él (y lo señala) y
  FORJADO lo toma como espesor inicial en la planta activa. -NIVELES lo
  pide también (0 = sin definir).
- Biblioteca de mobiliario: plantas corregidas. Camas con la colcha cerrada
  y la esquina doblada; cama con arcón con el contorno del arcón en vez de
  una raya suelta; litera con su escalera dentro de la huella; cuna con
  piecero y barrotes, sin almohada; sillón y sofás con los cojines centrados
  entre los brazos; silla y asiento de ducha sin brazos; mesa de centro,
  mesa y banco de jardín, consola, escritorio y tocador sin los tiradores de
  un mueble contenedor; tocador con el espejo contra la pared; puf sin
  rayas sueltas.
- VERTPOLY (y VERTICES) es ahora la herramienta de parcelario: se designa la
  parcela y sus colindantes y se abre una ficha con la tabla de vértices
  editable (X, Y, lado), la figura y la validación gráfica (contorno simple,
  superficie frente a la catastral, desplazamiento de vértices frente a la
  parcela catastral, solapes y holguras con las colindantes). Importa el GML
  de parcela de la Sede del Catastro y exporta el GML INSPIRE de la parcela.
  Aceptar cambia los vértices, guarda la referencia catastral y coloca el
  cuadro de coordenadas en un solo Deshacer.
- CURVAS3D tiene ficha: cota de cada curva (la suya o por orden con base y
  equidistancia), perspectiva axonométrica o cónica con azimut, altura de la
  mirada y exageración vertical, vista previa, y la perspectiva se dibuja en
  2D junto al plano, como un alzado (vista de alambre). Elevar, rotular y
  dibujar forman un solo Deshacer.
- Los flujos punto a punto anteriores quedan como -VERTPOLY, -VERTICES y
  -CURVAS3D. Menú «Parcela y terreno».

## 1.49.12-dev — 08-12-2026

- Fases de reforma. Nueva orden FASEARQ: marca muros, carpinterías,
  pilares, forjados, cubiertas, escaleras y muebles como existentes, a
  demoler o nuevos (o les quita la fase), en un solo Deshacer. Lo que se
  demuele se dibuja en `ARQ-FASE-DEMOLER` (amarillo, a trazos) y lo nuevo en
  `ARQ-FASE-NUEVO` (rojo); lo existente conserva su capa. Una carpintería
  sin fase propia sigue la de su muro. Con capas por nivel, las de fase
  llevan el sufijo del nivel.
- Nueva orden VISTAFASESARQ: vista comparativa, estado actual (sin lo
  nuevo) o estado reformado (sin lo que se demuele), encendiendo y apagando
  las capas de fase con Deshacer.
- La fase se exporta en el contrato como `status` y llega al IFC como el
  `Status` del `Pset_*Common` (EXISTING, DEMOLISH, NEW).
  `scripts/validar_ifc.py` lo comprueba; también lee bien el `Status`
  enumerado, que IfcOpenShell devuelve como lista.
- ARQVALIDAR no da como interferencia lo que se demuele con lo nuevo que
  ocupa su sitio.

## 1.49.11-dev — 08-12-2026

- ARQVALIDAR detecta interferencias con la geometría que se exporta: pilar
  con puerta, ventana o hueco, con otro pilar, con un mueble o con una
  escalera; mueble con muro, mueble, escalera o carpintería; escalera con
  muro o hueco; forjado que atraviesa una carpintería o una escalera (falta
  el hueco de forjado). Cada una dice los dos elementos y el área común, y
  `ARQVALIDAR N` los selecciona.
- Nuevo `scripts/validar_ifc.py`: validación independiente con IfcOpenShell
  del IFC que escribe IngeTrazo (esquema y reglas EXPRESS, GlobalId únicos,
  elementos en planta, geometría con huecos, volumen frente a cantidades y
  frente al contrato, y presencia de todos los elementos del contrato). Desde
  un `.arqbim` genera antes el IFC por la escena y el IGZ de IngeTrazo. La
  integración continua lo ejecuta en la cadena IFC obligatoria con un modelo
  completo, uno de cubiertas con estructura y otro de pluviales. Sustituye a
  `tests/validate_ifc.py`, que no usaba ninguna prueba.
- Hallazgo: el escritor IFC de IngeTrazo no escribe tipos (IfcWallType y
  demás) aunque el contrato lleva `type_name`; el validador lo avisa.

## 1.49.10-dev — 08-12-2026

- Nueva orden ESCALERAARQ: escalera BIM recta, en L (meseta en esquina) o
  en U (meseta de media vuelta, con ojo). Se sitúa con el arranque (centro
  del primer peldaño) y la dirección de subida; las opciones Tipo, Anchura,
  Desnivel, Peldaños, Huella, Uso y Giro la ajustan antes. El desnivel parte
  de la distancia al nivel superior y el número de peldaños se propone para
  no pasar de 0,175 m de contrahuella. Se dibuja como un bloque con
  contornos, contrahuellas y línea de huella con flecha de subida; se
  deshace en un paso y se puede desplazar, girar o reflejar con las órdenes
  de IngeCAD.
- DB-SUA 1, 4 en las escaleras: al insertarla y en CUMPLIMIENTOCTE (fila
  «SUA 1 · Escaleras») se comprueban huella, contrahuella (0,175 o 0,185 m
  según haya ascensor y no sea zona pública), 2C + H, peldaños y altura por
  tramo, anchura y meseta; en uso restringido, C ≤ 0,20, H ≥ 0,22 y anchura
  ≥ 0,80 m. Los pasamanos quedan para revisar.
- Exportación como IfcStair (tipo STRAIGHT_RUN, QUARTER_TURN o HALF_TURN),
  con sólido escalonado, Pset_StairCommon (peldaños, contrahuella y huella)
  y longitud de recorrido. La extensión de IngeTrazo admite la clase y la
  coloca en la capa ARQ-ESCALERAS.
- Sin capturas genéricas de excepciones: las 95 `except Exception` se han
  sustituido por los errores esperados de cada caso, o por `try/finally`
  donde había que deshacer y volver a lanzar. Una prueba impide que vuelvan.

## 1.49.09-dev — 08-12-2026

- Informe de justificación del CTE: CUMPLIMIENTOCTE añade «Exportar
  informe…» (y la opción Informe en -CUMPLIMIENTOCTE). Guarda en HTML
  imprimible, que se abre también en Word o LibreOffice, o en CSV con «;»
  (una línea por elemento). Lleva la cabecera del proyecto (dibujo,
  emplazamiento, zona, usos, fecha y versión), el estado global, una tabla
  por documento del CTE con apartado, estado, valor, límite, alcance y
  elementos, y aparte las exigencias que el plugin no comprueba. Dice que no
  certifica el proyecto.
- LINEASAMURO lee la POLYLINE 2D «pesada» de los dibujos R12 y anteriores,
  la única polilínea de los planos de los años ochenta y noventa: tramos
  rectos, arcos por abombamiento y contornos cerrados de pilares, por la
  vía directa y por el cuadro de clasificación. Antes se ignoraba y el
  plano no daba ningún muro. Una polilínea 3D queda para revisión manual.
- LINEASAMURO: si no encuentra muros pero sí aparecen con los espesores en
  centímetros, milímetros o decímetros, lo dice y da el factor de ESCALA.
- Retiradas las órdenes heredadas CAMARA y SUPERFICIE. La superficie útil de
  los recintos la da SUPERFICIES. El submenú «Legado» conserva VERTPOLY y
  CURVAS3D.
- En los pendientes de K, un muro sin nombre sale como «Muro (id)» y no
  como «Muro Muro (id)».

## 1.49.08-dev — 08-12-2026

- Capas de nivel legibles: cada nivel recibe un código fijo (P00 para el
  nivel de referencia, el más próximo a la cota 0; P01, P02… hacia arriba y
  S01, S02… hacia abajo) y sus capas se llaman `ARQ-MUROS@P00`,
  `ARQ-CARPINTERIA@P01`… en lugar de `ARQ-MUROS@e4896f870abf`. El código no
  cambia al renombrar el nivel ni al mover su cota. Las capas antiguas con
  clave hexadecimal se renombran solas, con su color, tipo de línea y
  estado, al primer cambio del modelo o al aceptar NIVELES; todo se deshace
  de una vez.
- Carpetas de fuentes renombradas: `arquitectura/` pasa a
  `arquitectura_ingecad/` e `ingetrazo_ext/` a `arquitectura_ingetrazo/`,
  los mismos nombres que las carpetas instalables. El identificador del
  complemento en IngeCAD es `arquitectura_ingecad`. Las claves guardadas en
  los dibujos y en los `.arqbim` no cambian.

## 1.49.07-dev — 08-12-2026

- Cubiertas con subestructura: el dato BIM que no cabe en XDATA (unos
  15 000 bytes; la lista de barras de una cubierta con correas y pares
  ocupa más) continúa en un XRECORD del diccionario de extensión de la
  propia entidad, con la misma APPID. Se guarda, se relee, se copia con las
  órdenes de IngeCAD y se deshace entero; si el dato vuelve a caber, el
  diccionario se retira. Ya no aparece «demasiado grandes para XDATA:
  simplifique el contorno». Probado con IngeCAD 0.8.0: 40 pruebas de
  cubiertas y estructura que fallaban vuelven a pasar.
- Retirada la orden ARQMIGRAR («Convertir muros de versiones anteriores»).
  Los muros antiguos (contorno cerrado o punto) se siguen leyendo; ARQVALIDAR
  avisa de que conviene redibujarlos con MURO. Las capas ARQ-TABIQUES se
  conservan como están.
- Retiradas las órdenes heredadas sin datos BIM PUERTA, VENTANA, ESCALERA y
  TRAMA: use PUERTAARQ, VENTANAARQ o CARPINTERIA, y el HATCH de IngeCAD.
  El submenú «Legado» conserva CAMARA, SUPERFICIE, VERTPOLY y CURVAS3D.

## 1.49.06-dev — 08-12-2026

Pruebas contra las fuentes reales de IngeCAD (0.8.0) e IngeTrazo.

- TIPOLOGIAS: «Desde» y «Asignar» toman la selección del controlador de
  herramientas de IngeCAD (su contexto de herramienta no trae `selection` ni
  `document`); sin selección previa piden «designe» y siguen al designar. La
  ficha lee la misma selección.
- CUMPLIMIENTOCTE: el salto al elemento (doble clic o número en
  `-CUMPLIMIENTOCTE`) no seleccionaba ni encuadraba nada desde una
  herramienta; ahora toma el documento del controlador.
- ARQVALIDAR: el aviso de cara exterior se llama otra vez «cara exterior
  indeterminada» (con el motivo) y solo es incidencia en muros con capas que
  colocar. Un muro sin capas que separa dos recintos ya no ensucia la
  auditoría; CARAEXTERIOR y PROYECTOARQ lo siguen contando.
- Inventario de órdenes (`docs/INVENTARIO_ORDENES.json` y su tabla del
  manual) regenerado con PROYECTOARQ, CARAEXTERIOR, HEGLOBAL, TIPOLOGIAS y
  CUMPLIMIENTOCTE.

## 1.49.05-dev — 08-12-2026

- CUMPLIMIENTOCTE (y `-CUMPLIMIENTOCTE`): panel «Cumplimiento CTE» con una
  fila por exigencia y semáforo (rojo incumple; ámbar pendiente o a revisar;
  verde cumple; gris no aplica o no comprobado). Cada fila da el valor más
  desfavorable, el límite, el apartado del CTE y su alcance.
- Reúne lo que el plugin ya comprueba, sin cálculos nuevos: datos de partida;
  HE 1 (U de muros, cubiertas y huecos, permeabilidad al aire, factor solar
  por hueco como ayuda, condensaciones, K y qsol,jul); SUA 1 (altura de
  barreras de protección) y HS 5 (pluviales de cubierta). DB-SI, HS 3 y SUA 9
  aparecen como no comprobados: una lista sin rojos no es un proyecto que
  cumple.
- El detalle de cada fila lista los elementos implicados; doble clic (o su
  número en `-CUMPLIMIENTOCTE`) los selecciona y encuadra. El panel no es
  modal: se puede seguir dibujando y pulsar «Actualizar».
- Condensaciones (DB-HE 1, 3.3) en el panel para los muros de fachada y
  sótano con capas declaradas desde el exterior; cada composición se calcula
  una vez.

## 1.49.04-dev — 08-12-2026

- TIPOLOGIAS (y `-TIPOLOGIAS`): biblioteca de tipologías de muros, puertas y
  ventanas, pilares, forjados y soleras, y cubiertas. Se definen antes de
  modelar; cada elemento guarda el id de su tipología (`tipologia`) además de
  sus valores, así que la geometría no depende de la biblioteca y el contrato
  `.arqbim` no cambia.
- Estado de cada elemento frente a su tipología: vinculado, retocado a mano
  (con los campos que difieren), con tipología borrada o sin tipología.
- Cambiar una tipología actualiza sus elementos en el mismo Deshacer que los
  parámetros; los retocados a mano se respetan salvo que se pida incluirlos.
  Los forjados conservan su cara superior y las cubiertas heredan la identidad
  de sus estratos.
- «Desde» crea una tipología copiando el elemento seleccionado y lo vincula;
  «Asignar» vincula la selección; «Actualizar» pone al día los que difieren.
- Biblioteca de usuario (`tipologias.json` en la carpeta de configuración, o
  `ARQ_BIBLIOTECA_TIPOLOGIAS`): «Exportar» guarda las del dibujo y «Importar»
  las trae al siguiente proyecto sin pisar las que ya existen.
- Los tipos de muro conservan un id estable (renombrar en TIPOSMURO no
  desvincula sus muros); nuevas listas `column_types`, `slab_types` y
  `roof_types` en PARAMETROSARQ.

## 1.49.03-dev — 08-12-2026

- HEGLOBAL (y `-HEGLOBAL`): coeficiente global K y control solar qsol,jul del
  edificio (DB-HE 1, 3.1.1 y 3.1.2; Anejo A), comparados con Klim (tablas
  3.1.1.b/c, interpolado por V/A) y qsol,jul,lim (tabla 3.1.2).
- Medición por la cara interior de los recintos interiores: muros de fachada,
  sótano y medianera (btr = 0), suelos (terreno o aire), cubiertas, huecos,
  volumen V y superficie útil. Muros y cubiertas con capas toman la U de la
  biblioteca térmica; los huecos, su Uh declarada.
- Puentes térmicos (`puentes_termicos`): atlas del DA DB-HE/3 (valores Ψi,
  interpolados) para pilares en fachada, jambas, dinteles, capialzados,
  alféizares, frentes de forjado, encuentro con cubierta, esquinas, forjados
  sobre el aire y soleras. Longitudes medidas en el modelo. Sin grupo
  declarado se supone el desfavorable y el informe lo dice.
- `Datos` de HEGLOBAL: tipo de intervención, grupo del atlas por familia y U
  de suelos y cubierta sin capas (`general.he_global`, un Deshacer).
- Hsol;jul de las tablas 20 y 21 del DA DB-HE/1 (península y Canarias);
  `he_huecos.factores_solares` comparte g, Fsh y FF con la comprobación por
  hueco. Un dato que falta deja el resultado PENDIENTE, nunca cero.

## 1.49.02-dev — 07-12-2026

- PROYECTOARQ (y `-PROYECTOARQ`): datos de partida del proyecto en una sola
  ficha. Provincia y altitud dan la zona climática por la tabla B.1 del Anejo B
  del DB-HE (`zonas_climaticas`, transcrita de la edición de junio de 2022 del
  Código Técnico); se admite una zona fijada a mano (documento autonómico) y se
  registra su origen. Norte y usos (CEE, DB-HE, DB-SI) en la misma ficha. Al
  terminar lista los datos que faltan y los muros con cara exterior sin resolver.
- Una zona guardada como «de la tabla» que no coincide con la tabla se rechaza al
  cargar; cambiarla en PARAMETROSARQ, ZONACTE o VERANOCTE la marca como manual.
- Cara exterior de los muros de envolvente: si la geometría no la decide (muro
  que no toca el contorno), se resuelve por los recintos adyacentes. Los casos
  dudosos (dos caras exteriores, dos recintos interiores, ningún lado
  reconocible, cara distinta según la planta) se listan en ARQVALIDAR con el
  motivo, sin colocar capas en ellos.
- CARAEXTERIOR: lista los muros sin resolver, fija la cara con un clic en su lado
  exterior, `Auto` la devuelve a automática y `Fijar` convierte en fijadas todas
  las resueltas automáticamente, con un solo Deshacer.

## 1.49.01-dev — 07-12-2026

- Consolidación de las auditorías 1 a 6 (`auditoria/PLAN_CONSOLIDACION.md`). El
  puente `.arqbim` comprueba la estanqueidad antes de escribir y rechaza un
  `source_id` ajeno. Las unidades se exigen en metros en cubiertas, pluviales,
  estructura y HE. Sólidos con origen local lejos del origen (UTM). Claves de
  vértice por `Soldador`. El marco se guarda y restaura en EditSlab y en las
  ediciones de muro. Las ventanas de archivo caen a texto sin interfaz gráfica.
- MUROPARALELO: ficha «Muros paralelos» con tipo, espesor, distancia, número de
  muros, altura y cota base; opciones `Número` y `Ficha` por texto.
- Ventanas: la manilla queda en la cara hacia la que abre la hoja (el interior
  del recinto). Con `cara_exterior` fijada en el muro, la ventana abre siempre
  hacia el interior. La hoja abierta se dibuja en planta con su espesor.
- PARAMETROSARQ: pestañas Forjados y Cubiertas (plana e inclinada). FORJADO y
  CUBIERTAARQ arrancan con esos valores; también en `-PARAMETROSARQ`.
- ALZADOARQ: prueba de regresión de esquinas y escalonamientos.
- MEMORIACARP: la tarjeta usa la altura de eje de la manilla de la memoria;
  Actualizar informa de errores. HE, paleta, muebles solo 2D y capas heredadas:
  errores legibles en lugar de excepciones.

## 1.48.90-dev — 06-12-2026

- BLOQUE y -BLOQUE: ajuste de trasera a cara física recta, separación, cuatro
  anclajes, planta y montaje, previsualización común e inserción continua.
- Rechazo sin cambios si no cabe en el tramo o invade otra pared/pilar a su altura;
  guía caducada al cambiar el documento. La guía no se guarda como restricción.
- Ventanas nuevas cerradas, ángulo en ficha/texto y manilla vertical real;
  ventanas abiertas con palanca como la puerta. Puertas con herrajes enfrentados.
- Tiradores de barra para armarios y maleteros; proyecciones y volumen desde
  piezas cerradas. MEMORIACARP v6 avisa de planos desactualizados.
- Se conservan las carpetas instalables arquitectura_ingecad y arquitectura_ingetrazo.

## 1.48.89-dev — 06-12-2026

- Cotas editables para un muro recto seleccionado: longitud de referencia y
  espesor entre caras físicas, conservando el aspecto introducido en v1.48.88.
- Reutiliza la paleta y los agarres, conserva el inicio del muro, sus esquinas,
  carpinterías e identidades. Rechaza desconectar encuentros o dejar huecos fuera.
- Espesor de tipos con capas en lectura; los recintos se recalculan por sus caras
  interiores. Un solo Deshacer/Rehacer, sin cambios al cancelar o rechazar.
- Conserva las carpetas instalables arquitectura_ingecad y arquitectura_ingetrazo.


## 1.48.88-dev — 06-12-2026

- Cotas temporales editables para puertas y ventanas seleccionadas en muro recto;
  hoja y hueco diferenciados, distancias a paramentos/jambas reales, coma y cm.
- Validación compartida con la paleta, jamba inicial fija al variar ancho,
  un Deshacer/Rehacer y cancelación sin cambios; zoom no vuelve a analizar el modelo.
- Presentación ligera inspirada en las medidas de IngeTrazo, con resaltado al editar.
- Instalable con solo `arquitectura_ingecad` y `arquitectura_ingetrazo`, sin
  duplicar la extensión; instrucciones de sustitución y carga aislada verificable.

Fecha: 5-11-2026. Base: v1.5.1. Distribución de ensayo: no sustituye la versión de trabajo.

## 1.48.87-dev — 2026-12-06

**Usabilidad: perspectiva geométrica del conjunto.**

- PERSPECTIVAARQ y -PERSPECTIVAARQ: observador, objetivo, alturas sobre planta,
  ángulo horizontal, alcance y marco 4:3. Previsualización sin alterar el modelo.
- Proyección central de caras físicas con recorte previo a la división,
  ocultación geométrica, huecos y cámara inclinada; sin imágenes fotorrealistas.
- Imagen en el dibujo rotulada SIN ESCALA. Conserva Actualizar/Obsoletas,
  notas independientes, identidad y una transacción de Deshacer/Rehacer.
- Cámara vinculada a la planta por identidad; ausencia o datos dañados avisan
  y rechazan la actualización sin perder la vista anterior.
- Manual y aceptación ampliados para las dos órdenes; no se modifican anfitriones.

## 1.48.86-dev — 2026-12-06

**Usabilidad, mejora 4: qué aprovechar de bloques y vistas.**

- Biblioteca: favoritos y doce tipos recientes, filtros sin regenerar miniaturas.
- Colocación continua opcional y Ultimo, con la planta actual y UUID/Undo propios.
- ALZADOARQ Cara: dirección desde cara real, alcance configurable y recorte por planta.
- Previsualización sin entidades temporales; actualización vinculada al mismo muro
  y planta, rechazos explícitos y conservación de anotaciones independientes.
- Se mantienen los sólidos físicos compartidos, las vistas de catálogo y el aspa
  roja de inserción. Perspectiva geométrica en entrega posterior; sin fotorrealismo.

## 1.48.85-dev — 2026-12-06

**Usabilidad, mejora 3: datos incompletos y manual.**

- Guarda común del esquema antes de fichas, paleta, texto y Crear similar;
  avisos con campo, identidad y entidad, sin valores de creación supuestos.
- ARQVALIDAR localiza mobiliario y vistas incompletos. No se reparan ni se
  regraban los registros por seleccionarlos o consultarlos.
- Manillas en L: ejes de 5 y 12 cm, sección de 12 mm, pares reflejados, planta
  y volumen del material real. Herraje rígido tangente en hojas curvas.
- Correderas y ventanas comparten la proyección; se conserva un solo elemento
  de carpintería en el contrato. Memoria en representación 5 con Actualizar.
- Manual revisado: avisos, procedimiento de recuperación, medidas de manillas
  y actualización de planos. Detalle en docs/USABILIDAD_ETAPA3.md.

## 1.48.84-dev — 2026-12-06

**Usabilidad, etapa 2: selección y edición.**

- Paleta pública para planta y tipo de muro, ancho de hoja, mano y apertura de
  puerta, medidas y antepecho de ventana y dimensiones, giro y montaje del mueble.
- Doble clic abre la ficha propia. Crear similar se ofrece por separado en menú,
  barra y CREARSIMILARARQ, conservando la definición y creando otra identidad.
- Edición de INSERT paramétrico con referencias compartidas, escalas CAD,
  simetrías, validación de catálogo y restitución de atributos al Deshacer.
- Validación conjunta antes de mover varias carpinterías; geometría de varias
  paredes en lectura. Aceptar un valor igual no crea historial; editar un mueble
  no carga miniaturas de catálogo. Cada corrección incluye su prueba.
- 50 casos nuevos fallan en la base v1.48.83 y pasan con el cambio. Recorrido de
  ventana nativa, DXF y contrato documentados en docs/USABILIDAD_ETAPA2.md.

## 1.48.83-dev — 2026-12-05

**Auditoría v1.48.78, fase 4: auxiliares del modelador.**

- Edición, observador, reimportación y revisión reutilizan el código auxiliar
  bajo un paquete privado por carpeta. La carga y sus fallos los gestiona Python.
- Los paneles y reservas de cada ventana siguen siendo propios de su aplicación;
  no se cachean escenas ni datos del modelo. Un módulo fallido se puede reintentar.
- 17 casos nuevos: 16 fallaban en la base y uno es control. Incluyen concurrencia,
  identidades de código, carpetas, dos ventanas, Deshacer/Rehacer y reapertura IGZ.
- Medición reproducible de siete auxiliares antes/después, sin extrapolar sus
  resultados al arranque de la aplicación. No se añaden guardas Qt sin reproducir
  un fallo accesible; se vuelven a comprobar los límites y la validación vigentes.
- Se conservan las fases anteriores, los agarres, la paleta y las áreas por caras
  interiores. Anfitriones intactos. Detalle en docs/AUDITORIA78_FASE4.md.

## 1.48.82-dev — 2026-12-05

**Auditoría v1.48.78, fase 3: datos incompletos y documentación contrastada.**

- Pilares usados como obstáculos del baño: resolución de niveles y validación
  previa, con identidad BIM y manejador en el rechazo; no se inventa altura cero.
- Memoria de carpintería: manillas ausentes o con cajas inválidas se identifican
  antes de guardar marcas, catálogo o plano. Huecos y fijas siguen sin manillas.
- 36 casos nuevos: 29 fallaban sin las correcciones y 7 son controles. Cada
  corrección tiene su commit con prueba; recorrido nativo y alcance documentados.
- Manual: recintos bajo forjados horizontales parciales, oferta de pluviales por
  perfil, recuperación CSV, cabecera e historial; manifiesto de documentos reales.
- Se conservan las fases anteriores, los agarres, la paleta y las áreas por caras
  interiores. No se modifican los anfitriones ni se inicia la fase 4.

## 1.48.81-dev — 2026-12-05

**Auditoría v1.48.78, fase 2: comandos y ventanas nuevas.**

- CUBCSV y -CUBCSV conservan la cubierta y el archivo previo al corregir una
  ruta o un fallo de escritura; los errores de fuente se diagnostican.
- El cuadro de pluviales valida el punto sobre una copia y distingue el
  reintento de un fallo de restauración, que interrumpe con aviso explícito.
- Ventanas nuevas con ancho, altura y antepecho del dibujo en herramienta,
  ficha y texto; los modelos y elementos existentes conservan sus medidas.
- Se elimina el valor inicial de antepecho duplicado: 0,90 m sin configuración
  guardada, conservando cualquier valor que el proyectista haya guardado.
- 52 casos nuevos: 48 fallaban antes y 4 son controles. Cada corrección tiene
  su commit; alcance y recorrido nativo en docs/AUDITORIA78_FASE2.md.

## 1.48.80-dev — 2026-12-05

**Auditoría v1.48.78, fase 1: integridad de capas de recubrimiento.**

- UNIONESARQ registra las capas de partición y aislamiento antes de añadir sus
  contornos, también desde un dibujo que solo contiene los elementos fuente.
- Un único diario reversible conserva las identidades de capas nuevas; no se
  alteran las propiedades de las preexistentes ni se crean capas vacías.
- 15 pruebas nuevas: 10 fallaban en la base y 5 son controles; DXF, tres ciclos
  de historial y restauración ante fallo inducido. Recorrido de ventana nativa.
- Los agarres y la paleta de v1.48.79 se conservan. Alcance y pendientes en
  docs/AUDITORIA78_FASE1.md.

## 1.48.79-dev — 2026-12-05

**Usabilidad, etapa 1: muros y paleta contextual.**

- Tres agarres de referencia para cada muro recto, sin duplicar los de sus
  contornos. Traslado con carpinterías y conservación de las esquinas de muros
  rectos de su planta; recintos calculados por caras interiores.
- Previsualización del segmento de referencia y cancelación nativa; un único
  Deshacer/Rehacer por cambio confirmado. Se conservan identidades y datos.
- Paleta pública de muros y carpinterías con las operaciones de sus fichas,
  edición de selección homogénea validada antes de ejecutar y datos derivados
  en lectura. Los agarres de ejes y los de entidades ajenas se conservan.
- Corrección independiente de Deshacer: no añadir el atributo DXF de visibilidad
  cuando originalmente no existía.
- Límites y recorrido nativo en docs/USABILIDAD_ETAPA1.md. Las etapas 2–4 siguen
  pendientes; la perspectiva geométrica está autorizada y el fotorrealismo se excluye.

## 1.48.78-dev — 2026-12-05

**Auditoría v1.48.72, fase 6: rendimiento y separación de responsabilidades.**

- Una lectura de entidades compartida por propuesta y barridos en amueblado
  y baño. La regeneración agrupa las lecturas de detalles sin cambiar su orden.
- Las vistas reutilizan sus coordenadas locales por llamada y descartan
  conservadoramente sólidos fuera del alcance antes del recorte exacto.
  No se añade una caché persistente ni un nuevo índice espacial global.
- Configuración: lectura de controles separada y validación sobre una copia,
  con el mismo validador y persistencia. Un rechazo no altera la entrada.
- Huella de vistas: serializador separado, mismos bytes canónicos, esquema,
  identificadores y rechazo de no finitos; sin migraciones ni redondeo geométrico.
- Banco reproducible de cuatro flujos con DXF reutilizados, cinco muestras,
  contadores y SHA-256 de las salidas. Las pruebas no dependen de segundos.

Batería completa: **4207 correctas, 5 omitidas, 0 fallos, 0 errores**.
31 casos nuevos: 15 fallan sobre v1.48.77-dev y pasan ahora, más 16 controles.
La referencia anterior es la batería documentada de fase 4: 4176 correctas
más 5 omitidas, seguida de cuatro pruebas de versión/paquete.
Ruff: 1958→1957 avisos, ninguno nuevo. Recorrido nativo de amueblado, baño,
parámetros, regeneración y vistas con Deshacer/Rehacer y DXF sin errores.
Solo IngeCAD 0.8.0 e IngeTrazo 0.6.4.2; sin cambios en los anfitriones.
Se cierra la fase 6 del plan aceptado. Detalles en docs/AUDITORIA72_FASE6.md.

## 1.48.77-dev — 2026-12-04

**Auditoría v1.48.72, fase 4: transacciones, entrada y avisos.**

- Tab y Mayús+Tab conservan el texto cuando la herramienta devuelve False,
  sin emitir cambios ni reconstruir la vista previa.
- Las capas de contorno creadas por la regeneración participan en Deshacer y
  Rehacer, conservando identidad y propiedades; las preexistentes se respetan.
- EDITARARQ captura también los parámetros rechazados al leer la ficha o
  construir la orden. Cancelar no modifica el dibujo ni el historial.
- La propuesta de armario en IngeTrazo marca frente y cuerpo como pendientes,
  incluso al proponer pasar a nicho, sin sustituir la geometría anterior.
  Se conservan metadatos de terceros, Deshacer/Rehacer e IGZ.
- Exportar cambios aplica el mismo criterio en botón y menú. La importación
  interactiva fallida muestra un aviso, registra su traza y devuelve False.
- La lectura CAD y la aceptación Qt de cubiertas se rechazan antes del cambio.
  El resumen de pluviales se calcula antes de confirmar la transacción y una
  pendiente corregible repite su pregunta conservando las demás respuestas.

Batería completa: **4176 correctas, 5 omitidas, 0 fallos, 0 errores**.
52 casos nuevos: 31 regresiones rojo→verde sobre la base exacta v1.48.76-dev
más 21 controles. La referencia anterior es la batería documentada de fase 5:
4124 correctas y 5 omitidas. Ruff: 1958→1958 avisos, ninguno nuevo.
Recorridos visibles en IngeCAD 0.8.0 e IngeTrazo 0.6.4.2, sin modificarlos.
La fase 4 queda cerrada; sigue pendiente el resto de la fase 6.
Detalles en docs/AUDITORIA72_FASE4.md.

## 1.48.76-dev — 2026-12-04

**Auditoría v1.48.72, fase 5: documentación y defensas de representación.**

- Inventario generado desde las tres especificaciones reales: órdenes, variantes,
  alias, menú, barra, catálogo y valores iniciales de carpintería. El manual y
  su JSON se comprueban sin escribir mediante inventario_ordenes.py --comprobar.
- LEYENDAARQ aparece en menú y barra con icono, manteniendo el alias LY.
  El encabezado Capa y el espacio de los textos largos se corrigen tras
  reproducir sus solapamientos en la ventana nativa.
- Una miniatura vacía, degenerada o no finita muestra un aviso sin inventar
  una extensión. Las 138 miniaturas válidas conservan exactamente sus píxeles.
- Manual actualizado para cubiertas, particiones virtuales, carpetas de
  instalación, parámetros iniciales y límites del IFC oficial 0.6.4.2.
  Las filas históricas se conservan; las propuestas no se presentan como publicadas.
- Referencias de API y documentos técnicos se incluyen para el siguiente auditor.
  La guía remite al inventario exacto del dosier en lugar de cifras obsoletas.

Batería completa: **4124 correctas, 5 omitidas, 0 fallos, 0 errores**.
20 casos nuevos: 13 regresiones rojo→verde en la base exacta v1.48.75-dev
más siete comprobaciones del inventario generado. Referencia anterior: 4104
correctas y 5 omitidas en fase 3, seguida por las comprobaciones del cambio de versión.
Ruff: 1958→1958 avisos, ninguno nuevo. Recorrido visible de leyenda y aviso
con IngeCAD 0.8.0, perfil Planos 2D; solo se ensaya IngeTrazo 0.6.4.2.
No se modifican los anfitriones. La fase 4 y el resto de la fase 6 quedan pendientes.
Detalles en docs/AUDITORIA72_FASE5.md y docs/REFERENCIAS_API_AUDITORIA.md.

## 1.48.75-dev — 2026-12-04

**Auditoría v1.48.72, fase 3: incidencia 009 y tres optimizaciones revisadas.**

- BLOQUE selecciona el recinto por identidad de planta, admite desfases de suelo
  y conserva planta, recinto, cota real y altura de montaje de cada pieza.
- Los barridos y las capas de las puertas comparten la resolución de planta a
  partir de la base del muro y el antepecho; no confunden plantas a igual cota.
- Los pilares que atraviesan una planta conservan su efecto como obstáculos.
  Las piezas del baño, incluidos accesorios, no invaden las reservas de puertas.
- Una planta ambigua se rechaza sin cambios parciales. La aplicación conserva
  un único Deshacer y los identificadores al Rehacer.
- Se adaptan tres mejoras de la propuesta de Claude: lectura única de metadatos,
  cajas precalculadas y reutilización de piezas convexas por propuesta.
  Se conserva la propuesta exacta en 18 casos independientes. No se cierra la fase 6.

Batería completa: **4104 correctas, 5 omitidas, 0 fallos, 0 errores**.
55 casos nuevos: 38 regresiones rojo→verde sobre la base exacta v1.48.74-dev
más 17 controles conservados. Referencia anterior: 4049 correctas y 5 omitidas
en fase 2, seguida por las comprobaciones del cambio de versión a v1.48.74-dev.
Ruff: 1960→1958 avisos; ninguno nuevo por archivo/código/mensaje.
Recorrido visible de BLOQUE y ficha en IngeCAD 0.8.0, perfil Planos 2D:
cocina a 3 m, baño a 6 m, desfase de suelo 0,20 m y Deshacer/Rehacer.
Solo se prueban IngeCAD 0.8.0 e IngeTrazo 0.6.4.2, sin modificar sus fuentes.
Las fases 4 y 5 y el resto de la fase 6 quedan pendientes.
Detalles en docs/AUDITORIA72_FASE3.md y docs/RENDIMIENTO_P6.md.

## 1.48.74-dev — 2026-12-04

**Auditoría v1.48.72, fase 2: incidencias 001 y 003.**

- Puertas y ventanas comparten cerco enrasado y caras automáticas. El proyectista
  elige el límite de espesor; 0,20 m es un valor inicial, no una obligación.
- Ventanas y puertas correderas dibujan sus tapajuntas en planta desde las piezas.
- La vista previa incluye orden, color y nombre de las molduras; un papel
  desconocido se diagnostica. La actualización y Aceptar usan la misma validación.
- Un retranqueo incompatible se explica y bloquea Aceptar; la ficha permite
  corregirlo y retira el veredicto térmico anterior mientras existe el error.
- Catálogo Qt y texto cargan todos los parámetros de molduras, incluidos sus
  valores iniciales cuando el tipo no los define. No se normaliza un tipo parcial
  como si fuera un hueco ya colocado.
- Memoria, DXF, contrato y Deshacer/Rehacer conservan el límite elegido y la
  identidad del elemento. No se introducen tapajuntas curvos.

Batería completa: **4049 correctas, 5 omitidas,
0 fallos, 0 errores**. Referencia anterior: 4000 correctas y 5 omitidas en fase 1,
seguida por las comprobaciones del cambio de versión a v1.48.73-dev.
49 casos nuevos: 47 regresiones rojo→verde sobre la base exacta v1.48.73 y
2 controles de comportamiento conservado. No se retiran pruebas ni se añaden
omisiones. Ruff: 1960→1960 avisos, ninguno nuevo por archivo/código/mensaje.
Recorrido visible en IngeCAD y lectura IGZ oficial de IngeTrazo. Se prueban solo
IngeCAD 0.8.0 e IngeTrazo 0.6.4.2, sin modificar sus fuentes.
Las fases 5 y 6 quedan expresamente pendientes. Detalles en docs/AUDITORIA72_FASE2.md.

## 1.48.73-dev — 2026-12-04

**Auditoría v1.48.72, fase 1: incidencias 004 y 002.**

- Cada muro se valida de forma independiente. Una curva inválida no silencia
  los huecos incorrectos de otros muros; su propia carpintería queda identificada
  y se omite con el anfitrión inválido al exportar.
- Altas y bajas de falsos techos con la misma asignación de planta del editor,
  preservando el orden del contrato y otros recubrimientos.
- IngeTrazo conserva los grupos propios sin metadatos y con el espacio de nombres
  de Arquitectura vacío; aplicación transaccional con restauración ante fallo.
- Deshacer/Rehacer nativo, identidades estables de grupos y techos, recursos nuevos
  sin uso retirados al deshacer, guardado IGZ y reimportación.
- Manual actualizado y decisión registrada para la fase 2: el umbral de espesor
  de los tapajuntas será configurable por el proyectista; 0,20 m no es una obligación.

Batería completa: **4000 correctas, 5 omitidas,
0 fallos, 0 errores**. Base v1.48.72: 3987 correctas, 5 omitidas, 0 fallos.
13 regresiones nuevas rojo→verde. No se retiran pruebas ni se añaden omisiones.
Ruff sobre las mismas carpetas: 1961→1960 avisos, sin avisos nuevos por código/mensaje.
Se comprueban IngeCAD 0.8.0 e IngeTrazo 0.6.4.2 sin modificar los anfitriones.
Detalles y límites en docs/AUDITORIA72_FASE1.md.

## 1.48.72-dev — 2026-12-04

**Cierre de auditoría 3: ARQDIAG, particiones virtuales y PDF.**

- Contador por planta de mobiliario, cubiertas inclinadas y vistas fuente;
  excluye las piezas de representación para evitar duplicidades.
- Importación sincronizada de ayudas virtuales y comprobación de contenedores.
- Motor de recintos compartido: mover el límite en IngeTrazo recalcula áreas,
  volúmenes y falsos techos. Mide hasta las caras interiores de los muros y
  particiones físicos. Conserva IDs, grupos y mallas de otras plantas.
- API pública de documento, un solo paso nativo de Deshacer, tres ciclos de
  Deshacer/Rehacer, persistencia IGZ y aviso explícito ante una edición inválida.
- Recorrido automático visible en Planos 2D: dos plantas, muros, huecos, pilares,
  muebles, recintos, forjados, cubierta, cotas, sección, alzado y memoria;
  guardado de cuatro PDF A3 mediante el diálogo y el selector reales.

Batería completa: **3987 correctas, 5 omitidas,
0 fallos, 0 errores**. Base v1.48.71: 3968 correctas, 5 omitidas, 0 fallos.
19 casos nuevos: 18 regresiones rojo→verde y 1 recorrido de aceptación PDF.
No se retiran pruebas ni se añaden omisiones. Ruff, misma invocación sobre
ambas bases: 541→539 avisos, sin avisos nuevos por código/mensaje.
Detalle y límites en docs/AUDITORIA3_CIERRE.md. Comprobaciones posteriores a
la versión: test_spec y paquete, carga aislada y recorrido visible hasta PDF.
No se modifican IngeCAD ni IngeTrazo. No se amplía el retorno .arqcambios a
geometría virtual: las ediciones virtuales se conservan en IGZ.

## 1.48.71-dev — 2026-12-03

**Auditoría 3 — Parte 7: esquema canónico, desacople y trazabilidad.**

- Esquema declarativo de los ocho tipos de modelo, limpieza común de variantes,
  magnitudes y propiedades de clonado. Conserva extensiones, identidad y planta.
- Herramientas heredadas en legacy_tools, geometría/capas en legacy_support y
  operaciones de muro en wall_operaciones. Los alias conservan las mismas clases.
- Los errores de datos recuperables dejan diagnóstico acotado en ARQDIAG;
  los defectos de programación no se sustituyen por resultados vacíos.
- Inventario congelado de 115 órdenes, ayuda y perfiles; fuentes reales,
  derivados de cubierta, conversión y ciclos de edición/Deshacer/Rehacer.
- CI selecciona solo el instalable aunque exista también el ZIP de fuentes.

Batería completa: **3968 correctas, 5 omitidas,
0 fallos, 0 errores**. Base v1.48.70: 3938 correctas, 5 omitidas, 0 fallos.
30 casos nuevos: 26 regresiones rojo→verde y 4 comprobaciones de paridad.
Ninguna prueba retirada ni omisión nueva. Los 60 fallos citados en instrucciones
no se reproducen en este entorno. Ruff: 504→484 avisos, sin avisos nuevos
al comparar código/mensaje independientemente del módulo trasladado.
Detalle en docs/AUDITORIA3_PARTE7.md. Pruebas posteriores al cambio de versión:
test_spec, paquete aislado y ventana nativa de Planos 2D. No se modifican anfitriones.

## 1.48.70-dev — 2026-12-03

**Auditoría 3 — Parte 6: mobiliario, anclajes, módulos y conservación del marco nativo.**

- **001:** retira la rama inalcanzable de termo; conserva sus cuatro trazos canónicos.
- **002:** asientos rectangulares en su marco físico; respaldos y soportes orientados hacia fuera, también en mesas redondas y ovaladas. Volúmenes analíticos y símbolos de hasta 80 vértices. Se actualiza la caché de miniaturas.
- **003:** cuatro esquinas en el suelo y un valor por defecto compartido: posterior izquierda, conforme al criterio del propietario. La ayuda describe el catálogo real de 138 entradas.
- **004:** capacidad de módulos común para ficha, validación y línea: 12 en muebles con frente, 24 en librería/estantería y 4 en los equipos modulares juveniles. Se habilitan todos los tipos con frente.
- **Adicional:** el testigo de INSERT reconoce la geometría restaurada tras simetría y Deshacer sin ocultar transformaciones reales sobre el anclaje o en Z. No se modifica IngeCAD.

Batería completa: **3938 correctas, 5 omitidas, 0 fallos, 0 errores**.
Base v1.48.69: **3889 correctas, 5 omitidas, 0 fallos**. 49 casos nuevos:
43 regresiones rojo→verde y 6 de paridad; ninguna prueba retirada ni omisión nueva.
La instantánea R51 permanece sellada; su prueba declara las tres mesas corregidas
como excepciones adicionales y sigue exigiendo cambios de sus huellas geométricas.
Los 60 fallos citados en instrucciones no se reproducen en este entorno.
Detalle: docs/AUDITORIA3_PARTE6.md. Batería anterior al cambio de versión;
después pasan test_spec, las pruebas de paquete y la carga del ZIP aislado.
Recorrido en ventana nativa del perfil Planos 2D con vistas, anclajes, módulos y
simetría/Deshacer. No se añaden dependencias externas.

## 1.48.69-dev — 2026-12-03

**Auditoría 3 — Parte 5: persistencia atómica y catálogo de niveles corrupto.**

- **018 y Mejora 3:** contratos .arqbim y JSON de catálogos usan abrir_atomico, con temporales únicos en el mismo directorio y limpieza incluso si falla el cierre o la sustitución. Los CSV conservan UTF-8 con BOM; JSON usa UTF-8 sin BOM y LF. Se incluye el escritor en arq_shared.
- EXPORTARBIM no construye un segundo temporal ad hoc y exige elementos antes de abrir el destino.
- **020:** catálogo inválido como problema de documento, una sola incidencia y sin cascada de falsos datos o huérfanos. Se mantienen los diagnósticos independientes. La exportación exige restaurar un catálogo válido; no hay reparación automática, ni omisión por el primer handle, ni alturas inventadas.
- La lectura diagnóstica conserva las últimas alturas guardadas; las API estrictas rechazan la corrupción con CatalogoNivelesInvalido y una indicación de reparación.

Batería completa: **3889 correctas, 5 omitidas, 0 fallos, 0 errores**.
Base v1.48.68: **3854 correctas, 5 omitidas, 0 fallos**. 35 casos nuevos rojo→verde.
Ninguna prueba retirada y ninguna omisión nueva. Se adapta la carga aislada de la
biblioteca al paquete de datos y la expectativa antigua de exportación vacía ante
corrupción documental a la reparación explícita elegida en este encargo.
Los 60 fallos citados en instrucciones no se reproducen en este entorno.
Recorrido en ventana nativa: diagnóstico/cancelación sin cambiar el catálogo,
fallo real de sustitución sin temporal y contrato válido sin BOM.
Detalle: docs/AUDITORIA3_PARTE5.md. La batería precede a la versión; después pasan
test_spec, las pruebas de paquete y la carga del ZIP aislado con ambos anfitriones.

## 1.48.68-dev — 2026-12-03

**Auditoría 3 — Parte 4: robustez de consola, entrada de texto y niveles.**

- **005:** BLOQUE/-BLOQUE reciben «posterior izquierda» como texto literal y reconocen nombres visibles e identificadores sin distinguir mayúsculas al cambiar de tipo.
- **008:** la vinculación inicial elige el nivel más próximo a cota cero sin depender de su nombre y conserva la posición mediante el desfase. Se rechazan identificadores inexistentes antes de editar el catálogo.
- **010:** BORRARREJILLA termina con un aviso si la única rejilla está bloqueada, sin pregunta vacía ni cambios de modelo/historial.
- **007 y Mejora 4:** los errores de campo se pueden corregir; los fallos operativos de CSV y las cubiertas modificadas durante el cuestionario informan una vez y terminan. Una extensión CSV incorrecta repite solo la ruta. Los valores derivados de un intento rechazado no se conservan.

Batería completa: **3854 correctas, 5 omitidas, 0 fallos, 0 errores**.
Base v1.48.67: **3833 correctas, 5 omitidas, 0 fallos**. 21 casos nuevos rojo→verde,
ninguna prueba retirada y ninguna omisión nueva. Los 60 fallos citados en el encargo
no se reproducen en este entorno y no se atribuye su corrección a esta entrega.
Recorrido en ventana nativa: entrada literal, cambio de tipo, Deshacer/Rehacer y
cierres controlados de rejilla y CSV. No se modifican IngeCAD ni IngeTrazo.
Detalle del contrato de errores: `docs/AUDITORIA3_PARTE4.md`.
La batería funcional precede al cambio de versión; después se repiten `test_spec`
y las pruebas de paquete, y se valida el ZIP aislado con ambos anfitriones.

## 1.48.67-dev — 2026-12-03

**Auditoría 3 — Parte 3: conversión mm→m e inventario dimensional. Integración de Codex durante la ausencia de Claude.**

- **017:** convierte cámaras `p`, `q`, `lado` y `profundidad`, y tolerancia de paralelismo. Los perfiles de catálogo convierten `section_scale`, incluido su valor implícito, junto con ancho/canto.
- **Mejora 2:** declara magnitudes por esquema y detecta números sin clasificación. Distingue dimensiones CAD de ajustes SI, conteos, pendientes, normales y unidades de papel.
- Convierte las medidas declaradas de voladizo térmico sin alterar prestaciones. Conserva la precisión SI de carpinterías y los ajustes SI de pluviales, conforme a sus validadores actuales.
- Modelo sintético completo: muro recto/curvo, puerta/ventana, pilar, recinto, forjado, cubierta con catálogo y pluviales, vista, mueble y parámetros. Contrato y DXF reabierto coinciden; origen e historial permanecen intactos.

Batería completa: **3833 correctas, 5 omitidas, 0 fallos, 0 errores**.
Base v1.48.66 en este entorno: **3816 correctas, 5 omitidas, 0 fallos**; 0 fallos nuevos y ninguna prueba retirada.
Los 60 fallos preexistentes citados por Claude no se reproducen aquí; no se atribuye su corrección a esta entrega.
17 casos nuevos rojo→verde y sección regenerada en ventana nativa tras convertir.
Detalle, criterios SI y límites del escenario mm: `docs/AUDITORIA3_PARTE3.md`.
La batería completa precede al cambio de versión; se repiten `test_spec` y las pruebas de paquete después.

## 1.48.66-dev — 2026-12-03

**Auditoría 3 — Parte 2: carpinterías, armarios y cubiertas. Preparada para revisión e integración de Claude.**

- **011:** CARPINTERIA, PUERTAARQ y VENTANAARQ rechazan armarios y remiten a ARMARIOBIM o PROPIEDADESARQ, antes de sustituir datos.
- **012:** la tabla y la modificación de selección resuelven el maletero con el techo real, conservan la altura de puertas y la restauran al desactivarlo. Validan la división antes de editar; la altura total resuelta se distingue de la altura escrita de puertas mediante un argumento explícito.
- **014:** CUBIERTAARQ usa los muros originales designados por sus encuentros, sin duplicados. CUBCSV y -CUBCSV controlan la fuente inválida antes de pedir un archivo.
- **016:** -PROPIEDADESARQ sobre una cubierta remite a -CUBEDIT sin cuadros ni acceso a `wall_id`.

Batería funcional completa: **3816 correctas, 5 omitidas, 0 fallos, 0 errores**.
Base v1.48.65 en este entorno: **3799 correctas, 5 omitidas, 0 fallos**; 0 fallos nuevos y ninguna prueba retirada.
Los 60 fallos preexistentes citados por Claude no se reproducen en este entorno; no se atribuye su corrección a esta entrega.
15 regresiones rojo→verde, 2 casos adicionales de paridad de ficha y recorrido automatizado en ventana nativa.
Detalle y límites: `docs/AUDITORIA3_PARTE2.md`. La batería completa precede al cambio de versión;
se repiten `test_spec` y las pruebas de paquete tras cambiar los cinco ficheros de versión.

## 1.48.65-dev — 2026-12-03

**Auditoría 3 — Parte 1 (Codex). Integridad de muros y pilares al editar. Auditado e integrado por Claude.**

Entrega de Codex sobre v1.48.64-dev (5 parches, identidad `Urkoh00`, `git am` sin conflictos, 21 pruebas nuevas rojo→verde). Auditoría: SHA-256 verificado, base idéntica al commit `4035fc8`/ZIP v1.48.64, sin `round()` de identidad, sin comerciales ni terceros en núcleo (los `import ezdxf` añadidos están en pruebas; ezdxf ya es base del núcleo).

- **009 — Partir/borrar tramos de muro no pierde datos** (`wall_tools._props`): el segundo tramo conserva `layers`, `wall_role`, las `wall_constraints.KEYS` (`height_constraint`, `level_id`, `top_level_id`, `top_offset`, `base_offset`, `roof_id`, `top_reference`, `top_slab_id`) y `defense_type`/`void_ratio`, además de nombre, tipo, material, nivel, categoría, orden de capas y cara exterior. La curvatura se limpia cuando el tramo deja de ser curvo.
- **006 — `-MURO` por texto reconstruye el estado limpio** (`linea_ordenes`): al cambiar de modo o de tipo ya no arrastra claves obsoletas (`top_level_id`, `roof_id`, `top_slab_id`, `orden_capas`) que `normalizar_muro` había retirado.
- **013 — Pilares** (`columns`, `column_tools`): al fijar a altura libre se purgan también `base_offset` y `roof_id` (como en muros); al repetir un pilar con doble clic se copian sus `wall_constraints.KEYS` y su recubrimiento/aislamiento.
- **019 — Muros curvos conservan su clasificación** (`conversion_plan`, `conversion_ranges`): se calcula y propaga el rol también a los curvos, en la conversión directa y al combinar rangos de espesor; dejan de caer siempre a `muro`/`ARQ-MUROS`.

Batería: **3733 correctas, 9 omitidas**; 60 fallos preexistentes del anfitrión, 0 nuevos.

## 1.48.64-dev — 2026-12-03

**Integración de la segunda auditoría del propietario (Codex) — reparto de pluviales (#7) y puente de partición virtual (#3). Auditado e integrado por Claude.**

Entrega sobre v1.48.62-dev (6 parches, identidad `Urkoh00`). Auditoría: SHA-256 verificado, base idéntica al ZIP v1.48.62, `git am` sin conflictos, sin `round()` de identidad, sin comerciales ni terceros en núcleo. Portado a la rama actual (v1.48.63) sin pisar las mejoras de la segunda auditoría de Claude ni la auditoría 001–009.

- **Reparto de bajantes** (`pluviales_hs5.proponer_reparto`, `cubiertas_reparto`, `cubiertas_pluviales*`): `PLUVIALCUBIERTA` propone el número mínimo de bajantes, el DN y el área real por bajante según las tablas **4.7 y 4.8 del DB-HS5** (la capacidad limitante es el menor de sus máximos para la pendiente), corrige el área por intensidad una sola vez y rechaza pendientes por debajo del 0,5 %; **no inventa diámetros**. Ofrece «Aceptar el reparto propuesto» con **No** inicial; al aceptar, regenera recogidas, canalones, bajantes, mediciones, cuadro y contrato por edición de cubierta, en un único Deshacer. `-PLUVIALCUBIERTA` muestra la propuesta sin diálogos. Cambiar captación, geometría, intensidad, pendiente, sección o separación exige otra aceptación.
- **Ayuda de partición virtual en IngeTrazo** (`ingetrazo_ext/arquitectura_bim`, `arq_shared`): la extensión lee `virtual_partitions` (que ya escribe `exchange`), valida identidades, nivel, altura y puntos, y crea un grupo de aristas consecutivas editable en `ARQ-PARTICIONES-VIRTUALES`, **sin caras, sin `group.ifc` y sin `IfcVirtualElement`**. `group.ext.arquitectura` conserva `source_id`, `kind="virtual_partition"` y el registro completo; el recinto reutiliza sus caras ya recortadas (el importador no las recalcula). La lectura rechaza ayudas inválidas antes de crear la escena.
- **Prueba de ventana real** (`tests/test_auditoria2_particiones_extension`): el recorrido en IngeTrazo real se marca `skipif(not INGETRAZO_SRC)` como sus hermanas; la validación del contrato (rechazo de ayudas inválidas) corre siempre.

**Caveats de la entrega (anotados por Codex):** mover la ayuda virtual todavía **no** recalcula recintos en IngeTrazo; el recorrido completo hasta PDF sigue pendiente. Ambos quedan en la hoja de ruta.

Batería: **3712 correctas, 9 omitidas**; 60 fallos preexistentes del anfitrión, 0 nuevos.

## 1.48.63-dev — 2026-12-02

**Mejoras de la segunda auditoría del propietario (las que asume Claude). Cada una con prueba que falla primero.**

- **Abreviaturas a las órdenes BIM** (`__init__.py`, `_alias_cortos`): `PT`→`PUERTAARQ` (no `PUERTA`, bloque sin datos), `SU`→`SUPERFICIES` (no `SUPERFICIE`, etiqueta suelta); se retira `ES` hasta que exista una escalera con datos BIM. El alias del usuario en `acad.pgp` sigue ganando. Manual y `test_abreviaturas` actualizados.
- **`EXPORTARBIM` resume lo que no viaja** (`bim_export.avisos_limitaciones`): número de **límites virtuales** omitidos por IngeTrazo y **piezas de mobiliario** cuya clase declarada (`ClaseIFCDeclarada`) difiere de la transferida. No bloquea; mismo texto en `-EXPORTARBIM`.
- **Procedencia de unidades** (`exchange.build`, `bim_export`): tras convertir mm→m sobre una copia, el contrato recuerda el origen con `source_insunits`; sin conversión no aparece.
- **`CUBIERTAARQ` anuncia su límite** (`cubiertas_tools`): al empezar la orden, un eco explica que el automático admite patios con los aleros a igual cota, que con desnivel exige contorno convexo sin patios y que en los demás casos se definen paños manuales —antes el aviso llegaba cuando el algoritmo ya había fallado.
- **Menú «Legado» depurado** (`__init__.py`): se retiran del menú visible las órdenes que la ayuda marca «todavía no» (`ELEMENTOS`, `SELATRIB`, `HIPERVINCULO`, `LISTATEXTOS`, `ARMARIO`); siguen registradas como órdenes para no romper scripts.

Pendientes de esta auditoría: reparto de bajantes y puente de partición virtual (encargados a Codex); parche de `Matrix44` en IngeCAD (upstream, lo prepara Claude). Los hallazgos 005 (mm→m) y 006 (distinción fuera de tabla) ya estaban resueltos por el parcial 03.

Batería: **3688 correctas, 7 omitidas**; 60 fallos preexistentes del anfitrión, 0 nuevos.

## 1.48.62-dev — 2026-12-02

**Integración de R53 parcial 03 (Codex) — auditado e integrado por Claude.**

Entrega corregida (11 parches, identidad `Urkoh00`). Auditoría: SHA-256 verificado, base idéntica al ZIP v1.48.61 (`fe3ff4a0…`), `git am` sin conflictos, sin `round()` de identidad, sin comerciales ni terceros en núcleo. No pisa el trabajo de Claude (auditoría 001–009, propiedades a varios, ARQVALIDAR, leyenda, superficies, abreviaturas).

- **Rejilla** (`grids`, `rejilla_trazo`): el eje nativo se recorta **antes del círculo** de la burbuja conservando su referencia original y el vínculo pilar↔eje; al editar se conservan cotas y lado de crecimiento, en un único Deshacer; se reserva el espacio de los rótulos largos además del radio de las burbujas.
- **Unidades** (`unidades_exportacion`, `bim_export`, `linea_archivos`): la conversión **mm→m** exporta una **copia completa** en metros —coordenadas, espesores, alturas internas, diámetros de agarre, niveles implícitos, desfase vectorial pilar-eje y referencias— dejando el **original intacto**; confirmación explícita por `DialogCode` de Qt, y variante con guion **sin diálogo**.
- **Hidráulica** (`pluviales_hs5`, `cubiertas_pluviales*`): la capacidad **fuera de tabla** conserva la cubierta y registra el **estado pendiente sin DN ni sección inventados**, distinguiéndola de otros errores de entrada; se muestra y persiste en ficha, cuadro y contrato.

Batería: **3680 correctas, 7 omitidas**; 60 fallos preexistentes del anfitrión, 0 nuevos.

## 1.48.61-dev — 2026-12-02

**Correcciones de auditoría (001–009) y edición de propiedades a varios elementos (B2). Todo por Claude, con prueba que falla primero.**

Nueve incidencias verificadas y reparadas, de nuestro propio código:

- **006** `wall_network`: el espejo (`hinge`) de una carpintería en muro curvo se decide contra la **tangente local** `host.tangent(s)`, no contra la cuerda `host.u`, que cerca de los extremos de un barrido >180° la volteaba sin motivo. Ayudante `_hueco_espejado`.
- **007** `geom/curves`: `_wrap` por reducción modular segura (`atan2`), que rechaza ángulos no finitos en vez de colgarse; `_line_circle`/`_circle_circle` devuelven **un único punto** en tangencia, no dos idénticos.
- **005** `sync`: el `level_offset` recalculado del mobiliario se marca como cambio **solo cuando difiere** (antes se recalculaba pero no se marcaba y se perdía). Ayudante `_mueble_level_offset`.
- **004** `catalogo_constructivo`: el analizador STEP usa `ValueError` (capturado), no `assert` ni `AttributeError`, ante `(` ausente o referencia `#` malformada → aísla la entidad ilegible en vez de abortar toda la importación.
- **003** `TRAMA`: patrones reales (nombres ACAD válidos o `user_def` por ángulo), no nombres inexistentes (`U10_45_135`/`HORIZONTAL`/`VERTICAL`/`DIAGONAL`).
- **008** `vendor/walldetect`: con `$INSUNITS=0` se veta la unidad por el tamaño del dibujo (no asume mm a ciegas y no escala ×1000 un plano en metros).
- **002** `ingetrazo_ext/_arq_edit`: aplicar/guardar un tipo de muro conserva `wall_category` y propaga `orden_capas` (no reclasifica a 'fachada' una partición/medianera). Ayudantes `aplicar_tipo`/`entrada_muro`.
- **001** `ingetrazo_ext/_arq_edit`: exportar cambios valida el modelo editable con un error claro **antes** de pedir la ruta, en vez de un `KeyError` técnico. Ayudante `estado_editable`.
- **009** `roundtrip_model`: `preview_contract` regenera el cuerpo (`-cuerpo`) del armario en modo **'tabique'**, no solo 'adosado'. Copia de `arq_shared` byte-idéntica y `MANIFEST.json` al día.

Además, **B2** (edición ágil): `arq_properties.cambio_propiedades_multiple` aplica los mismos valores a **varios elementos** seleccionados en un solo Deshacer, informando de los incompatibles sin frenar al resto.

Batería: **3660 correctas, 7 omitidas**; 60 fallos preexistentes del anfitrión, 0 nuevos.

## 1.48.60-dev — 2026-12-02

**Integración de R53 (parciales 01 y 02) — Codex, auditado e integrado por Claude.**

Entrega del repositorio de entregas (23 parches, autor e identidad `Urkoh00`). Auditoría de Claude: SHA-256 verificado, base idéntica al ZIP v1.48.59 (`c1195f7b…`), `git am` de ambas series sin conflictos, sin `round()` de identidad, sin nombres comerciales ni terceros en núcleo. No pisa el trabajo de Claude (abreviaturas, LEYENDAARQ, superficies por planta, ARQVALIDAR-localiza).

*Parcial 01* (no venía en el ZIP59): manillas vinculadas a la hoja; cerco y tapajuntas ajustados a las caras construidas; cubierta real (pendiente con unidad y porcentaje, cotas en la referencia, rótulos con nombre y pendiente separados, medianeras sin faldón, edición `CUBEDIT`, exportación del cuadro); pluviales (canalones/bajantes) en Planos 2D; retirada de vehículos mal definidos conservando el aparcabicicletas.

*Parcial 02* (sobre la base 59): **alturas vinculadas** de muros y pilares a la cota nominal o a la cara inferior de un forjado real elegido por identidad (altura fija por defecto, validación e historial; al cambiar el espesor del forjado, los vinculados bajan); **figura acotada de NIVELES** con vista previa de espesor y edición conjunta de niveles/forjado/elementos en un solo Deshacer; **patios automáticos**, selección de exterior y patios en `CUBIERTAARQ`, y arranques distintos resueltos por nodos por lado con recorte al dominio real, en los casos convexos comprobados. Los casos con desniveles, cóncavos con desniveles o aleros incompatibles se rechazan con motivo antes de dibujar (honestidad BIM).

Pendiente para el parcial 03 (Codex): recorte de ejes de rejilla, exportación mm→m con confirmación explícita, y estado hidráulico de pluviales fuera de tabla.

Batería: **3635 correctas, 7 omitidas**; los 60 fallos restantes son preexistentes del anfitrión (carpintería y comparación con IngeTrazo), idénticos a la base 1.48.59, **0 nuevos**.

## 1.48.59-dev — 2026-12-02

**Documentación al dibujo (bloque B4) y ARQVALIDAR que localiza y selecciona (Claude).**

Todo asumido por Claude, sin cuota de Codex, reutilizando lo que ya existía.

*Cuadro de superficies por planta* (`arquitectura/superficies.py`): `SUPERFICIES` gana la opción **P (Por planta)**. `table()` lleva ahora la planta (`level`) de cada recinto; `agrupar_por_planta()` agrupa y subtotaliza por planta ordenada por cota (de `levels.load`), con total de edificio, y `layout_por_planta()` apila un sub-cuadro por planta con su rótulo y una fila **TOTAL EDIFICIO**. Es presentación del mismo cuadro: no recalcula geometría ni usa `round()` para decidir la planta. No se duplicó el cuadro por recinto, que ya existía.

*Leyenda de capas y materiales* (`arquitectura/leyenda_cad.py`, nueva orden `LEYENDAARQ`, abreviatura `LY`): dibuja en la planta, derivado del propio dibujo, las capas `ARQ-` **con contenido** (descripción legible curada; las no catalogadas se humanizan) con su **muestra de color** (segmento con el color ACI real de la capa) y los **materiales constructivos en uso** (de los tipos de muro y del catálogo) con su clase. En la capa `ARQ-LEYENDA`; se actualiza en su sitio (A), cambia la altura de texto (T) y se deshace en un paso. Abreviatura `LY` sin choque con IngeCAD, filtrada por perfil. Registrada en la ayuda y con recorrido en el arnés R40.

*ARQVALIDAR localiza y selecciona* (`arquitectura/quality.py`): `audit_architecture` devuelve `localizables` —cada aviso ligado a un elemento con sus `handles` (para seleccionarlo) y su `id` BIM, deduplicados por texto— conservando los handles que `integrity.audit` ya daba y añadiéndolos en los sitios por-elemento (muro: eje/parámetros/altura hasta cubierta; pilar: centro; cubierta; XDATA>255). `incidencias` (texto) se mantiene igual para los consumidores. `validar_arq` numera las incidencias localizables y **`ARQVALIDAR N`** va a la Nª y la **selecciona y encuadra** reutilizando `integrity.highlight` (IngeCAD 0.8 `select_entities` + `zoom_to_window`). Sigue siendo de solo lectura.

Pruebas nuevas que fallan sin cada cambio. Batería **3531 correctas, 7 omitidas**; los 60 fallos restantes son preexistentes del anfitrión, ajenos a estos cambios.

## 1.48.58-dev — 2026-12-02

**Abreviaturas de orden editables, en la mesa del PGP de IngeCAD (Claude).**

Bloque B2 de la hoja de ruta 2D, asumido por Claude sin cuota de Codex. El propietario pidió abreviaturas en lugar de combinaciones de teclas (Ctrl/Alt/AltGr/Mayús) y que no interfieran con las de IngeCAD.

- `arquitectura/__init__.py` amplía `_alias_cortos` de **11 a 27** abreviaturas para las órdenes más usadas: `MU`→MURO, `MP`→MUROPARALELO, `MC`→MUROCURVO, `CM`→CURVAMURO, `EM`→ESTIRAMURO, `PM`→PARTEMURO, `DM`→DIVIDEMURO, `UA`→UNIONESARQ, `PI`→PILAR, `CA`→CARPINTERIA, `PT`→PUERTA, `HU`→HUECOARQ, `RC`→RECINTO, `FO`→FORJADO, `NI`→NIVELES, `CU`→CUBIERTAARQ, `CT`→COTAMUROS, `TM`→TIPOSMURO, `LM`→LINEASAMURO, `EB`→EXPORTARBIM, `AV`→ARQVALIDAR, `EA`→EDITARARQ, `PV`→PARTICIONVIRTUAL, `ES`→ESCALERA, `AZ`→ALZADOARQ, `SX`→SECCIONARQ, `SU`→SUPERFICIE.
- Se entregan en la **misma tabla PGP** de IngeCAD (sintaxis de AutoCAD, `MU, *MURO`); el usuario las adapta o amplía en `~/.config/IngeCAD/acad.pgp` y **su definición prevalece** sobre la del plugin (semántica PGP: por defecto → plugin → sitio → usuario).
- **Sin solape** con los alias que IngeCAD ya usa: si una abreviatura chocara, el anfitrión la ignora (`host.add_alias`). El filtro solo publica abreviaturas cuyas órdenes existen y están disponibles en el **perfil activo** (`perfiles.disponible`), de modo que `EXPORTARBIM` no aparece en perfil `planos`.
- Solo las órdenes **más usadas** llevan abreviatura (no todas); el resto se teclea por nombre completo.
- `tests/test_abreviaturas.py` (nuevo, falla sin el cambio): cada abreviatura resuelve a una orden real, ninguna choca con `DEFAULT_ALIASES` de IngeCAD, cubre las más usadas pero no todas, y comprueba la semántica PGP (el alias del usuario gana vía `core.aliases.resolve`).
- Nueva sección «Abreviaturas de orden» en el manual, con la tabla completa y cómo personalizarla.

Batería **3514 correctas, 7 omitidas**; los 60 fallos restantes son preexistentes del anfitrión (cadena de comparación con IngeTrazo y carpintería), ajenos a este cambio.

## 1.48.57-dev — 2026-12-01

**Representación de cubierta al estilo del LISP y biblioteca 2D que abre al instante (Claude).**

Dos mejoras que ahorran horas de delineación y de espera, implementadas por Claude reutilizando el motor y sin tocar su geometría.

*Cubierta — nuevas salidas de representación* (módulos nuevos `arquitectura/cubiertas_representacion.py` y `arquitectura/cubiertas_representacion_cad.py`), todas derivadas del modelo ya resuelto, sin recalcular geometría ni usar `round()` para identificar faldones:
- **Cuadro de superficies** real (inclinada) y proyectada (en planta) por faldón, con totales.
- **Flechas de pendiente** en la dirección de máxima pendiente descendente, con su porcentaje.
- **Cotas de cumbrera** (y aleros), tomadas de la clasificación de aristas.
- **Nombres de faldón** estables `F1…Fn`.
- **Curvas de nivel** con equidistancia elegible (isocota del plano de cada faldón recortada a su contorno).
- Se dibujan como entidades derivadas y etiquetadas en sus capas (`ARQ-CUB-NIVEL`, `ARQ-CUB-PENDIENTE`, `ARQ-CUB-COTA`, `ARQ-CUB-NOMBRE`, `ARQ-CUB-CUADRO`), enganchadas en la regeneración de la cubierta (`ActualizarCubiertas`) de forma **no destructiva**. Nacen **desactivadas** en el modelo, para no cambiar las cubiertas que no las piden. `huella_entrada` ignora la clave `representation` (es presentación, no geometría): cambiar la equidistancia no re-resuelve la cubierta.
- Verificado con el caso de referencia del manual del LISP (planta 80 m², pendiente 32 %): 4 faldones, proyectada total 80 m², real total 80·√(1+0,32²), cumbrera +1,28 m.

*Biblioteca de amueblado (`BLOQUE`) — carga inmediata.* El minuto de apertura no estaba en los datos (construir el símbolo 2D y el 3D de las 142 piezas cuesta <0,6 s cada uno) sino en renderizar 142 miniaturas `QPixmap` con `QPainter` de golpe al abrir la galería. `arquitectura/muebles_miniaturas.py` añade `icono_cacheado`: sirve la miniatura de la memoria de la sesión o de un PNG en disco y solo la dibuja la primera vez por pieza y versión de dibujo (`RENDER_VERSION`); las aperturas siguientes, incluso en sesiones nuevas, son inmediatas. La clave de caché es un hash de la definición de la pieza (no `round`), y la caché es tolerante a fallos de disco.

Pruebas nuevas que fallan sin el cambio: `tests/test_cubierta_representacion.py`, `tests/test_cubierta_curvas_nivel.py`, `tests/test_cubierta_representacion_cad.py`, `tests/test_muebles_miniaturas_cache.py`.

## 1.48.56-dev — 2026-12-01

**`ARQIMPORTAPLANTAGEN` admite el contrato `plantagen_bim_bridge` 1.1.0 de Croquis2D (Claude), perfil `planos`/`bim`.** Cierra la mitad nuestra de la integración con Croquis2D, una vez que la v10.3 cumplió la orden (cabecera limpia, vocabulario `salon`/`patio`, 1.1.0). En `arquitectura/plantagen_lectura.py`:

- `validar()` acepta `schema_version` **`1.0.0` o `1.1.0`** (sigue rechazando cualquier otra, p. ej. `2.0.0`), y conserva la versión real en la cabecera leída.
- `TIPOS`: nuevo `muro_patio → ('fachada', 'Muro de patio')` — el muro de patio es envolvente (IsExternal); el motor no tiene categoría «patio» propia y la capa específica `02_MUROS_PATIO` la aporta el productor.
- `USOS`: nuevo `patio → 'Patio'`.

Test nuevo `test_contrato_1_1_0_admite_muro_patio_y_uso_patio` (falla sin el cambio, pasa con él). El `planta_bim.json` real de Croquis2D v10.3 importa con **0 descartes** (12 muros + 9 huecos + 5 recintos). No se tocan los datos ricos del contrato (carpintería, `orientationConfirmed`, `prebim_avisos`): el importador los ignora sin romper (su aprovechamiento queda como mejora futura). Batería **3558 correctas, 5 omitidas, 0 fallos** contra IngeTrazo 0.6.4.2.

## 1.48.55-dev — 2026-12-01

**Propuesta upstream T-15: clases de mobiliario y equipos en el escritor IFC de IngeTrazo (preparada por Codex, revisada, auditada y depositada por Claude).** Solo documentación: **no cambia ningún archivo de ejecución del plugin** ni IngeTrazo publicado; no se envía (sin PR, incidencia, push ni comunicación externa). Se depositan en `docs/propuestas_upstream/ingetrazo/`:

- **`0006-ifc-furniture-sanitary-appliance-classes.patch`**: añade `IfcFurniture`, `IfcFurnishingElement`, `IfcSanitaryTerminal` e `IfcElectricAppliance` a `core.bim.IFC_CLASSES`, con sus atributos y enumeraciones (TABLE/DESK/CHAIR/SHELF/BED/SOFA…, TOILETPAN/WASHHANDBASIN/SHOWER/BATH/SINK/BIDET, etc.); `3D_PRINTER` y `CUTTING_PLOTTER` como ObjectType USERDEFINED. Conserva colocación, material, cantidades geométricas, propiedades y jerarquía espacial; no inventa `GrossWeight` ni densidades.
- **`0007-ifc-furnishing-explicit-declarations.patch`**: adaptador que lee la intención conservada por el plugin en `group.ifc['psets']['ARQ_Mobiliario']` (`ClaseIFCDeclarada`, `TipoIFCDeclarado`, `TipoPersonalizado`) solo cuando la pieza sigue etiquetada como proxy. Entregado aparte por conocer esa convención del productor.

Cobertura honesta: de **127 piezas físicas** del contrato R52, las cuatro clases cubren **114**; las otras 13 (6 `IfcSystemFurnitureElement`, 2 `IfcBoiler`, 1 `IfcSpaceHeater`, 1 `IfcUnitaryEquipment`, 2 `IfcElectricDistributionBoard`, 1 `IfcDiscreteAccessory`) quedan como proxy con identificador pendiente; no se reclasifican para aparentar cobertura completa.

Verificación de Codex (rama aislada): ejemplo de cuatro familias → 4 proxies del escritor oficial frente a **4 clases correctas y 0 proxies** con la propuesta; catálogo completo → 127 proxies oficiales frente a **114 clases + 13 proxies fuera de alcance**, conservando los 127 GUID, las plantas y los volúmenes (float32), con **validación EXPRESS sin errores** en IFC4 e IFC4X3_ADD2. Anfitrión aislado 424 correctas; batería del plugin 3557 contra IngeTrazo publicado (el plugin no cambia). `ifcopenshell` solo en pruebas/lectura, nunca como dependencia de ejecución; sin SketchUp/OpenSKP.

Verificación de Claude: SHA256 confirmado (`6d7d44ed…`); identidad `Urkoh00` en los tres parches; el parche de plugin toca **solo `docs/`**; sin `round` para identidad; T-15 registrado en `docs/REGISTRO_UPSTREAM.md` (Preparada, sin enviar). `test_registro_upstream` y los tests de versión verdes.

## 1.48.54-dev — 2026-12-01

**Baño accesible BIM y 38 equipos para centros juveniles (R52 de Codex, revisado e integrado por Claude), perfil `planos`/`bim`.** El catálogo pasa de 91 a **142 piezas** (128 con objeto 3D físico). Nuevos módulos `accesibilidad_bano.py`, `bano_distribucion.py`, `muebles_accesibles.py`, `muebles_juveniles.py`, `muebles_deporte.py`, `muebles_cultura.py`, `muebles_informatica.py`, `muebles_fisicos.py`, `muebles_r52_tipos.py`.

- **Baño accesible** (prioridad, imprescindible), con base normativa verificada (CTE DB-SUA, Orden VIV/561/2010, Decreto 135/2018 de Extremadura; fuentes en `docs/r52/FUENTES_OFICIALES.json` y `NORMATIVA_Y_ALCANCE.md`): inodoro accesible, barra fija, barra abatible, barra en U y asidero vertical, lavabo sin pedestal, espejo inclinable, ducha enrasada con pendiente a sumidero y asiento abatible, grifería y pulsador de asistencia; ayudas 2D de transferencia 0,80×1,20 m y giro Ø1,50 m; amueblado transaccional de "aseo accesible" en un solo Deshacer.
- **38 equipos juveniles**: informática y fabricación (mesa de ordenadores, silla de oficina, torre, monitor, **impresora 3D** abierta y de cerramiento, **plotter de corte**, rack de bobinas, armario opaco), skatepark de interior (quarter pipe, mini rampa, fun box, cajón/ledge, grind rail, bank, manual pad, pirámide), parkour y calistenia (muro, plataformas, barras de salto, estructura, dominadas, paralelas, anillas, espaldera, barra fija), danza (barra de ballet mural y de pie, aro y telas aéreas, espejo de sala), juegos (ping-pong y plegada, futbolín, mesa de juegos, silla apilable) y fotografía (mesa de revelado, ampliadora).
- **Medición** (parche R52-3): distingue la **altura de montaje** de la cantidad; las piezas de pared/techo (barras, espejos, aro y telas aéreas) se sitúan a su cota sin falsear el metrado.
- **Clases IFC** declaradas en el contrato (`params.ifc_class`/`predefined`/`object_type`, conjunto `ARQ_Mobiliario`); como IngeTrazo 0.6.4.2 aún no admite IfcFurniture/IfcSanitaryTerminal/IfcElectricAppliance/IfcFurnishingElement, las piezas viajan como `IfcBuildingElementProxy` con su ObjectType (ver `docs/r52/PROPUESTA_CLASES_IFC.md` y el encargo upstream **T-15**).

Verificación de Claude: SHA256 confirmado; identidad `Urkoh00`; sin `round` para identidad; sin librerías de terceros ni de SketchUp en el núcleo (solo procedencia negativa en docs). Render isométrico propio de las 48 piezas 3D nuevas → sólidos estancos (volumen>0) con alturas de montaje correctas. 4 parches aplicados limpios sobre v1.48.53. Batería **3557 correctas, 5 omitidas, 0 fallos** contra IngeTrazo **0.6.4.2 real**.

## 1.48.53-dev — 2026-11-30

**Instalación de la extensión de IngeTrazo en una sola carpeta (Claude).** El ZIP incluye ahora la carpeta **`arquitectura_ingetrazo/`** lista para copiar en la carpeta de plugins de IngeTrazo: **una sola carpeta**, con `arquitectura_bim.py`, los módulos `_arq_*` y `arq_shared/` **anidado dentro** —tan simple como copiar `arquitectura/` en IngeCAD—. Motivación: IngeTrazo (`core/extensions.py`) admite que una extensión sea un fichero `.py` **o una carpeta-paquete con `__init__.py`**; el reparto anterior en ficheros sueltos no lo imponía IngeTrazo. Con `arq_shared/` anidado deja de aparecer al nivel superior de la carpeta de plugins, donde el descubridor lo tomaba como una extensión más.

- Nuevo `ingetrazo_ext/__init__.py` con `setup` **perezoso**: importar el paquete no arrastra `arquitectura_bim`/`arq_shared` (que requieren el núcleo de IngeTrazo), así que las pruebas y el árbol de desarrollo no cambian; el módulo real se carga por ruta cuando IngeTrazo llama a `setup(app)`.
- `scripts/empaquetar.py` emite `arquitectura_ingetrazo/` como copia de la misma fuente (sin deriva). `scripts/comprobar_paquete.py` verifica, **en IngeTrazo real**, que la carpeta única carga como paquete con `setup`, que `arq_shared` queda anidado (no hermano) y que importarla no arrastra el núcleo del editor; además comprueba que la carpeta instalable no difiere de la extensión.
- El árbol de desarrollo sigue en `ingetrazo_ext/` (los 38 tests que lo referencian no se tocan). README y manual actualizan la instrucción de instalación.

Batería verde contra IngeTrazo 0.6.4.2 real; carga aislada en ambos anfitriones y de la carpeta única verificada.

## 1.48.52-dev — 2026-11-30

**Siete piezas 3D detalladas (R51 de Codex, revisado e integrado por Claude), perfil `planos`/`bim`.** Segunda pasada de detalle (encargo R51) sobre las piezas que la verificación de R49 señaló como caja simple de 6 caras. Nuevo módulo `muebles_detalle3d.py`; se detallan desde la misma definición (planta/alzado/sección):

- **`ducha`** — plato con pendientes reales hacia un sumidero y rejilla.
- **`panel_ducha`** — columna con rociador superior y mando/grifería salientes.
- **`mampara`** — marco perimetral y espesor físico del vidrio (ya no es una lámina).
- **`split`** — unidad interior con chaflanes y lamas de impulsión inferiores.
- **`cuadro_electrico`** — puerta rehundida con tirador y herrajes.
- **`contadores`** — puerta y rejilla de ventilación en relieve.
- **`electrodomestico`** — puerta y tirador discretos; se mantiene genérico (sin parecerse a un modelo concreto).

Se conservan las 91 definiciones, sus clases IFC y sus anclajes; las otras 70 piezas físicas y las 14 ayudas 2D quedan idénticas. Símbolos de 12–52 vértices, sin curvas añadidas. **Verificación independiente de Claude:** render isométrico propio de las 7 piezas → pasan de 6 a 22–83 caras, sólidos estancos, anclaje correcto (esquina posterior-izquierda al suelo).

**Reserva previa documentada, no corregida en R51:** SIMETRÍA sobre una pieza con portador INSERT seguida de Deshacer puede restaurar el INSERT y sus metadatos (posición correcta) pero **conservar el marco XDATA reflejado al exportar** (p. ej. (2,3)→exporta (2,−3)). Afecta a cualquier pieza con portador INSERT, no solo a las 7; se reproduce también en v1.48.51 original. El 2D queda bien, la exportación no → es un fallo de integridad BIM. Reproductor: `scripts/diagnosticar_simetria_r51.py`. Corrección global pendiente de entrega propia (hallazgo registrado como prioridad alta). No se modifica `frame.py` ni IngeCAD aquí.

Verificación de Claude: SHA256 confirmado; identidad `Urkoh00`; sin `round` para identidad; `import ezdxf` solo en un test (no en núcleo); «SketchUp» solo en procedencia negativa. 9 parches aplicados limpios sobre R48B/R50/R49. Batería **3412 correctas, 5 omitidas, 0 fallos** contra IngeTrazo **0.6.4.2 real**.

## 1.48.51-dev — 2026-11-30

**Capas de muro: eje recto necesario y propuesta upstream (R48B de Codex, revisado e integrado por Claude), perfil `bim`/`termico`.** Se integra sobre v1.48.50 (R49+R50). Dos partes:

- **Plugin.** La extensión de IngeTrazo detecta la capacidad real de `object_issues` y **solo entrega capas de material cuando el muro tiene un eje recto válido**; a los muros curvos no se les asigna un marco plano incorrecto (conservan su advertencia). El contrato de exportación no cambia. Nuevo `scripts/verificar_capas_r48b.py` (contrasta el IFC real con las caras y cantidades de la misma definición) y un ensayo opcional de cadena activado por `ARQ_R48B_INGETRAZO_PROPUESTA`, que carga una copia **aislada** de IngeTrazo parcheada en un subproceso, dejando intacto el anfitrión publicado (se omite si no se define la variable).
- **Propuesta upstream (no aplicada).** La propuesta `0005-ifc-layered-wall-material-frames.patch` (permitir capas en muros, losas y cubiertas orientando el marco de material por el **eje dirigido** del muro, ajustando BRep y colocación para conservar la geometría mundial, manteniendo el rechazo en IfcSpace, sin usar `round()` para identificar vértices) se **deposita** en `docs/propuestas_upstream/ingetrazo/` y se documenta en `docs/R48B_CAPAS_IFC_PROPUESTA.md` y `docs/REGISTRO_UPSTREAM.md`. **No se aplica al plugin, no se envía por PR ni por incidencia, no se confunde con una mejora ya publicada en IngeTrazo**; se probó solo contra la etiqueta 0.6.4.1.

Límite vigente: IngeTrazo 0.6.4.1/0.6.4.2 publicado **sigue rechazando** las capas de IfcWall (`object_issues`); se conservan en el IGZ con su aviso a la espera de que la propuesta se valore upstream. Verificación de Claude: SHA256 confirmado; identidad `Urkoh00`; sin `round` para identidad (el parche upstream incluso **elimina** una identidad por `round` en el anfitrión); sin libs de terceros en el núcleo. Batería **3293 correctas, 5 omitidas, 0 fallos** contra IngeTrazo **0.6.4.2 real**.

## 1.48.50-dev — 2026-11-30

**Adaptación a IngeTrazo 0.6.4.2 y comparación de cantidades (R50 de Codex, revisado e integrado por Claude), perfil `bim`/`termico`.** Se integra sobre v1.48.49 (R49). Novedades:

- **Objetivo 0.6.4.2.** La CI y el ensayo de la cadena identifican IngeTrazo **0.6.4.2** mediante `VERSION_ENSAYADA`, conservando el umbral de capacidades `CADENA_ACTUAL=(0,6,4,1)`. La guarda sigue siendo una comparación de versión real (`> CADENA_ACTUAL`), **no** una aceptación indiscriminada: la protección de R48 se mantiene íntegra y las capas de IfcWall se conservan en el IGZ con su aviso (el escritor aún las rechaza).
- **Comparar cantidades de Arquitectura…** (extensión IngeTrazo, Modelo BIM/Térmico). Contrasta los valores del contrato con `core.takeoff.takeoff` sobre la escena, usando los **mismos objetos y GlobalIds** que el IFC. Vincula cada fila con el GlobalId nativo (no identifica por nombre ni coordenadas); distingue coincidencia, diferencia, cantidad nativa ausente, unidad distinta, referencia inválida, magnitud desconocida y objeto de origen ausente; declara las unidades sin deducirlas por sufijos; **publica el margen y no redondea para decidir igualdad** (coherente con la regla del proyecto). Permite seleccionar el objeto de una discrepancia y **guardar filas y avisos en CSV** (los avisos se conservan incluso con cantidades iguales). Es una consulta: no crea comandos ni modifica referencias, geometría o materiales.
- **Exportar escena a USDZ…** delegando jerarquía, transformaciones, unidades y materiales en `formats.usd.save_usdz` (no se escribe otro exportador). USDZ es presentación, sin prometer semántica ni identificadores IFC extremo a extremo. **Límite descubierto y protegido:** en 0.6.4.2 un grupo visible con un cubo oculto podía exportar ese cubo; R50 **rechaza esa salida antes de crearla** y conserva intacto el archivo previo si falla.
- **Reservas vigentes documentadas** (no se anuncian resueltas): NetArea de recubrimientos distinto, relación recubrimiento–pilar ausente, otras clases/relaciones IFC pendientes. `docs/r50/` recoge el estudio previo, el informe, las incidencias y la procedencia.

Verificación de Claude: SHA256 de la entrega confirmado; 9 parches auditados (identidad `Urkoh00`, sin `round` para identidad, sin libs de terceros, «SketchUp» solo en procedencia negativa); símbolos `core.takeoff.takeoff`, `formats.usd.save_usdz`, `core.ifc_identity.element_guids` presentes en 0.6.4.2. 8 de 9 parches aplicaron limpios sobre R49; solo documentación (`MANUAL.md`) requirió fusión por el bump de R49. Batería **3288 correctas, 4 omitidas, 0 fallos** contra IngeTrazo **0.6.4.2 real** (`it642`).

## 1.48.49-dev — 2026-11-30

**Biblioteca paramétrica de mobiliario ampliada (R49 de Codex, revisado e integrado por Claude), perfil `planos`/`bim`.** El catálogo pasa de 27 a **91 piezas**: 77 con **objeto 3D físico** (planta, alzado y sección derivados de una sola definición) y 14 ayudas solo 2D. Novedades principales:

- **Anclaje al suelo.** Toda pieza ancla en la **esquina posterior-izquierda sobre el plano de suelo** de su planta (`muebles_catalogo.definicion`: `base=0.0`, `punto_insercion="superior_izquierda"`; `muebles_piezas.construir`: `z0 = inferior·alto`, base en `z=0`), reasignable a la planta.
- **Cocina.** Los módulos llevan **puertas y tiradores frontales**; las miniaturas muestran los tiradores con cálculo de líneas ocultas.
- **Carpintería.** **Tapajuntas y manillas** en planta desde las piezas de carpintería; puerta de referencia verificada en **12 orientaciones** (manilla interior conservada, exterior reflejada respecto al eje de la hoja).
- **Amueblado.** Amueblado automático de recintos sin ocupar las puertas, en un solo Deshacer; selección por miniaturas.

**Verificación independiente de Claude (no la del atlas de Codex):** render isométrico propio de las 77 piezas 3D desde `muebles_modelo.solido` → las 77 producen **sólidos estancos con volumen>0** y punto de inserción correcto (esquina posterior-izquierda al suelo). Las cruces "sobre la cara superior" de imágenes previas eran un artefacto de dibujo del atlas, no el anclaje real. Se señalan ~7 piezas mínimas (cajas de 6 caras: `electrodomestico` genérico, `ducha` solo plato, `split`, `cuadro_electrico`, `contadores`, `mampara`, `panel_ducha`) como candidatas a una segunda pasada de detalle; ninguna está mal modelada ni descolocada. Evidencia: `docs/ATLAS_3D_R49_verificacion_propia.png`.

Batería **3255 correctas**, 4 omitidas y **1 solo-entorno** (`test_r48_cadena_real` exige IngeTrazo 0.6.4.1+, inaplicable contra 0.6.3.2); ejecutado contra IngeTrazo **0.6.4.1 real** ese caso **pasa** → 3256 correctas, 0 fallos. Identidad de los 12 commits: `Urkoh00`.

## 1.48.48-dev — 2026-11-30

**M2 · Rastreo al cerrar muro (Claude), perfil `planos`.** Al dibujar o cerrar un muro, el punto se **engancha al extremo del eje** del muro más próximo —o al inicio de la cadena en curso— dentro de una tolerancia de unos píxeles (nuevos `_snap_axis_endpoint`/`_snap_tol` en `wall_tools`), en lugar de caer sobre la esquina de cara (el eje del muro es la entidad real; las caras son representación). No se aplica cuando mandan los valores tecleados (longitud/ángulo). +5 pruebas; batería verde (3049 correctas; el único rojo es el caso de cadena real que exige IngeTrazo 0.6.4.1, inaplicable en un entorno con 0.6.3.2).

Esta versión **consolida las cinco mejoras 2D (M1–M5)** en un único paquete: **M1** Norte en grados (ya en grados, etiqueta «Norte (grados, horario desde +Y)»), **M2** rastreo al cerrar muro (este cambio), **M3** `EDITARCOTA` (editar una cota de la rejilla eligiendo el lado), **M4** `BORRARREJILLA` (borrar la rejilla por su capa en un solo Deshacer) y **M5** cubierta (designación que prefiere la polilínea/los muros exteriores y diálogo con pendiente única por defecto). M3/M4/M5 y M1 ya estaban desde v1.48.45; aquí se verifican y se entregan juntas.

## 1.48.47-dev — 2026-11-29

Integración de **R48 parcial 01 de Codex** (cadena de exportación contra IngeTrazo 0.6.4.1), revisada por Claude. Seis parches `git am` sobre v1.48.46-dev, identidad `Urkoh00`. Batería **3045 correctas, 4 omitidas, 0 fallos contra IngeTrazo 0.6.4.1 real** (en un entorno con IngeTrazo anterior, el único caso de cadena real 0.6.4.1 no aplica). +37 pruebas. Perfil `termico`.

- **Tarea A (terminada):** el aviso de `EXPORTARBIM` **detecta la versión real** del escritor IFC de IngeTrazo leyendo su fuente **por AST sin ejecutarla**, y adapta el mensaje a versión anterior, 0.6.4.1 (mide por eje/lado/losa, una planta por planta, asocia material) o desconocida. No importa el núcleo de IngeTrazo ni cambia el contrato de exportación.
- **Tarea B (preparada, bloqueada por IngeTrazo):** el mapeo de `material_layers`/`layer_offset` a `layer`/`layers` está hecho y probado para las tres referencias y ambos lados exteriores, **pero la etiqueta oficial 0.6.4.1 lo rechaza**: `object_issues` (invocado por `save_ifc` siempre, sin perfil) da «Material layers are only implemented for IfcCovering», y el escritor usa una colocación global del BRep sin orientar un marco de material por eje de muro. El plugin **comprueba la capacidad antes de enviar** y, si no se admite, conserva las capas en el IGZ con su advertencia, sin romper la exportación. El desbloqueo es una **mejora de IngeTrazo** (encargo R48-B).

**Corrige afirmaciones de `VERIFICACION_IngeTrazo_0.6.4.1` (contraste real):** con 0.6.4.1, las capas de muro **aún no** se escriben; los **Psets siguen filtrados por clase y campo** (`property_values`), no son arbitrarios; y las tuberías de pluviales (`IfcPipeSegment`/`IfcPipeFitting`) **no** están en `IFC_CLASSES` (salen como proxy). Sí confirmados: medición por eje/lado/losa, una `IfcBuildingStorey` por planta (#1585) y asociación de material.

## 1.48.46-dev — 2026-11-29

Integración de **R47 de Codex** (carpintería DB-HE 1 — huecos), revisada por Claude. Diez parches `git am` sobre v1.48.45-dev, identidad `Urkoh00`. Batería: **3008 correctas, 4 omitidas, 0 fallos**; +44 pruebas específicas. Perfil `termico`, post-1.0; no entra en `perfiles.PUBLICADOS` (sigue `("planos",)`).

La ficha del hueco comprueba, solo en Modelo Térmico, tres criterios con **límites oficiales del DB-HE 1 vigente** (contrastados por Claude con fuentes oficiales, que corrigen supuestos del encargo): **Uh** frente a la fila `hueco` de la Tabla 3.1.1.a-HE1 (nueva en `higrotermia.U_LIM`: 3,20/2,70/2,30/2,10/1,80/1,80; puerta opaca 5,70); **clase de permeabilidad al aire** frente a la mínima por zona (clase 2 en α/A/B, 3 en C/D/E; UNE-EN 12207:2017 — no clase 3/4 como suponía el encargo); y **control solar** por `g` efectivo del hueco, con la sombra del retranqueo según las tablas 16 y 17 del **DA DB-HE/1**, frente a un **objetivo de proyecto** explícito. No hay un `g_lim` universal por severidad de verano, así que **no se certifica** el q_sol;jul del edificio ni el DB-HE completo: es una ayuda por hueco. Las zonas desconocidas se **rechazan** (no se sustituyen por C). `BIBLIOTECAHE envolvente ruta.csv` recoge muros, cubiertas y huecos con estados y motivos. Nuevos módulos `he_huecos.py`, `he_envolvente.py`, `he_fichas.py`; zona, severidad de verano y objetivo persistidos en el dibujo con Deshacer; Planos 2D oculta los controles y conserva los datos.

La entrega incluye además **propuestas upstream** (en `docs/propuestas_upstream/`): para IngeTrazo, `IfcRelFillsElement` de puertas/ventanas (el hueco I-4 que faltaba), agregación de `IfcSpace` a su planta, volumen en doble precisión con GlobalId/planta y atributos enumerados; para IngeCAD, reactores de plugin. No se asigna versión pública nueva al integrarlas en el plugin.

## 1.48.45-dev — 2026-11-29

Mejoras 2D de rejilla y cubierta implementadas por **Claude** (M3, M4 y M5), con pruebas que fallan primero. Perfil `planos`; identidad `Urkoh00`.

- **M3 · `EDITARCOTA`**: editar una cota de la rejilla (la separación entre dos ejes contiguos) eligiendo a qué lado afecta el cambio: **siguiente** (mueve los ejes posteriores), **anterior** (mueve los previos) o **repartir** (fija los dos extremos y reparte el cambio entre los demás vanos). Un solo Deshacer; regenera burbujas, ejes y cotas. Cada cota dibujada lleva su `family` y su `gap` para poder designarla. Sin `round()`: tolerancias explícitas. Reutiliza `spacing_values`/`SetAxis`/`RegenerateGrid` del núcleo.
- **M4 · `BORRARREJILLA`**: borra la rejilla completa por su capa (`ARQ-EJES`) sin designar elemento a elemento, en un solo Deshacer; con varias rejillas se designa cuál (por `grid_id`) o se eligen **Todas**. No toca otras capas ni los pilares vinculados.
- **M5-a · `CUBIERTAARQ`**: la designación **prefiere la polilínea cerrada frente al muro** (el muro es el anfitrión, no el contorno) y acepta **designar los muros exteriores** para construir el contorno de la cubierta desde su cara exterior, reutilizando el solucionador de encuentros (`junctions.solve`) y la unión de huellas (`spaces.components`), sin duplicar geometría.
- **M5-b (parte sin LISP)**: el cuadro de cubierta ofrece **por defecto una pendiente y un vuelo únicos** para todos los faldones y solo despliega el detalle por arista bajo demanda (interruptor «Ajustar cada faldón por separado»), con despliegue en vivo en la ficha Qt. La **figura aclaratoria** y la **confrontación con el DCL del LISP** quedan como encargo a Codex (`docs/ENCARGO_CODEX_M5b_figura_cubierta_y_DCL.md`), porque necesitan el LISP que Codex audita.

Las dos órdenes nuevas se registran en herramientas, menú, ayuda y en el arnés de aceptación (un recorrido por herramienta). +30 pruebas; batería completa verde.

## 1.48.44-dev — 2026-11-28

Integración de **R46 de Codex** (biblioteca paramétrica de amueblado 2D, Fase 1), revisada por Claude. Doce parches sobre v1.48.43-dev con `git am`, identidad `Urkoh00`. Batería: **2930 correctas, 4 omitidas, 0 fallos** (ambos anfitriones, `ARQ_PERFIL=termico`); +105 pruebas. Nuevo módulo `muebles_catalogo.py` y ficha `muebles_ficha`: la orden `BLOQUE` pasa de marcador a **27 símbolos 2D paramétricos** (dormitorio, salón-comedor, cocina, baño/aseo, garaje), por ancho/fondo y punto + ángulo en `ARQ-MOBILIARIO`, con **identidad persistente, clase IFC**, pieza húmeda y `alto` reservado para el 3D; edición nativa reconciliada por el marco; un solo Deshacer por inserción; auto-amueblado por recinto que respeta los barridos de puertas. Verificados los dos criterios del propietario: **símbolos ligeros** (presupuesto explícito de vértices, ≤80 por símbolo, ≤1000 en total — `test_simbolos_ligeros_con_presupuesto_explicito_de_vertices`) y **aspa roja** en el punto de inserción de las miniaturas, **sin** dibujarla en el documento (`#ff0000`, en el punto base, `ItemIgnoresTransformations`, `modelspace` vacío y `history.depth == 0` — `test_ficha_senala_el_punto_de_insercion_con_aspa_roja_sin_dibujarla`). **Pilar de la 1.0**: la orden entra en `perfiles.PUBLICADOS` (`("planos",)`), por decisión del propietario de retrasar la 1.0 para incluir la librería.

## 1.48.43-dev — 2026-11-28

Integración de **R45 de Codex** (importador del contrato BIM puente), revisado por Claude. Diez parches sobre v1.48.42-dev con `git am`, identidad `Urkoh00`. Batería: **2825 correctas, 4 omitidas, 0 fallos** (ambos anfitriones, `ARQ_PERFIL=termico`); +67 pruebas. **Posterior a la 1.0**: la orden **no** entra en `perfiles.PUBLICADOS` (sigue `("planos",)`).

- **`ARQIMPORTAPLANTAGEN`** lee un `planta_bim_vN.json` por **ejes** (esquema `bim_bridge`) de un generador externo (plantagen / Croquis2D) y crea **muros, huecos, recintos y separaciones virtuales** como objetos BIM reutilizando las APIs del plugin (`create_wall`, `create_opening`, recinto por semilla, `particiones_virtuales.create`), en **un solo Deshacer** → regeneración de encuentros → 3D → IFC por el flujo normal. Módulos nuevos: `importar_plantagen.py`, `plantagen_lectura.py`, `plantagen_modelo.py`, `plantagen_elementos.py`.
- **Validación defensiva** (informa, no revienta): unidades declaradas, `muro_id` existente, `center_s` en `[0, longitud]`, semilla fuera de muros, esquema/versión.
- **Identidad de origen** (`origen=plantagen`, prefijo `PG-`) y **reimportación reversible** (sustituye solo lo marcado sin duplicar lo dibujado a mano).
- **Convención de mano/sentido** uniforme respecto al eje dirigido `a→b` y su normal izquierda (dentro = izquierda), aplicada literalmente por el importador.
- Reservas documentadas: (a) depende del **JSON limpio del productor** (plantagen v1.8, en curso con Grok); (b) IngeTrazo aún no emite las **relaciones semánticas de los vanos** (`IfcRelFillsElement` / `IfcRelSpaceBoundary`), propuesta upstream pendiente.

## 1.48.42-dev — 2026-11-28

Integración de **R44 de Codex** (atomicidad de creación y simetrías / invariantes del núcleo geométrico), revisado por Claude. Siete parches sobre v1.48.41-dev con `git am`, identidad `Urkoh00`. Batería: **2758 correctas, 3 omitidas, 0 fallos** (ambos anfitriones, `ARQ_PERFIL=termico`); +293 pruebas (158 de atomicidad/recursos/derivados, 135 de simetría/copia).

- **Hallazgo A — creación «todo o nada»:** se conserva el diario de `SafeArchitecturalCommand` y se añade un respaldo temporal de pertenencia, capas, grupos y recursos que retira también las entidades que una fábrica añadió antes de fallar; las órdenes heredadas que creaban varias piezas vuelven a su marca con `History.undo_to` (descartando el Rehacer parcial) y agrupan con `History.fold` al terminar. Inventario de 105 registros del perfil completo (`INVENTARIO.md/.json`). Arnés de fallo inyectado (excepción tras añadir una entidad, antes del `return`) que comprueba 0 huérfanas, un solo Deshacer y XDATA/identidades/capas/grupos intactos.
- **Hallazgo B — simetría e invariantes:** la reflexión respecto al **propio eje** del muro se reconoce por el marco bruto antes/después del reactor (`frame.marco_relativo`), no por coincidencia de vértices, de modo que `reference` y `cara_exterior` se intercambian correctamente (I2) y 2D/3D siguen coincidiendo (I1); el Deshacer de una simetría repone el marco XDATA previo (I5); y una carpintería de un muro copiado se vincula a su copia por identidad de origen y posición con tolerancia, no al original coincidente (I3). Matriz de 120 simetrías (3 referencias × recto/curvo × con/sin hueco × aislado/esquina × 5 ejes) + 15 copias, comparadas contra una `Matrix44` de reflexión del modelo original: contorno CAD regenerado, bandas de cada muro y encuentro, y caras/volumen del contrato 3D de muros, vanos y carpinterías; tres ciclos Deshacer/Rehacer por caso. Identidades y XDATA exactas; 1e-9 m solo en coordenadas de la matriz nativa, **nunca como clave redondeada**. El oráculo geométrico (shapely) es dependencia de pruebas ya existente; el núcleo usa Python estándar.

## 1.48.41-dev — 2026-11-28

Robustez a partir de la auditoría profunda de Codex (hallazgos implementados por Claude, cada uno con test; los diffs originales de Codex no llegaron al repositorio). Identidad `Urkoh00`.

- **Escritura atómica de los CSV de medición:** nuevo `arquitectura/escritura.py` (`abrir_atomico`), aplicado a los escritores de cubierta/estructura, pluviales y `TIPOSMURO`. Un fallo a mitad de escritura (medición, verificación, disco) ya no deja el CSV anterior truncado ni destruido: se escribe en un temporal y solo se sustituye el destino al terminar bien.
- **`ARQVALIDAR` no se interrumpe por un recinto abierto:** el bucle por recinto de `quality._space_issues` captura el fallo de un recinto defectuoso (p. ej. su polilínea sin cerrar) y lo informa como aviso, continuando con los demás, en lugar de abortar la validación.
- **`EXPORTARBIM` cita fuentes de medición reales:** el resumen sustituye la referencia a una orden `MEDICIONES` inexistente por el cuadro de `SUPERFICIES` y los CSV de cubierta, estructura y pluviales.

Quedan abiertos, a la espera del repro exacto de Codex: la atomicidad del Deshacer en rutas de creación ajenas a `SafeArchitecturalCommand`, y la simetría de muros / invariantes del núcleo geométrico (`frame.py`).

## 1.48.40-dev — 2026-11-28

Integración de R43 (cierre de producto, auditoría externa de Grok) de Codex, revisado por Claude. Cinco parches sobre v1.48.39-dev; cuatro con `git am`, el de CI aplicado sobre el `pruebas.yml` existente (el ZIP base de Codex no incluía `.github`). Identidad `Urkoh00`.

- **Rótulo honesto de la comprobación estructural:** consola, ficha, cuadro y CSV dicen que es «comprobación previa (flexión y flecha); no es verificación DB-SE completa (sin cortante, pandeo ni vuelco lateral)». Sin cambiar el cálculo.
- **`EXPORTARBIM`:** el resumen indica que la medición defendible es el **CSV del plugin**, no el IFC (que en IngeTrazo 0.6.3.2 escribe una sola planta, mide la barra inclinada por la caja y pierde el Pset de pluviales).
- **Identidad de recintos sin `round()`:** el aviso de recintos duplicados compara **contorno y cota de planta por la tolerancia del proyecto** (`geom.soldadura.TOLERANCIA`), en vez de `round(...,7)` en `wall_network.P_key`.
- **Aceptación de un solo Deshacer ampliada** a cubierta, forjado, estructura y pluviales (el patrón de fallo que R40 cazó en otras órdenes).
- **CI:** `pruebas.yml` fija IngeCAD 0.8.0 e IngeTrazo 0.6.3.2, corre la cadena IFC con `ifcopenshell` y comprueba que `empaquetar.py` produce un ZIP con `arq_shared` que carga aislado (`scripts/comprobar_paquete.py`).
- **Verificación:** 35 pruebas nuevas. Batería completa con ambos anfitriones (`INGECAD_SRC` + `INGETRAZO_SRC`) y la cadena IFC: **2462 correctas, 3 omitidas, 0 fallos** — coincide con Codex y confirma que los fallos «ambientales» anteriores eran esas variables sin fijar, no defectos. Sin `round()` para identidad; sin nombres comerciales; sin SketchUp. **Windows pendiente de certificar.**

## 1.48.39-dev — 2026-11-27

Integración de R41 (armario «Frente en tabique» con maletero) de Codex, revisado por Claude. Dos parches aplicados con `git am` sobre v1.48.38-dev (3-way en docs, sin conflictos). Identidad `Urkoh00`. Construido sobre el núcleo que ya dejó hecho Claude (`cabinets.hojas_en_tabique`, `frente_en_tramo`).

- **Modo inicial de ARMARIOBIM `cabinet_mode='tabique'`:** se designa la cara del tabique frontal; el frente **sustituye el tabique por su hueco pasante** (sin cerco) y lo llena de mocheta a mocheta con hojas iguales (tamaño de hoja como objetivo; opción «par»). «Longitud máxima» es un **tope** desde el extremo del clic, sin mover las mochetas (el sobrante sigue siendo partición). Abatible o corredera.
- **Maletero:** fila superior de hojas hasta la coronación del muro, con división inicial a 2,10 m; piezas propias del frente en 3D sin otra entidad IFC; **separa tipos** en la memoria (con y sin maletero).
- **El recinto no se parte:** el armario queda dentro del dormitorio (un solo recinto), con los dos criterios de superficie útil.
- **Edición:** «Modificar selección» cambia abatible↔corredera y maletero; la tabla de `MEMORIACARP` permite editarlos. Los modos Adosado y Nicho se conservan.
- **Verificación:** 21 pruebas específicas; batería de Codex 2423 correctas, 3 omitidas. Control local: **2423 correctas, 2 omitidas por entorno (cadena IFC sin `ifcopenshell`), 0 regresiones**. Sin `round()` para identidad; sin nombres comerciales; sin SketchUp. Ventanas reales en Linux; **Windows pendiente**.

## 1.48.38-dev — 2026-11-27

Cambios reparatorios tras la auditoría externa (Grok), hechos por Claude.

- **La zona climática CTE viaja con el DXF.** Antes vivía en una variable de proceso (`higrotermia._ZONA_PROYECTO`, por defecto C) que se perdía al cerrar el dibujo, y la ficha de tipo de muro **suponía la zona C** si nadie la fijaba. Ahora se guarda en el dibujo (`PARAMETROSARQ > general.zona_cte`, como el norte) con `BIBLIOTECAHE zona <X>` (con un Deshacer), y la comprobación DB-HE 1 la lee del dibujo; **sin zona fijada, avisa en vez de inventar C**. `parameters_arq.zona_cte(doc)` y `guardar_zona(ctx, zona)`; `higrotermia.comprobar_tipo` distingue «no fijada» («») de la compatibilidad por variable de proceso (`None`). Pruebas: `tests/test_r42_zona_en_dxf.py` (persistencia en el DXF con un Deshacer, no-invención de C, `BIBLIOTECAHE zona` en el dibujo).
- **Paquete instalable y manual corregidos:** la entrega es el ZIP de `scripts/empaquetar.py` (incluye `ingetrazo_ext/arq_shared`, que `.gitignore` excluye del árbol), no el `git archive`. Versiones del README, del manual y del ejemplo de instalación unificadas; la limitación de edificio ya no niega forjados/plantas/barandillas (existen): la pendiente real es la escalera BIM.
- Sin `round()` para identidad; solo biblioteca estándar; sin nombres comerciales. Batería completa (con `INGECAD_SRC` fijado): **2402 correctas, 2 omitidas por entorno (cadena IFC, sin `ifcopenshell`), 0 fallos propios**.

## 1.48.37-dev — 2026-11-27

Integración de R40 (arnés de aceptación del perfil Planos 2D + 5 correcciones) de Codex, revisado por Claude. Siete parches aplicados con `git am` sobre v1.48.36-dev (un único conflicto de documentación en `GUIA_DEL_CODIGO.md`, resuelto conservando las secciones de R34b y R40). Identidad `Urkoh00`.

- **Arnés de aceptación** (`tests/test_r40_aceptacion_planos2d.py`, 210 pruebas): instalación aislada del paquete publicado, registro e instanciación de cada orden del perfil `planos`, y por cada orden de dibujo/edición un **solo Deshacer** que restaura geometría, datos, capas y grupos. Deriva el inventario del propio perfil, no de una lista fija.
- **Cinco correcciones de robustez** que el arnés destapó (control rojo: 5 fallos en la base → 0): conservar los escalares del marco al deshacer movimientos; deshacer la capa de símbolos creada al regenerar; recuperar entidades, identidad y capa del cuadro de superficies; conservar la capa preexistente al deshacer otra rejilla; limitar estructura y pluviales al perfil ampliado.
- **Verificación**: aceptación 210/210; batería de Codex 2373 correctas, 3 omitidas, 0 fallos. Control de regresión local: sin fallos nuevos frente a los ambientales conocidos (ventana Qt y cadena IFC, sin pantalla ni `ifcopenshell`). **Certificación en Windows pendiente** (requisito de publicación; las pruebas en Linux no la cubren).
- Sin `round()` introducido para identidad; sin nombres comerciales; sin bibliotecas de SketchUp; anfitriones sin modificar.
- *Nota de deuda (preexistente, no de R40):* `wall_network.py` usa `round()` en `P_key` para la clave de contorno de recinto; a revisar aparte frente a la regla de identidad.

## 1.48.36-dev — 2026-11-27

Integración del parcial 19 (R34b, cierre de las dos reservas de R37) de Codex, revisado por Claude. Dos parches aplicados sobre la 1.48.35 con `git am` sin conflictos, identidad `Urkoh00`. Pruebas propias (`test_r34b_reservas`, `test_r37_modelo`, estructura CAD/geometría): **62 correctas**. Control contra la base: los mismos fallos de entorno (ventana Qt y cadena IFC, que aquí carecen de pantalla e `ifcopenshell`) antes y después → **sin regresiones**. Batería de Codex en su entorno: 2177 correctas, 3 omitidas.

- **Brochales de patio:** B0-04 genera cuatro brochales (uno por lado del patio) con enlaces de montaje por referencias de R34; los **24 pares** que antes quedaban «SIN DATOS» por falta de apoyo pasan a **verificarse**. Los pares de esquina que rematan en limas conservan su apoyo. Generar/retirar brochales y asignar perfiles con un **único Deshacer/Rehacer**; identidades conservadas y no compartidas con la copia.
- **Tubos SHS/RHS:** sección hueca con radios de modelado `r_ext = 2t`, `r_int = t` (criterio de modelado idealizado, 16 facetas por cuadrante); tapas con el hueco; área, volumen y superficies incluyen el interior. **Propiedades resistentes y masas nominales de R37 sin alterar**.
- **Familia admisible por papel:** permite pedir una solución tubular sin falsear el mínimo; por defecto «Todas las familias» (los IPE siguen dominando a esos tubos). **Configurar** declara familia y material; **Proponer** no asigna; solo **Aplicar propuesta** cambia el modelo.
- Alcance del «OK»: flexión simple y flecha instantánea (R37); no abre cortante, pandeo, vuelco lateral ni DB-SE completo. Sin `round()` para identidad; sin nombres comerciales; solo `math`; sin bibliotecas de SketchUp.

## 1.48.35-dev — 2026-11-27

Integración del parcial 18 (R37, verificación estructural DB-SE conectada al modelo) de Codex, revisado por Claude. Aplicado sobre la 1.48.34 sin conflictos; batería completa: **2163 correctas, 3 omitidas, 0 fallos**. Con esto R37 queda completo (núcleo + cableado).

- `estructura_apoyos.py`, `cubiertas_estructura*.py`: la verificación **deriva del modelo** (R34) las cargas (G del paquete multicapa + peso del perfil; Q de nieve/viento), las luces y los **apoyos**, con el **esquema par-hilera** y el criterio fijado por la dirección: un **cruce en planta no es apoyo**; pares y limas acreditados por geometría; **cumbrera solo entre hastiales o pilares**; correas secundarias salvo esquema de correas con apoyos declarados. Lo no acreditado o sin datos (densidad, clase resistente, apoyo) queda **«SIN DATOS»**, no «cumple».
- `ESTRUCTURAVERIFICAR` / `-ESTRUCTURAVERIFICAR`: comprueba flexión y flecha por grupo, **propone y asigna** el menor perfil del catálogo que cumple, con un **único Deshacer/Rehacer**, y lo vuelca al cuadro y al CSV junto al despiece.
- **Reservas documentadas por Codex:** 24 pares del patio quedan «SIN DATOS» porque R34 aún no genera sus brochales; SHS/RHS no se autoasignan sin definir radios; el «OK» cubre flexión y flecha, **no el DB-SE completo**. Coherente con el alcance declarado.
- Pruebas `tests/test_r37_*` y recorrido en ventana real. Sin `round()` para identidad; sin nombres comerciales; solo `math`.

## 1.48.34-dev — 2026-11-27

Integración del parcial 17 (R37 núcleo, verificación estructural CTE DB-SE) de Codex, revisado por Claude. Aplicado sobre la 1.48.33 sin conflictos; batería completa: **2137 correctas, 3 omitidas, 0 fallos**. Es el **núcleo**: catálogo y cálculo; el cableado al modelo, las órdenes y la asignación transaccional llegan en el siguiente parcial, con el criterio de apoyos ya fijado.

- `estructura_catalogo.py`: catálogo de **29 perfiles** (madera C24/GL24h con E y fd por material —k_mod=0,80, γ_M 1,30/1,25 → fd 14,77/15,36—; acero S275 E=210000, fd=261,90), con área, peso, Iy, Wy, y secciones rectangulares «a medida» verificadas (Iy=b·h³/12, Wy=b·h²/6). Valores idénticos a los del programa de cubiertas del propietario, ya auditados.
- `estructura_calculo.py`: comprobación de **flexión simple y flecha instantánea** de una viga biapoyada — ELU `1,35·G + 1,50·Q`, `M=q·L²/8`, `σ=M·1000/Wy` [MPa] vs `fd`; ELS `δ=5·q_ser·L⁴·1e8/(384·E·Iy)` vs `L/300` o `L/400` — con `G` del paquete multicapa más el peso propio del perfil, y propuesta del menor perfil que cumple. Declara explícitamente que no es la verificación completa del DB-SE.
- Pruebas `tests/test_r37_*` (fallan sin el cambio). Sin `round()` para identidad; sin nombres comerciales; solo `math`.
- **Criterio de apoyos resistentes fijado** (dirección): esquema par-hilera por defecto; pares, limas, durmiente y brochales acreditados por geometría; cumbrera solo entre hastiales/pilares; correas secundarias salvo esquema de correas con apoyos transversales declarados; un cruce en planta no es apoyo. Los papeles sin apoyo acreditado quedarán «SIN DATOS». Queda en el encargo R37 para el siguiente parcial.

## 1.48.33-dev — 2026-11-27

Integración del parcial 16 (R35, evacuación de pluviales CTE DB-HS 5) de Codex, revisado por Claude. Aplicado sobre la 1.48.32 sin conflictos; batería completa: **2059 correctas, 3 omitidas, 0 fallos**.

- `geom/tributarias.py`, `pluviales_hs5.py`, `cubiertas_pluviales.py`: desde la clasificación de aristas de R33, reparte las **áreas tributarias** de cada tramo de alero y limahoya por **máxima pendiente** (recorte de paños por características, **sin `round()`** ni muestreo), y dimensiona la red por **CTE DB-HS 5** — **canalones (Tabla 4.7)** por superficie servida corregida (`i/100`) y pendiente, con sus columnas oficiales 0,5/1/2/4 %, y **bajantes (Tabla 4.8)** —, con las tablas **transcritas del documento oficial** (verificadas: Ø100..250 y Ø50..200, idénticas a las del CTE). Dibuja canalones, bajantes y cazoletas como objetos BIM, en transacción con Deshacer/Rehacer, con ml/diámetros/superficie tributaria al cuadro y CSV.
- **Hallazgo documentado (IngeTrazo, no enviado):** el escritor IFC admite la geometría proxy de la red pero **omite `ObjectType`, la asociación de material y el Pset `ARQ_Pluviales`**; el contrato `.arqbim` y el IGZ sí los conservan. Se añade a los hallazgos del escritor IFC (longitud de barras por caja y planta única, de R34). La medición fiable es el CSV/contrato, no el IFC del anfitrión.
- Pruebas `tests/test_r35_*` (fallan sin el cambio). Sin `round()` para identidad; sin nombres comerciales; solo `math`; sin biblioteca de SketchUp.

## 1.48.32-dev — 2026-11-27

Desarrollo de Claude (R36b): la comprobación higrotérmica DB-HE 1 llega a la **ficha de cada tipo de muro**.

- `higrotermia.py`: zona climática de invierno del proyecto (`zona_proyecto`/`set_zona_proyecto`, por sesión) y `comprobar_tipo(tipo, bib)`, que resuelve λ y μ de los materiales del tipo en la biblioteca térmica, mapea la categoría del muro a elemento de envolvente (fachada→fachada, sótano→terreno; partición, medianera y defensa no son envolvente) y devuelve la comprobación. La U se calcula siempre (no depende del orden); las condensaciones solo se dan por fiables si el tipo declara las capas de exterior a interior. Fallo elegante y explícito cuando falta un material o no es envolvente.
- `bim_dialogs.py` (TIPOSMURO): bajo el perfil Térmico, cada tipo muestra una línea **«CTE DB-HE 1»** con U vs U_lim de su categoría y la zona del proyecto, y el estado de condensaciones, que se actualiza al cambiar capas, categoría u orden.
- `biblioteca_termica.py`: subcomando **`BIBLIOTECAHE zona [X]`** para consultar o fijar la zona del proyecto que usan las fichas.
- Pruebas añadidas en `tests/test_r36_higrotermia.py`: `comprobar_tipo` (fachada, partición no envolvente, material ausente), zona de proyecto y el subcomando.

## 1.48.31-dev — 2026-11-27

Desarrollo de Claude (R36): comprobación higrotérmica **CTE DB-HE 1**, transversal a muros y cubiertas. Prioridad de cumplimiento del CTE. Portado y adaptado el criterio ya auditado del programa de cubiertas del propietario; sin nombres comerciales; sin `round()` para identidad.

- `higrotermia.py` (módulo nuevo): sobre la biblioteca térmica (λ y μ=`difusion_vapor` por material, ya existentes), calcula la **U** por EN ISO 6946 con las Rsi/Rse por posición (muro 0,13 / cubierta 0,10 / suelo 0,17; Rse 0,04), la compara con la **U_lim** de la zona climática de invierno (α,A,B,C,D,E) según la **Tabla 3.1.1.a-HE 1** (fachada/suelo 0,80→0,37; cubierta 0,55→0,33; terreno 0,90→0,59), y analiza **condensaciones** por el método de **Glaser** (EN ISO 13788): `p_sat` por Magnus-Tetens, perfiles de temperatura `T_k` y de presión de vapor `p_k` de interior a exterior, con detección superficial e intersticial por el criterio +0,5 Pa, identificando la intercara afectada. Condiciones exteriores de referencia por zona y Ti=20 °C/HRi=55 % por defecto, editables.
- `biblioteca_termica.py`: nuevo subcomando **`BIBLIOTECAHE he Nombre [/ techo|suelo] [zona X]`** que ejecuta la comprobación completa sobre una composición del catálogo (U vs U_lim + condensaciones por intercara). Es la misma comprobación para muro, cubierta o suelo.
- Pruebas `tests/test_r36_higrotermia.py` (fallan sin el módulo): `p_sat` contrastada, tabla U_lim, cumplimiento por zona, muro sin condensación, barrera de vapor exterior que provoca condensación intersticial, uso transversal en cubierta (Rsi ascendente) y el subcomando.

## 1.48.30-dev — 2026-11-26

Integración del parcial 15 (R34, subestructura resistente de cubierta) de Codex, revisado por Claude. Aplicado sobre la 1.48.29 sin conflictos; batería completa con R32 y R34: **1993 correctas, 3 omitidas, 0 fallos**.

- `cubiertas_estructura.py`, `geom/barras.py`, `cubiertas_estructura_cad.py`, `cubiertas_estructura_tools.py`: desde la clasificación de aristas y la base **(s, d)** de R33, una cubierta resuelta genera su subestructura como objetos BIM — **viga de cumbrera**, **pares** en la dirección de máxima pendiente (`eje_d`), **correas** paralelas al alero (`eje_s`) a separación configurable, y **limas estructurales** —, cada barra `IfcBeam`/`IfcMember` con **sección paramétrica** (madera o acero) y nivel, identidad persistente, en transacción con Deshacer/Rehacer. Todo **deriva de la solución** de la cubierta; no hay una segunda red editable.
- **Despiece y cubicación:** nº de piezas y longitudes por tipo de barra, y volumen de madera / peso de acero, añadidos al cuadro y al CSV junto a los ml de aristas de R33.
- **Reutilización atribuida:** `geom/barras.py` adapta la convención de marco y cierre rectangular de **OpenTrace BIM** (`lelopes05/opentrace-bim`, `beam_model.py`, crédito a Leandro Lopes), con `math` puro y **GPL-3.0-or-later conservada**; MyHouse se estudió sin copiar código. Procedencia (repositorio, blob, sha256) en `MANIFEST_CAMBIOS.json`, en la cabecera del módulo y en `docs/ESTRUCTURA_CUBIERTA_R34.md`.
- **Hallazgo documentado (IngeTrazo, identificador pendiente, no enviado):** su escritor IFC calcula la longitud de las barras por la caja XYZ, de modo que una barra inclinada (p. ej. una lima de 4,5 m) sale 3,098995 m en IFC (32 barras afectadas), y usa una única planta Storey aunque el nivel persista en el contrato/IGZ. Mientras tanto, la medición fiable de barras es el despiece/CSV del plugin, no el IFC. Es una anomalía del anfitrión a documentar y proponer a su desarrollador, no se ha comunicado.
- Pruebas `tests/test_r34_estructura_*` (geometría, CAD, fichas, IFC, registro público) que fallan sin el cambio. Sin `round()` para identidad; sin nombres comerciales; solo `math`; sin biblioteca de SketchUp.

## 1.48.29-dev — 2026-11-26

Integración del parcial 13 (R32, vistas derivadas coherentes) de Codex, revisado por Claude. Aplicado sobre la 1.48.28 sin conflictos; batería completa: **1952 correctas, 3 omitidas, 0 fallos**.

- `vistas_arq.py`, `vistas_estado.py`, `vistas_ficha.py`: cada alzado/sección guarda una **huella de su alcance** (los muros, carpinterías, pilares, forjados y niveles dentro de su franja/profundidad; SHA-256 del JSON canónico, sin `round()`) y los `id`s de que depende. Una vista está **obsoleta** cuando la huella actual difiere de la guardada; el estado se **calcula al consultar**, no se persiste una bandera.
- **Aviso y actualización:** `ARQVALIDAR` avisa «N vistas obsoletas (Actualizar)»; la ficha gráfica (`PROPIEDADESARQ`/doble clic) y la de texto muestran «Estado: al día / obsoleta», de solo lectura. La **actualización selectiva** (solo las obsoletas) reutiliza `actualizar`, conserva identidad (`view_id`, `id`) y revierte en **un solo Deshacer**; Rehacer la deja al día.
- **Detección de solo lectura:** no añade pasos al historial ni altera el modelo, el `.arqbim` ni el IFC. El marcado automático por reactores queda como límite deliberado (propuesto en el informe, no impuesto).
- Codex corrigió además una **omisión en AYUDAARQ**: faltaban las variantes de vista y «Obsoletas» en la ayuda (commit y prueba aparte). Pruebas `tests/test_r32_vistas_estado.py` y `tests/test_r32_vistas_fichas.py` (fallan sin el cambio por las funciones ausentes de huella y ficha).

## 1.48.28-dev — 2026-11-26

Pulido de R33 (Claude) para entregarlo a Codex como base firme, y estudio del LISP de cubiertas del propietario.

- **Robustez de `clasificar_aristas`:** cuando un lado de una arista interior es horizontal hacia el interior (sin cima ni valle claros), se decide por el lado definido; pendientes opuestas o indecisas quedan como `quiebro`. Clasificación verificada también en **modo manual** (paños prescritos) y con **pendientes distintas** (cumbrera desplazada a x=4 en el caso 02).
- **Documentación del contrato** de clasificación y base `(s, d)` en `docs/CUBIERTAS_R30.md` (roles, criterio de normal interior exacta, convención s a lo largo del alero y d hacia la cumbrera, y la bandera `medianera` pendiente de esquema), para que la subestructura, las pluviales y los remates partan de ahí.
- Nuevas pruebas en `tests/test_r33_clasificacion_aristas.py`: pendientes distintas y clasificación en modo manual.
- **Estudio del LISP del propietario** (en el proyecto): deficiencias detectadas (tolerancias dispersas, umbral de coplanaridad holgado 0.999, U de respaldo con λ=1,0 irreal) y confirmación de que su criterio limahoya/limatesa por nodo reflex y su convención (s,d) coinciden con R33. Plan para replicar la composición de su manual en próximas versiones.

## 1.48.27-dev — 2026-11-26

Desarrollo de Claude (R33): clasificación de las aristas de la cubierta y base local por faldón. Cimiento común de la subestructura resistente, las pluviales y los remates, portando el criterio del programa de cubiertas del propietario (código propio, adaptado a Python/IngeCAD, sin nombres comerciales). Suite completa sin regresiones.

- `cubiertas.py` `clasificar_aristas(modelo)`: asigna a cada arista de la solución su papel constructivo — **cumbrera** (quiebro horizontal de dos faldones que bajan a ambos lados), **limatesa** (igual pero inclinada, esquina saliente), **limahoya** (dos faldones que suben a ambos lados, esquina entrante), **alero**, **piñón** y **medianera** (si el lado fuente la marca), más **quiebro** para cambios de pendiente que no son cima ni valle. El convexo/cóncavo se decide con la **normal interior exacta del anillo** (no el centroide, que engaña en faldones no convexos); sin `round()` ni umbrales de coordenada. Cada arista lleva su **longitud real 3D** (las limas y los piñones son inclinados).
- `cubiertas.py` `base_local(faceta)`: origen 3D del paño y ejes unitarios horizontales **(s, d)** — `eje_d` en la dirección de máxima pendiente (de la gradiente) y `eje_s` paralelo al alero — para situar después vigas, correas, canalones y remates sin recalcular el frente.
- `medir(modelo)` añade `longitudes`: metros lineales por tipo de arista; `cubiertas_ficha.py` muestra la línea «Líneas (ml)» en la ficha.
- Pruebas `tests/test_r33_clasificacion_aristas.py` (fallan sin el cambio): cuatro aguas (1 cumbrera de 2 m, 4 limatesas de 18 m, 28 m de alero), planta en L con **limahoya** en el entrante, dos piñones sin limas, y la base (s,d) unitaria alineada con la máxima pendiente.

## 1.48.26-dev — 2026-11-26

Integración del parcial 14 (R30, cubiertas) de Codex, revisado por Claude. Aplicado sobre la 1.48.25 sin conflictos; batería completa y complementarias: **1921 correctas, 3 omitidas, 0 fallos**.

**Cubiertas BIM (R30):**
- `geom/esqueleto_cubierta.py`: **frente recto ponderado reutilizado** de la extensión «Tejados y tejas» de IngeTrazo (`PESI3D/ingetrazo-roof-tiles`, `roof_tile_tool.py`), portado a `math` puro y **conservando su copyright (C) 2026 Pesi y la licencia GPL-3.0-or-later** («o posterior»). Se adapta solo el frente y el recorrido de trazas; no se copian su interfaz, su generador de tejas ni sus reparaciones. Los identificadores internos de eventos no se guardan como identidad BIM.
- `cubiertas.py`, `geom/dominio_cubierta.py`, `geom/solido_afin.py`: fuente y solución **únicas** de cubierta (clase IFC `IfcRoof`), con sus paños (plano afín), contorno tras vuelo, mediciones y superficie inferior. Modo `automatic` reproduce los oráculos B0 **01, 02, 03 (L), 05 y 07** (cumbrera, área, volumen); **rechazo explícito con motivo** de patios (04), arranques a distinta cota (06) y el casi-degenerado (08-T/2), que se resuelven en modo **manual**. Sin `round()` para identidad; dominio inválido no se corrige con `buffer(0)` ni redondeo.
- `cubiertas_tools.py`, `cubiertas_cad.py`, `cubiertas_ficha.py`, `wall_constraints.py`, `cubiertas_muros.py`: órdenes de cubierta y ficha por perfil (contorno en Planos 2D; clase, material y térmicos en los perfiles BIM/Térmico), y la restricción de muro **«hasta cubierta»**: el muro sube a la superficie inferior de la cubierta resuelta siguiendo la pendiente del faldón, y bajo un piñón cierra el triángulo; altura derivada, no fija; si la cubierta cambia, el muro se actualiza, en un solo Deshacer. BORRA nativo sobre una cubierta referenciada avisa y requiere Deshacer (documentado).
- Procedencia y licencia del esqueleto reutilizado en `MANIFEST_CAMBIOS.json`; la propuesta de mejora a los autores (`propuesta_autores_NO_ENVIADA/`) queda incluida para revisión y **no se ha enviado**. No se usó ninguna biblioteca de SketchUp.

## 1.48.25-dev — 2026-11-26

Integración de los parciales 11 (R29B) y 12 (R31) de Codex, revisados por Claude. Aplicados sobre la 1.48.24 sin conflictos; batería completa: **1857 correctas, 3 omitidas, 0 fallos**. Esta versión es la base de la que parte R32 (vistas derivadas coherentes).

**Fichas por perfil, R29B (parcial 11):**
- `bim_dialogs.py`: las fichas ofrecen la identificación BIM (clase, nivel, tipo) según el perfil activo, pero no filtran ni borran los datos ya guardados por otro perfil. Planos 2D no obliga a rellenar datos térmicos; al pasar a Modelo BIM o Térmico se piden los que falten. 25 esquemas y la ventana de prueba `tests/ventana_r29b.py` lo verifican.

**Robustez de copias y borrado 2D, R31 (parcial 12):**
- `reactor.py`, `wall_network.py`, `sync.py`: las copias nativas del anfitrión (Copiar y Simetría conservando el origen) reciben identidad BIM nueva y se reagrupan conservando su capa de categoría —de la que depende la clase IFC—; el Rehacer de una copia y el Deshacer del borrado por cara mantienen grupos, capas e identidades. El eje maestro no cambia de capa en ningún caso (la capa codifica la categoría → clase IFC).
- `tests/test_r31_copias_grupos.py`, `tests/test_r31_borrado_grupos.py` y la ventana real `tests/ventana_r31.py` cubren las órdenes y el borrado por cara. No se usa `round()` para identificar puntos, ejes ni vértices.

## 1.48.24-dev — 2026-11-26

Primer incremento de agilidad de dibujo 2D (estudio de un editor arquitectónico libre de referencia, sin copiar código).

**Alias cortos de dos letras** para las órdenes más usadas: `MU` (MURO), `MP` (MUROPARALELO), `MC` (MUROCURVO), `CM` (CURVAMURO), `EM` (ESTIRAMURO), `PM` (PARTEMURO), `PI` (PILAR), `CA` (CARPINTERIA), `PT` (PUERTA), `RC` (RECINTO), `UA` (UNIONESARQ). El anfitrión ignora el alias que ya use IngeCAD, así que no pisan los suyos; solo se ofrecen los de una orden disponible en el perfil activo.

**Nota:** la «longitud inmediata» al dibujar un muro ya existía — IngeCAD acepta entrada directa de distancia (teclear un número = distancia en la dirección del cursor desde el último punto).

## 1.48.23-dev — 2026-11-25

Integración de los parciales 08 (H), 09 (I, J y MEMORIACARP) y 10 (K) de R29 (Codex, revisados por Claude). Aplicados sobre la 1.48.22 sin conflictos; batería completa: 1822 correctas, 3 omitidas, 0 fallos.

**Diagnóstico ARQDIAG, H (parcial 08):**
- `diagnostico.py`: ARQDIAG reúne versiones, recuentos por planta, parámetros activos del perfil y el resumen de ARQVALIDAR en un informe compartido por la ficha y su variante `-ARQDIAG` de solo lectura, con copia al portapapeles. La lectura de la extensión de IngeTrazo usa sus metadatos sin ejecutarla; no cambia entidades, historial ni la marca de modificación.

**Ayuda y auditoría, I y J (parcial 09):**
- `ayuda_esquemas.py` y `ayuda_panel.py`: 25 esquemas de ayuda generados con las funciones de dibujo y edición del plugin sobre ejemplos aislados; muestran los clics y el resultado, y las ediciones pintan el estado anterior en gris. La ayuda filtra las órdenes por perfil: Planos 2D no ofrece las de exportación ni las térmicas.
- MEMORIACARP reserva la transmitancia al perfil térmico, coherente con el diseño de fichas por perfil.
- J: auditoría de las opciones y alias del plugin frente a los osnap del anfitrión, para que no se pisen.

**Detector de conversión, K (parcial 10):**
- `vendor/walldetect.py`: detector limpio con la mejora local (conserva la evidencia de dibujo y los apoyos de los huecos). Conserva la atribución original (`cad2ingetrazo`) y la licencia GPL-3.0-or-later. La propuesta de mejora al autor va en un paquete aparte y no se ha enviado. Las ocho mejoras fallan con el original y pasan con la propuesta; 539 pruebas de conversión en verde.

## 1.48.22-dev — 2026-11-25

Integración de los parciales 06 (cierre E) y 07 (F) de R29 (Codex, revisados por Claude). Rebasados sobre la
1.48.21 sin conflictos; conviven con el pilar de esquina retranqueado de la 1.48.20.

**Cierre del bloque E (parcial 06):**
- El forro del pilar se dibuja solo en las caras libres hacia el interior. Un pilar centrado en una fachada no
  lleva partición por fuera. Respeta la cara de dibujo del muro, los patios y las fachadas curvas; en un edificio
  abierto sin lado interior claro, avisa y no adivina.
- La capa `ARQ-AISLAMIENTOS` se crea solo cuando existe geometría aislante; no se borra una capa del usuario, y un
  modelo con aislamiento lo conserva al abrirlo en Planos 2D.
- UNIONESARQ y ARQVALIDAR omiten los avisos térmicos en Planos 2D, conservando los del plano y la sincronización.
- Esto cierra el caso que quedó abierto en el parcial 05 por el otro lado: la 1.48.20 lo evitaba retranqueando el
  pilar; el 06 lo resuelve también cuando el pilar queda en la fachada, recortando el forro.

**Rastreo de referencias, F (parcial 07):**
- Las fases en que una orden pide un punto admiten las referencias a objetos y el rastreo de IngeCAD (F11; OTRACK).
- Cubre MUROPARALELO, el nuevo extremo de ESTIRAMURO, PILAR, CARPINTERIA y ARMARIOBIM (que fijan jamba o frente con
  el punto del muro) y el destino de MOVERCARP. Se enganchan extremos de caras y de ejes BIM.
- Las fases de designar un objeto conservan el cursor libre. No enciende capas ni cambia el modelo.

**Revisión de la integración:**
- Las dos entregas parten de v1.48.19 (`1460f8a`); 3 + 5 parches, todos con autor `Urkoh00` y la dirección privada.
- Sin nombres comerciales en el código (las menciones a SketchUp están en documentos internos de `docs/`, como
  declaración de cumplimiento, no en el plugin ni en el manual).
- Batería completa con `ARQ_PERFIL=termico`: 1723 correctas, 3 omitidas.

## 1.48.21-dev — 2026-11-25

Revisión externa (Gemini, resumida por DeepSeek): unos 13 puntos comprobados contra el código real. Solo había que
tocar los cuatro avisos de análisis estático; el resto eran falsos positivos sobre un ZIP que mezclaba versiones.

- **B023 (captura de la variable de un bucle), blindado en cuatro funciones internas** que hoy no fallaban (se usan
  en el acto, nunca se guardan), para que no se conviertan en error si alguna se guardara: `cabinets._niche_symbols`
  (`pt`), `conversion_ranges.analyse_ranges` (`keep`) y `conversion_plan` (`emit`). Se enlaza la variable como
  argumento por defecto. Quitados del registro `tests/ruff_admitido.json`; `ruff --select B023` queda limpio.
- **Falsos positivos descartados, comprobados en el repositorio real:**
  - los cuatro imports a `arquitectura.vendor` funcionan (la carpeta existe, con `walldetect.py` y su `__init__`);
  - `wall_tools` usa dos funciones `outline` distintas (de `curve_tools`, 5 argumentos, y de `space_envelope`, 3);
    no hay firma incompatible;
  - `levels.py` no llama a `slabs.read`: la `read()` señalada es la del diálogo de niveles, sin argumentos;
  - `apply_architectural_change`, `carpentry_properties`, `_spin`, `create_wall` y `create_opening` tienen
    argumentos solo por nombre (`*`), que el analizador contó como posicionales;
  - los puntos de «mezcla de versiones» (openings, defensas, reactor) son del ZIP que revisó Gemini; los ZIP que
    genera el proyecto salen de `git archive HEAD`, de una sola versión por construcción.
- Prueba: la ya existente `test_depuracion_estatica.py` vigila B023 y falla si reaparece.

## 1.48.20-dev — 2026-11-25

**Criterio del propietario (25-11):** salvo con aislamiento por el exterior (SATE), en fachada el pilar no se enrasa
con la cara exterior del muro, para no crear un puente térmico. Va retranqueado al menos 5 cm hacia dentro. La
referencia es la esquina exterior, con un retranqueo a cada lado y el ángulo de una de las alineaciones. Dentro de
un muro, la referencia es un punto de su línea exterior, con el retranqueo y el ángulo del muro.

- **PILAR, opción P:**
  - un clic en la esquina exterior de dos muros coloca el pilar dentro de ellos, a las distancias indicadas
    (0,05 m por defecto) de las dos caras, con el ángulo de la primera;
  - la vista previa lo muestra al pasar por la esquina;
  - en una esquina interior o en otro punto se siguen designando las dos caras;
  - la esquina se busca con tolerancia, sin redondeo.
- La opción U ya sigue el criterio de un muro: una cara, un punto a lo largo de ella, el retranqueo y el ángulo del
  muro.
- Consecuencia para el recubrimiento: con este criterio, la cara exterior del pilar queda dentro del muro y no se
  forra. El caso abierto del parcial 05 (pilar centrado en una fachada) queda como caso particular.

## 1.48.19-dev — 2026-11-25

Integración del parcial 05 de R29 (Codex, revisado por Claude): recubrimientos de pilares (bloque E), adaptados a los
perfiles.

- **Planos 2D:**
  - PILAR y -PILAR ofrecen la partición de recubrimiento: tipo o espesor (7 cm por defecto) y material;
  - ocupa las caras libres sin invadir los muros, y los recintos se recalculan;
  - un solo Deshacer.
- **Modelo Térmico:**
  - se ofrecen además el aislamiento y las clases constructivas de los materiales, que se guardan en el dibujo;
  - en Planos 2D esos valores se conservan ocultos.
- **Geometría por tramos de altura:** un pilar que atraviesa dos plantas toma la capa de cada tramo, con sus
  cantidades.
- **Contrato e IGZ:** llevan las dos capas (`IfcCovering` CLADDING e INSULATION) con su pilar y su superficie
  expuesta.
- **Dos carencias del escritor IFC de IngeTrazo** (fuera de la 1.0), documentadas con un caso mínimo propio para el
  registro E14:
  - mide la superficie del recubrimiento sumando todas las caras del sólido;
  - no crea `IfcRelCoversBldgElements` con el pilar.
- **Queda abierto:** un pilar centrado en una fachada recibe la partición también por la cara exterior; falta
  limitarla al lado del recinto. El bloque E no se da por cerrado hasta resolverlo.
- Los commits llevan como autor la dirección privada de la cuenta.

## 1.48.18-dev — 2026-11-25

Perfiles de trabajo (decisión del propietario, 25-11): **Planos 2D** (por defecto), **Modelo BIM** y **Modelo
Térmico**, acumulativos.

- El perfil decide:
  - qué órdenes aparecen en el menú y en la barra;
  - qué campos térmicos muestran las fichas: cara exterior del muro, orden de capas del tipo y clasificación
    normativa del recinto, también por la línea de órdenes;
  - qué avisa ARQVALIDAR: el orden de capas y la cara exterior, solo en el térmico.
- **No cambia el modelo:** un muro es el mismo objeto BIM en los tres perfiles, y subir de perfil no obliga a
  redibujar.
- Una orden de otro perfil escrita a mano no se ejecuta, y explica a qué perfil pertenece.
- **Órdenes por perfil:**
  - Modelo BIM: EXPORTARBIM y SINCRONIZARARQ;
  - Modelo Térmico: USOSARQ, BIBLIOTECAHE y CATALOGOEC.
- **La 1.0 publica solo Planos 2D** (`perfiles.PUBLICADOS`). La variable `ARQ_PERFIL` fuerza otro perfil para el
  desarrollo; la batería de pruebas usa el térmico, que lo incluye todo.
- El perfil se lee al cargar el plugin: IngeCAD 0.8.0 no permite cambiar después los menús de un plugin. Se
  propondrá a IngeCAD.
- El aviso de unidades de ARQVALIDAR ya no menciona la exportación.

## 1.48.17-dev — 2026-11-25

Integración del parcial 04 de R29 (Codex, revisado por Claude): bloque E, cara exterior y orden de capas.

- **Cara exterior geométrica:** la decide el contorno exterior del edificio. Los patios («exterior descubierto»)
  y los porches («exterior cubierto») declarados como recintos cuentan como exterior. Si un muro no tiene un lado
  único, ARQVALIDAR lo pide y no se adivina. MURO y -MURO permiten forzarla: Automática, Izquierda o Derecha.
- **Orden de capas:**
  - los tipos nuevos de envolvente se definen de exterior a interior, como el catálogo del Ministerio;
  - los de partición, desde la cara dibujada;
  - los tipos anteriores sin ese dato se conservan, con un aviso por tipo en ARQVALIDAR.
- **Aislamiento:** su posición (exterior, en cámara, interior) se clasifica por la clase constructiva de los
  materiales y su posición entre capas, nunca por el nombre. Si falta la clase, se avisa.
- **Contrato de intercambio:** lleva el lado exterior resuelto y la posición física de cada capa. La exportación IFC
  sigue siendo experimental.
- **Sigue pendiente de E:** recubrimientos automáticos de pilares (interfaz, catálogo, regeneración y
  exportación). Después, F y H–K.

## 1.48.16-dev — 2026-11-24

Integración del parcial 03 de R29 (Codex, revisado por Claude): los puntos D1 encargados, con un commit y pruebas
por corrección.

- Los pilares y particiones que llegan desde una planta inferior se pueden designar en la activa aunque aún no
  exista su capa de categoría en ella.
- Ficha de carpintería: el cambio de referencia usa el ancho real de hojas y cerco, y la cara elegida.
- COTAMUROS crea las cotas con el constructor público `AddDimensionCommand` de IngeCAD, sin tocar atributos
  internos.
- Doble clic sobre un forjado o un armario: abre su ficha propia.
- ACTUALIZAEJES conserva el centro de un pilar movido con las órdenes de IngeCAD, con su vínculo a los ejes.
- R29 sigue pendiente: integración de E (con el criterio de cara exterior acordado), F y H–K.

## 1.48.15-dev — 2026-11-24

Dos listas más de una revisión externa (24-11), de unos 90 puntos sobre el plugin y la extensión de IngeTrazo.
Un error real:

- **Cuadro de superficies:** un recinto por polilínea con su entidad dañada hacía fallar el cuadro entero.
  Ahora esa fila lleva el error y el resto sigue.
- **Descartados con razón:**
  - `wall_network.py` y `arquitectura_bim.py` no están truncados (sí lo estaban las copias revisadas);
  - las cotas temporales no se registran en la base de entidades (`Line.new(doc=...)` no las añade);
  - no hay capas duplicadas: la capa de ejes de muro no es de categoría;
  - el cuadro ya regenera, porque va dentro de una orden que lo pide;
  - deshacer una vista que no llegó a hacerse ya está protegido;
  - el giro de un perfil metálico lo resuelve el marco de transformación;
  - el filtro de Tab no puede quedar instalado de una versión anterior de IngeCAD;
  - los nichos solo llegan a `wall_solid` con su muro;
  - la extensión de IngeTrazo crea ella misma los grupos que luego lee, siempre con sus datos.

## 1.48.14-dev — 2026-11-24

Dos listas más de una revisión externa (24-11), de unos 60 puntos; la mayoría los descarta el propio revisor
o son falsos. Cinco reales, menores:

- MEMORIACARP con una carpintería huérfana (muro borrado sin regenerar, o pegada sin él): KeyError. Ahora se
  omite; ARQVALIDAR la señala.
- Escala uniforme (`frame.Affine.uniform`): la tolerancia no era relativa, así que una escala muy pequeña y
  desigual pasaba por uniforme.
- PlanoMemoria: deshacer tras un `do()` que falló pronto daba AttributeError, que tapaba el error original.
- Dibujante (MEMORIACARP): `seccion` tiene valor por defecto.
- La vista previa de las fichas auxiliares atrapa cualquier error en vez de romper el repintado. La huella de
  fuentes de MEMORIACARP tolera un registro sin identificador.
- Descartados con razón:
  - `openings.py` y `grids.py` no están truncados (sí lo estaban las copias revisadas);
  - `crear_rotulos` se ejecuta dentro de la regeneración, que se deshace entera;
  - `ContextoLinea` delega en el contexto;
  - `document.revision` existe en IngeCAD;
  - MOVERCARP ya atrapa los errores de `_state`;
  - las capas de ezdxf no distinguen mayúsculas (ARQMIGRAR renombra bien `arq-pilares`);
  - `SafeArchitecturalCommand` revierte solo;
  - `apply_spacing` y `apply_axis` están bajo `_entrada_segura`;
  - Ángulo antes del origen no llega a insertar;
  - el índice de `huecos_curvos` sí es de curva;
  - un armario adosado no es parte de la envolvente (`IsExternal` falso es correcto);
  - la flecha de facetado es una tolerancia, no una medida que deba escalar;
  - el bloqueo de exportación con vínculos de rejilla rotos es intencionado.
- Encargados a Codex (D1):
  - pilar movido con las órdenes de IngeCAD y su vínculo a la rejilla (`RegenerateGrid.build`);
  - longitudes de huecos y detalles en `filtrar_huecos` (con R30).

## 1.48.13-dev — 2026-11-24

Integración del parcial 02 de R29 (Codex, revisado por Claude), sobre la 1.48.12-dev. R29 no está terminado.

- Rebase de A, B y C sobre v1.48.10-dev, conservando los ajustes de secciones
  y alzados y las correcciones de la depuración.
- Manillas por ambas caras de las puertas abatibles: solo en la activa o en
  las dos hojas; una o dos interiores en ventanas. Catálogo, fichas, variantes
  por texto y memoria comparten los datos. Representación de memoria v3.
- La precisión de facetado solo se ofrece en carpinterías de geometría curva.
- Pruebas de la aparición de manillas en sección y alzado; recorrido con
  fichas y variantes por texto, Deshacer/Rehacer y persistencia DXF/DWG.
- Primer núcleo de E: reglas puras de aislamiento de pilares. La ficha, la
  regeneración y la separación de sus piezas todavía están pendientes.
- Depuración D1: registro de los avisos estáticos revisados y control contra
  avisos nuevos, sin aplicar limpiezas automáticas por motivos de estilo.
- Cobertura de las copias temporales que usa el cargador real, asociada con
  sus fuentes; prueba que detecta la pérdida de esas ejecuciones al medir.
- R29 no está terminado. D queda sustituido por R31; quedan E (integración),
  F, H, I, J y K. No se cambia la versión del plugin en esta propuesta.
## 1.48.12-dev — 2026-11-24

Segunda lista de una revisión externa (24-11): unos 35 puntos comprobados; 22 reales, todos corregidos.

- **Excepciones que rompían órdenes:**
  - COTAMUROS con dos puntos iguales;
  - CARPINTERIA con «hojas» vacío;
  - PILAR con una sección inválida (ya no deja los valores a medias);
  - 2UPN empresillado con separación negativa o no finita;
  - carpintería curva en un muro casi recto (división por cero);
  - ficha de carpintería al cambiar de tipo con una marca puesta (el error escapaba de la señal de Qt; ahora
    se avisa y no se puede aceptar);
  - forjado con un nivel inexistente (pegado de otro dibujo): usa el activo;
  - -PROPIEDADESARQ de un hueco sin muro;
  - NIVELASIGNAR sin selección válida;
  - ficha de barandilla o reja sin separación;
  - un recinto con altura libre imposible ya no deja sin cuadro de superficies a los demás.
- **UNIRMURO de dos muros dibujados en sentidos opuestos:** las carpinterías del segundo conservaban lado y
  jamba, y quedaban invertidas. Ahora se invierten con el muro.
- **Particiones virtuales:**
  - tomaban siempre 3 m de altura; ahora, hasta el nivel siguiente;
  - una copia recibe ya identidad propia.
- **Niveles:** la primera activación de las capas por nivel desde el estado de un nivel reparte también los
  contornos, como el diálogo de niveles.
- **DEFENSA:**
  - ya no acepta las opciones de MURO que la convertían en un muro corriente (categoría, tipo, igual);
  - el doble clic sobre una defensa abre DEFENSA con sus medidas.
- **Doble clic sobre un recinto:** regenera etiqueta y envolvente, como PROPIEDADESARQ.
- **Recintos:** el número y el uso se pueden vaciar.
- **Doble clic sobre una carpintería:** también copia grueso de hoja y materiales.
- **Órdenes:**
  - CURVAMURO acepta «Fin» también con el muro designado;
  - SECCIONARQ/ALZADOARQ vuelven a pedir el lado si la vista no se puede generar;
  - renumerar un eje suelto admite números.
- **TIPOSMURO:** un tipo nuevo solo hereda la categoría de otro con su mismo nombre exacto.
- **LINEASAMURO con rangos de espesor y sin selección:** se leía el dibujo entero en vez de la ventana elegida.
- **Descartados con razón:**
  - `_prompt_source` y `wants_raw_text` existen en la clase base de IngeCAD;
  - `centesimas` recibe grosores ya validados;
  - los métodos heredados por ARMARIOBIM están protegidos con `getattr` o `try`;
  - un armario en un muro curvo se rechaza antes de usar `spec.n`;
  - `mark_manual` se fuerza a propósito: es la solicitud que consume la regeneración;
  - `leaf2` de un armario no se usa.
- **Encargados a Codex:**
  - `target_available` con capas de nivel aún no creadas;
  - `reference_changed` de la ficha de carpintería;
  - doble clic sobre forjados y armarios.

## 1.48.11-dev — 2026-11-24

Lista de posibles errores de una revisión externa (24-11): 20 puntos comprobados, 1 real y 1 menor.

- **Armario con más hojas de las que caben** (registro editado a mano o importado): la regeneración de todo el
  dibujo fallaba con «Ancho insuficiente para las hojas del armario». Ahora ese armario queda sin símbolo, con
  aviso, y ARQVALIDAR y EXPORTARBIM lo señalan como problema del hueco.
- PARAMETROSARQ cuelga su ficha de la ventana igual que las demás fichas (antes, de `ctx.host` sin comprobar).
- Descartados con razón: `catalogo_constructivo.py` no está truncado (la copia revisada sí); `StandardButton`
  existe en la instancia de PySide6 y el botón Aceptar sí se desactiva (prueba nueva); `cabinets.create` valida
  las piezas antes de aplicar la orden, no después; la ficha de muro guarda el tipo elegido (`normalizar_muro`
  lo aplica); el modo de armario ya se valida en `openings.normalise`; `exchange.build` no modifica la lista
  de problemas; la vista previa de la ficha ya atrapa los errores al pintar.
- Pruebas nuevas en `test_revision_deepseek_24_11.py`; las del armario fallan sin la corrección.

## 1.48.10-dev — 2026-11-24

Cuarto lote de la revisión automática de código (24-11): 19 avisos comprobados, 5 reales.

- **PILAR en esquina con un paramento de longitud nula:** daba ZeroDivisionError al confirmar, que la orden no
  atendía. Ahora es un error claro y la orden sigue.
- **Cota de nivel no numérica** (una lista, un texto vacío): el catálogo de niveles daba TypeError; ahora
  ValueError con su mensaje, como el resto de errores del catálogo.
- **Capas bloqueadas:** con alguna capa bloqueada, una orden de muchas entidades leía el dibujo entero una vez
  por entidad. Ahora se lee una vez por orden.
- **Reactor en un dibujo aún sin elementos BIM:** IngeCAD no llamaba al reactor, así que lo que trajera la orden
  (pegar desde otro dibujo) quedaba sin sincronizar hasta la siguiente orden del plugin.
- **Tab rechazado** (sin Tab propio en IngeCAD): borraba lo escrito aunque la orden lo rechazara. Ahora se
  conserva para corregirlo.
- Avisos comprobados y descartados, con prueba cuando aporta: huecos tras rehacer en la conversión (ya apuntan a
  muros vivos), claves e índices de `recognition`, longitud de `opening_ids`, registros POINT sin eje en
  ARQMIGRAR, firma de `region()`, catálogo de niveles en `integrity.py` (ya se lee una vez), `next()` sin
  valor por defecto (el nivel activo está validado), PILAR registrado dos veces (solo se registra uno),
  segunda intersección de PILAR (las rectas ya se sabe que no son paralelas), superficie de recintos tras
  transformar (no se guarda: se recalcula), errores silenciados al deshacer capas (a propósito, para no tapar
  el error original), huecos sin anchura (todo registro la tiene).
- Pruebas nuevas en `test_revision_24_11_lote4.py` y `test_r14_conversion.py`; las de este lote fallan sin la
  corrección.

## 1.48.9-dev — 2026-11-24

Revisión de código de `frame.py` y `convert_tools.py` (24-11), comprobada punto por punto.

- **Simetría de un muro curvo:** `transform_record` conservaba el signo de la curva (bulge) en una simetría. La
  regeneración lo corregía después, leyendo la polilínea, pero quien usaba antes el registro transformado
  (asignar nivel, catálogo de niveles) recibía el arco combado hacia el otro lado. Ahora la curva se toma de la
  polilínea si la hay y, si no, se invierte en una simetría.
- **LINEASAMURO, capas elegidas que no están en la ventana:** se tomaban todas las capas como caras de muro, así
  que muebles o cotas podían convertirse en muros sin aviso. Ahora no se convierte nada y se explica por qué.
- Los segmentos sin pareja de LINEASAMURO se identifican soldando sus extremos con tolerancia, no redondeando.
  Quedan otros `round()` de identificación en el código de conversión: se encargan a R30.
- Pruebas nuevas en `test_ordenes_ingecad.py` y `test_lineas_planos_reales.py`; fallan sin la corrección.

## 1.48.8-dev — 2026-11-24

Revisión de código de `reactor.py` y `sync.py` (24-11), comprobada punto por punto.

- **Forjados y reactores:** el reactor de IngeCAD 0.8 solo vigilaba polilíneas y no tenía los forjados (que son
  sombreados) entre sus clases. Al copiar un forjado con COPIAR, las dos copias compartían identificador hasta
  la siguiente orden del plugin. Ahora vigila también los sombreados y regenera al momento, como con los muros.
  Además, la huella de cada entidad se compara con sus coordenadas exactas, sin `round()`.
- **Nivel inexistente:** un muro restringido a un nivel que no existe (por ejemplo, pegado desde otro dibujo)
  hacía fallar la regeneración de todo el dibujo. Ahora ese muro conserva su base y su altura, pasa a altura
  fija y queda un aviso. Los niveles se leen una vez por regeneración, no una vez por muro.
- Pruebas: `test_reactor_forjados.py` (3); las tres fallan sin la corrección.

## 1.48.7-dev — 2026-11-24

- **Entidades duplicadas tras un fallo** (revisión de código del 24-11, confirmada): si MEMORIACARP Actualizar
  fallaba antes de retirar el plano anterior (por ejemplo, al preparar las capas), el Deshacer interno volvía a
  añadir entidades que seguían en el dibujo. ezdxf las añade dos veces sin avisar. Les pasaba lo mismo a
  SECCIONARQ/ALZADOARQ Actualizar, que copian ese esquema. Nueva función `architectural.reenlazar`, que solo
  devuelve una entidad si está retirada; la usan los Deshacer de MEMORIACARP, de las vistas y de ARQMIGRAR.
- Pruebas nuevas en `test_r28a_plano.py` y `test_vistas_arq.py`; fallan sin la corrección.

## 1.48.6-dev — 2026-11-24

- **Montantes de barandilla:** por un error de coma flotante (1 − 0,80 = 0,19999…), una barandilla de 2 m con un
  80 % de huecos salía con 8 montantes en lugar de 9, y otras combinaciones de longitud y huecos perdían también
  un montante. El recuento usa ahora una tolerancia relativa. **Cambia los modelos ya dibujados** en esos casos:
  al regenerar o exportar, la barandilla gana el montante que le faltaba (decisión del propietario, 24-11).
- La prueba del volumen de `test_defensas_montantes_huella.py` usa ahora 9 montantes calculados a mano y falla
  sin la corrección.

## 1.48.5-dev — 2026-11-24

- **ARQMIGRAR, Deshacer exacto** (revisión de código del 24-11): al deshacer, los contornos antiguos se recreaban
  con sus puntos (x, y), así que uno curvo volvía recto y perdía su identificador, su color y demás atributos.
  Ahora las entidades originales se retiran sin borrarlas y el Deshacer las devuelve tal cual. La corrección
  propuesta en la revisión (`format='xyb'` solo al recrear) no bastaba, porque los puntos ya se guardaban sin
  la curva.
- El eje que crea ARQMIGRAR lleva desde el principio la curva del muro, igual que al dibujarlo. Antes la ponía
  la regeneración posterior.
- Prueba nueva en `test_particiones_nombre.py`; falla sin la corrección.

## 1.48.4-dev — 2026-11-24

Correcciones de las defensas (revisión de código recibida el 24-11, comprobada punto por punto).

- **Montantes de barandilla:** solo se comprobaba el centro de su sección, de modo que junto a un muro (recorte
  recto o a inglete) el montante podía sobresalir de la huella y solapar al muro. Ahora se comprueban las
  cuatro esquinas. El primero y el último, si no caben, se deslizan hacia dentro hasta medio paso en vez de
  desaparecer.
- **Proporción de huecos no numérica:** un texto daba un error poco claro y una lista, un `TypeError` que las
  órdenes no esperan. Ahora las dos dan un `ValueError` con un mensaje claro.
- Pruebas: `test_defensas_montantes_huella.py` (6). Las de los montantes fallan sin la corrección.

## 1.48.3-dev — 2026-11-24

Aspecto de secciones y alzados (observaciones del propietario a la 1.48.2).

- **Relleno de lo cortado configurable** en PARAMETROSARQ > General (ficha y -PARAMETROSARQ): color completo
  en una gama de grises (muy claro, claro —por defecto—, medio, oscuro y casi negro) o rayado diagonal o
  cruzado. El rayado se escala para quedar a 2 mm en el papel a la escala de documentación.
- **Tres grosores**, también configurables: lo cortado (0,50 mm), la **línea de tierra** (0,70 mm, nueva
  capa ARQ-VISTA-TIERRA en la cota ±0,00, más ancha que la vista) y lo visto (0,18 mm, antes 0,25). Las
  líneas de nivel pasan a 0,13 mm. Si las capas ya existían, el Deshacer las devuelve como estaban.
- **Petos y barandillas de cubierta:** prueba nueva que confirma que salen, cortados y vistos. Ya salían
  porque son defensas del modelo; la casa de ejemplo de la 1.48.2 no tenía ninguno.
- Pruebas: dos nuevas en `test_vistas_arq.py`.

## 1.48.2-dev — 2026-11-24

Secciones y alzados (plan de la 1.0.0).

- **SECCIONARQ:** dos puntos de la línea de corte, el lado hacia el que se mira y el punto de inserción.
  Rellena y contornea lo cortado, dibuja lo que se ve detrás sin líneas ocultas, las líneas y cotas de los
  niveles, el título y la marca del corte en planta. Opciones Nombre y Profundidad.
- **ALZADOARQ:** la misma vista sin cortar.
- **Actualizar** (en las dos órdenes) regenera todas las vistas desde el modelo, en su sitio y en un solo
  Deshacer.
- La geometría (`geom/vistas.py`) proyecta los mismos sólidos que se exportan a IngeTrazo e IFC. La
  eliminación de líneas ocultas es exacta, y las juntas coplanarias entre muros y forjados no se dibujan.
- **Catálogo de complementos de IngeCAD:** `PLUGIN = PluginSpec(id="arquitectura", name=...)` va literal,
  como exige su revisión automática (que ya no encuentra problemas); nueva prueba `test_catalogo_ingecad.py`.
- **Corrección de la 1.48.1:** en un dibujo sin migrar, cualquier cambio de muros creaba la capa
  ARQ-PARTICIONES, y los contornos regenerados iban a ella. Ahora todo sigue en ARQ-TABIQUES hasta ARQMIGRAR.
- Pruebas: `test_vistas_geometria.py` (12), `test_vistas_arq.py` (7) y una más en
  `test_particiones_nombre.py`.

## 1.48.1-dev — 2026-11-24

Catálogo de elementos constructivos y particiones.

- **CATALOGOEC** (`catalogo_constructivo.py`): importa a una biblioteca del usuario los IFC que exporta la
  aplicación del catálogo de elementos constructivos (fachadas FC, particiones PT, forjados FJ y cubiertas
  QB), con sus capas, materiales y prestaciones. El plugin no distribuye ningún dato del catálogo: se
  guarda en la carpeta de configuración del usuario, como la biblioteca térmica. Corrige al importar los
  defectos comprobados en esos IFC (GlobalId repetidos, desplazamiento de −140 m, coma decimal en textos
  y en `IFCREAL`, 0 como «sin dato», comentarios). Lector STEP propio, sin IfcOpenShell.
- **Prevalece la biblioteca del Ministerio:** los tipos de muro creados desde el catálogo (`CATALOGOEC tipo`)
  solo llevan nombres de material y espesores; `CATALOGOEC ver` contrasta cada material con el de nombre
  idéntico de BIBLIOTECAHE, avisa de cada diferencia y da la U con el Ministerio, que prevalece sobre la
  declarada. No se presuponen equivalencias: las referencias al catálogo estatal solo se anotan si el
  fichero las declara.
- **Tabiques → Particiones:** categoría `particion`, capa `ARQ-PARTICIONES`, opción «Partición» de MURO,
  categoría «Particiones» de LINEASAMURO. Los dibujos anteriores se leen igual (alias `tabique` /
  `tabiques`), conservan ARQ-TABIQUES hasta `ARQMIGRAR`, que la renombra con sus capas por nivel.
- Se quita un nombre comercial de un comentario de `parameters_arq.py`.
- Pruebas: `test_catalogo_constructivo.py` (12) y `test_particiones_nombre.py` (6). Comprobado además con los
  IFC reales del propietario (40 soluciones; capas y U idénticas a la lectura con IfcOpenShell).

## 1.48.0-dev — 2026-11-23

Muros curvos y LINEASAMURO: aportaciones de otra instancia de Claude sobre la 1.47.1, revisadas,
ajustadas y comprobadas con IngeCAD e IngeTrazo reales por Claude.

- **Muros curvos de hasta 350°** (`curves.MAX_SWEEP`; antes, media circunferencia). Nuevo módulo
  `geom/curved_drafting.py` (Python puro), que reutiliza `junctions.Wall`, `curves.intersect` y `drafting`:
  - MUROPARALELO acepta un muro curvo (cara o eje), un ARC o un CIRCLE y crea un muro concéntrico; sus
    extremos llegan a las caras vecinas, rectas o curvas; con base recta, también ve los muros curvos;
  - DIVIDEMURO divide con muros radiales si los dos puntos están en la misma cara o eje de un muro curvo;
  - MURO hace la esquina en L al terminar en la cara lejana de un muro curvo;
  - UNIRMURO une arcos cuyo resultado pasa de media circunferencia.
- **LINEASAMURO (capa 1):** un anillo con una puerta o ventana ya no pierde el hueco en la costura; un
  conjunto mayor que un muro se reparte cortando solo en muro macizo, a 0,30 m de las jambas
  (`conversion_curves.plan_cuts`, con el tope de los muros curvos). Las medianeras toman el espesor de la
  línea paralela que recorre más longitud de la cara (tramos sumados); un empate a distinto espesor se
  avisa. El empate se decide con una tolerancia, sin redondeos.
- Pruebas: `test_muros_curvos_v2.py` (28), `test_capa1_huecos_curvos_medianeras.py` (51) y
  `test_r48_muros_curvos_mayores.py` (22: bahías de 200°–340°, carpinterías en arcos de 270° y 340° con
  conservación del volumen, y las órdenes ejecutadas en la sesión de IngeCAD). Un muro de 300° con ventana
  llega al IFC de IngeTrazo 0.6.3.2 con 0 errores.

## 1.47.2-dev — 2026-11-23

IFC con IngeTrazo 0.6.3 (primera versión que incluye nuestra aportación #1498).

- La extensión de IngeTrazo rellena el bloque de entrega que el escritor IFC oficial de 0.6.3 lee de
  cada objeto: tipo predefinido, ObjectType, marca (Tag), material y las propiedades comunes que admite
  (IsExternal, FireRating, LoadBearing…). Con ello los muros salen como USERDEFINED + EXTERNALWALL o
  PARTYWALL, o PARTITIONING; los forjados como BASESLAB o ROOF; y puertas y ventanas con su marca.
- El bloque se filtra con la lista de clases y valores del IngeTrazo instalado: una clase que no admite
  (armarios, proxies) no lleva bloque, porque haría fallar la exportación entera; con un IngeTrazo
  anterior a 0.6.3 no se añade nada.
- Las capas de material de muros y forjados no se envían todavía: 0.6.3 solo las admite en IfcCovering.
- Pruebas nuevas en `tests/test_extension_entrega_ifc.py`, incluida la cadena completa contrato → IGZ →
  IFC con el IngeTrazo real (`INGETRAZO_SRC`), que da 0 errores EXPRESS.

## 1.47.1-dev — 2026-11-21

Corrección tras la primera prueba del propietario con la v1.47.

- `MEMORIACARP Actualizar` respeta el plano que el usuario ha desplazado: toma la posición del punto
  ancla, que se mueve con el dibujo, y no la guardada al generarlo. Antes devolvía el plano a su sitio
  original. Prueba nueva en `tests/test_r28a_plano.py`.

## 1.47.0-dev — 2026-11-21

Plano de carpintería (encargo R28-A, desarrollado por Codex y revisado por Claude).

- **Nueva MEMORIACARP** (sustituye a la orden heredada, que solo dibujaba tres fichas de ejemplo):
  - fichas por marca con alzado exterior, símbolo de apertura, cotas DIMENSION con el estilo activo,
    sección horizontal, unidades, plantas, manos, materiales, superficie y recintos;
  - tabla con `core.tables.insert_table` de IngeCAD; modos Todo/Tabla/Fichas, una planta o todas,
    agrupación por marca o planta, escala 1:20/25/50 (inicial: `PARAMETROSARQ` > General > Escala);
  - medidas tomadas de `openings.carpentry_parts` y demás piezas del 3D: no hay un segundo generador;
  - U estimada por áreas con Ug y Uf de BIBLIOTECAHE, rotulada «sin ψ»; «sin datos» si faltan;
  - `MEMORIACARP Actualizar` rehace todos los planos en su sitio y en un solo Deshacer; ARQVALIDAR avisa
    de un plano desactualizado; plano en capas bloqueadas con huellas de las fuentes en XDATA.
- **Marcas P/V/H/A persistentes** en los registros (`mark`, `mark_manual`) y en un catálogo del dibujo;
  igualdad física con la tolerancia de `geom.soldadura` (sin redondeos); posición y mano no separan
  tipos; marca manual en PROPIEDADESARQ aplicada al grupo, con rechazo de colisiones.
- **`-MEMORIACARP`** con los mismos campos y la misma validación que la ficha (prueba de paridad).
- **Ventana oscilobatiente** (TILTANDTURN) de ambas manos en ficha, `-VENTANAARQ`, planta, alzado y 3D.
- ELEMENTOS, SELATRIB, HIPERVINCULO/URL y LISTATEXTOS dicen en su aviso y su ayuda lo que todavía no hacen.
- Estudios B (alzados, secciones y cubiertas) y C (biblioteca de componentes, CC0) actualizados;
  adenda 2: la fase B2 de cubiertas partirá de los esqueletos ponderados de «Tejados y tejas» y ArchXQ.
- Revisión de Claude: 1228 pruebas correctas (una omitida por catálogo externo), 10 recorridos en
  ventana real con xcb y guardado DWG, y MEMORIACARP comprobada además sobre la vivienda de cinco
  recintos de la prueba de aceptación 4 (marcas, recintos, Deshacer/Rehacer, aviso y Actualizar).

## 1.46.0-dev — 2026-11-20

Repaso de todas las órdenes (encargo R27, desarrollado por Codex y revisado por Claude).

- **Variantes `-ORDEN` sin cuadros de diálogo.** 25 órdenes con ficha tienen ya una variante que pregunta
  todo por la línea de órdenes: `-MURO`, `-PILAR`, `-PILARESENEJES`, `-CARPINTERIA`, `-PUERTAARQ`,
  `-VENTANAARQ`, `-HUECOARQ`, `-ARMARIOBIM`, `-FORJADO`, `-RECINTO`, `-EJES`, `-REJILLA`, `-PARAMETROSARQ`,
  `-USOSARQ`, `-TIPOSMURO`, `-NIVELES`, `-NIVELASIGNAR`, `-PROPIEDADESARQ`, `-EDITARARQ`, `-EDITAREJE`,
  `-LINEASAMURO`, `-EXPORTARBIM`, `-SINCRONIZARARQ`, `-BIBLIOTECAHE` y `-AYUDAARQ`. Intro acepta el valor
  entre `<>`, `Anterior` vuelve al campo previo y Esc cancela. Dan los mismos datos que la ficha, porque usan
  las mismas funciones de validación y las mismas operaciones; una prueba de paridad lo vigila.
- **Defectos corregidos** (cada uno con su prueba):
  - EJES ya no se interrumpe con entradas no válidas; EDITAREJE, NIVELES, NIVELASIGNAR, PARAMETROSARQ,
    EXPORTARBIM, BIBLIOTECAHE y SINCRONIZARARQ no se cierran sin ventana: avisan y remiten a su variante;
  - BLOQUE no falla al pulsar un punto antes de elegir el tipo;
  - ESCALERA y las demás órdenes antiguas se deshacen en un solo paso, y las coordenadas escritas llegan
    al punto en vez de tomarse como opción;
  - TIPOSMURO: el intercambio CSV conserva categoría, espesores de capa y materiales con «+»; aceptar la
    ficha ya no redondea las capas, y editar un tipo por texto conserva su categoría;
  - PILAR acepta los nombres completos de sus opciones y valida medidas y giros antes de cambiar nada;
  - CARPINTERIA y RECINTO aceptan opciones con espacios («Tipo de apertura», «Falso techo») y nombres
    con espacios;
  - TRAMA ya no deja una trama vacía fuera del historial;
  - ARMARIOBIM no confunde sus teclas con las cotas de CARPINTERIA;
  - la validación de contornos comprueba cada planta y las bandas de altura, y los grupos de muro
    conservan su identificador al regenerar y al deshacer;
  - la primera activación de niveles regenera los contornos en la misma operación;
  - EXPORTARBIM avisa si la ruta no se puede escribir.
- **Tab y C-16.** Las órdenes con cotas temporales siguen el contrato `Tool.on_tab` propuesto a IngeCAD
  (#155). Si IngeCAD ofrece Tab a la orden, el plugin no instala su filtro de teclado.
- Repaso de las 90 órdenes, sin ventana y en la ventana real de IngeCAD: sin excepciones, con Deshacer,
  Rehacer, validación y guardado en DXF y DWG.

## 1.45.0-dev — 2026-11-20

- **Tab recorre las cotas temporales y fija su valor.** Al dibujar un muro, Tab pasa de la longitud al
  ángulo y vuelve; si antes de pulsarlo se escribe un valor, esa cota queda fijada (en verde y entre
  corchetes) y se activa la siguiente. Lo que no está fijado sigue al cursor: con el ángulo fijado, la
  longitud es la proyección del cursor; con la longitud fijada, la dirección es la del cursor. Intro, o un
  valor e Intro, o un clic, colocan el tramo. Mayús+Tab vuelve a la cota anterior.
- En **CARPINTERIA, PUERTAARQ, VENTANAARQ y HUECOARQ**, Tab recorre la distancia a la izquierda, a la
  derecha y el ancho del hueco. Fijar izquierda y derecha da el ancho; fijar el ancho cambia el del modelo
  (en una puerta, el de la hoja). Intro o un clic en la cara del muro colocan la carpintería; si no cabe,
  se avisa y lo fijado se conserva. En **MOVERCARP**, un valor y Tab mueven la carpintería y activan la otra
  cota.
- El ángulo del muro se muestra como cota propia (arco desde la horizontal), separado de la longitud.
- Sin Tab todo funciona como antes: un número tras el primer punto es la distancia directa de IngeCAD.
- IngeCAD 0.8 solo entrega a la orden las teclas F4 a F6; Tab se recoge con un filtro de teclado que
  actúa solo mientras una de estas órdenes lo admite. Se propondrá a IngeCAD que ofrezca Tab a la orden
  (C-16).

## 1.44.0-dev — 2026-11-19

- **Los muros envían su superficie de paramento al IFC** (`GrossSideArea` y `NetSideArea` en
  `Qto_WallBaseQuantities`): volumen entre espesor, exacta en muros rectos y curvos; la neta descuenta los
  huecos pasantes. IngeTrazo la tomaba de la cara mayor de la malla: en un muro curvo salía la huella
  (1,83 m² en lugar de 18,3 m²) y en un muro con una puerta hasta el suelo no se descontaba el hueco.
  Comprobado en el modelo de la tercera prueba: 21,60 → 19,71 m² con la puerta de 0,90 × 2,10.

## 1.43.0-dev — 2026-11-19

- **Herramientas antiguas (CURVAS3D, VERTPOLY, ESCALERA...): sus preguntas salen como avisos de la orden.**
  Antes las escribían como mensajes y la línea de órdenes de IngeCAD repetía, junto a cada respuesta, el
  último aviso de otra orden (en CURVAS3D aparecía el menú de PEDIT). Un contexto propio convierte en aviso
  toda línea que termina en dos puntos; no se toca el código de cada herramienta.
- CURVAS3D aclara que ARQ-CURVAS3D es la **capa** donde quedan las polilíneas 3D, no una orden.
- Las herramientas antiguas se conservan, por indicación del propietario.

## 1.42.0-dev — 2026-11-19

- **Corregido: PARAMETROSARQ no abría su ficha** («NameError: name 'QComboBox' is not defined»). Faltaba
  una importación desde la v1.37, al añadir «Armarios en la superficie útil». Prueba nueva que abre la ficha.
- **AYUDAARQ es ahora un cuadro de diálogo**: órdenes agrupadas por tema (muros; pilares y rejillas;
  puertas, ventanas y armarios; forjados y niveles; recintos y superficies; cotas y capas; datos BIM y
  comprobación; intercambio BIM y energía; configuración; herramientas antiguas), con buscador y el
  detalle de opciones de la orden elegida. Sin ventana se escribe el mismo texto, ordenado, en la línea
  de órdenes.
  - Añade las 23 órdenes que faltaban (FORJADO, NIVELES, TIPOSMURO, DEFENSA, EJES, UNIONESARQ…) y quita
    la entrada repetida de PILAR.
  - Una prueba exige que la ayuda tenga exactamente las órdenes registradas.
- Se quitan de comentarios y textos del plugin los nombres comerciales que se habían colado en la v1.37
  (regla del proyecto).

## 1.41.0-dev — 2026-11-19

- **Huecos con medidas reales en el IFC (R26-P4, Codex; revisado e integrado por Claude).** La extensión
  envía con cada hueco su tipo (`OPENING`, o `RECESS` para un nicho que no atraviesa el muro) y sus
  cantidades: ancho y alto del registro y espesor del muro como fondo. En forjados, el fondo es el canto;
  un contorno rectangular da sus lados reales y cualquier otro, su área exacta. El contrato `.arqbim` no
  cambia. Con la mejora P4 de IngeTrazo, cada hueco sale como `IfcOpeningElement` vinculado a su muro y
  a su puerta o ventana.
- `scripts/generar_modelo_r26.py aceptacion`: modelo de la tercera prueba en la plataforma de cálculo
  (hueco sin carpintería y cubierta).
- 25 pruebas nuevas.

## 1.40.0-dev — 2026-11-19

- **Nueva orden BIBLIOTECAHE: biblioteca térmica del usuario.** Importa el catálogo de la Herramienta
  Unificada LIDER-CALENER (`BDCatalogo.bdc` de la instalación, el `.bdc.utf8.gz` que publica el IETcc o
  un ZIP), como hacen otros programas de cálculo. El plugin **no distribuye** el catálogo.
  - Lee materiales (λ, ρ, cp, μ o resistencia), composiciones, vidrios (U y g⊥), marcos y huecos.
  - La guarda en la carpeta de configuración del usuario, para todos los proyectos; no va al dibujo.
  - `BIBLIOTECAHE buscar texto` y `BIBLIOTECAHE u Composición [/ techo|suelo]` (U según el DA DB-HE/1).
  - Comprobado con el catálogo de 2015 y con el del IETcc: 761 materiales, 428 composiciones,
    258 vidrios, 17 marcos y 5 huecos; quedan 3 referencias rotas propias del catálogo, que se avisan.
- Es la base del futuro exportador a EnvolventeCTE (estudio del 19-11).
- 17 pruebas nuevas (una solo con un catálogo instalado).

## 1.39.0-dev — 2026-11-19

- **Cada forjado lleva tipo IFC.** El generador del modelo analítico de BIMserver.center (Open BIM Analytical
  Model) agrupa por tipo y lo exige en todos los elementos. Un forjado sin tipo propio lo recibe por su clase
  y su canto («Solera 20 cm», «Forjado 25 cm», «Cubierta plana 30 cm»).
- Comprobado con un IFC de aceptación del edificio sintético (cadena con las ampliaciones P0 a P3b propuestas
  a IngeTrazo): 0 errores EXPRESS, 8 tipos y norte a 30°. Faltan los huecos (P4, encargado).
- 3 pruebas nuevas; 886 en total.

## 1.38.0-dev — 2026-11-19

Valores por defecto según las indicaciones del propietario.

- **Altura por defecto de 3,00 m** (antes 2,70 m) en muros y pilares: PARAMETROSARQ, fichas, MURO, PILAR,
  LINEASAMURO y su plan de conversión.
- **Normativa por defecto, Extremadura (Decreto 10/2019, art. 2.3):** los armarios adosados **computan**
  como superficie útil (`armarios_superficie_util = 'computan'`). El decreto solo descuenta tabiquería y
  divisiones, pilares y conductos de más de 100 cm², suelo de menos de 1,50 m de altura libre y la escalera,
  y trata los armarios como mobiliario (anexo I, 2.1.A). «Descuentan» sigue disponible.
- **Cota de nivel = cara superior del forjado estructural**, el criterio de CYPE: la altura de planta es
  la distancia entre caras superiores de forjados, y la solera del IFC de referencia va de −0,40 a 0,00
  con «Planta baja» a 0,00. El plugin ya lo aplicaba; ahora está documentado en el manual.
- Pendientes anotados en el manual:
  - la escalera interior, que el decreto descuenta, aún no se modela;
  - la accesibilidad (Decreto 135/2018 de Extremadura y CTE DB-SUA) aún no se comprueba.

## 1.37.0-dev — 2026-11-19

Armarios: el espacio IFC sigue el criterio de CYPE (decisión del propietario, 19-11-2026).

- **El `IfcSpace` llega siempre a las caras de los muros.** El armario adosado ya no recorta su sólido ni
  descuenta `NetFloorArea` ni `NetVolume` en `Qto_SpaceBaseQuantities`. En CYPE el armario es mobiliario
  y no limita espacios, y su generador del modelo analítico exige que las caras del espacio coincidan con
  muros y forjados; un espacio recortado contra el armario no se interpretaría.
- **La superficie útil sigue su propio criterio**, elegible en PARAMETROSARQ > General, «Armarios en la
  superficie útil»:
  - «Descuentan» (por defecto): el armario es una división interior fija (vivienda protegida de Madrid,
    tasación);
  - «Computan»: el armario cuenta como superficie útil (habitabilidad de Baleares).

  Afecta a la superficie útil del recinto, al cuadro SUPERFICIES y a `ARQ_Recinto.SuperficieUtil`.
  `ARQ_Recinto` añade `SuperficieArmarios` (la planta de los armarios del recinto) y
  `ArmariosEnSuperficieUtil` (el criterio aplicado).
- **Aviso al empotrar un armario (nicho) en una fachada, medianera o muro de sótano:** el nicho quita espesor
  y debilita el aislamiento térmico y acústico, como los radiadores empotrados. Se avisa al crearlo con
  ARMARIOBIM y en la exportación. El armario adosado sigue siendo el modo por defecto.
- Estudio en el proyecto: `ESTUDIO_armarios_superficies_y_espacios_CYPE_2026-11-19.md`.
- 6 pruebas nuevas.

## 1.36.0-dev — 2026-11-19

Eje de los muros hacia el IFC (encargo R25, paquete P3b; trabajo de Codex, revisado e integrado), y sólidos
estancos lejos del origen.

- La extensión de IngeTrazo pasa en la etiqueta de cada muro recto su **línea de referencia** (`axis`): los
  extremos dibujados (`params.a` y `params.b`) a la cota de la base, con el mismo origen de escena que los
  vértices. Con la ampliación P3b propuesta a IngeTrazo, cada muro tiene una colocación propia (X a lo largo
  del muro, Y su normal izquierda) y una representación `Axis`, de modo que **la dirección de las capas es
  correcta también en los muros girados**. Los muros curvos no llevan eje.
- **Corrección: sólidos lejos del origen y girados.** Con el edificio girado y en coordenadas UTM
  (700000, 4600000), la extensión rechazaba algunos muros («sólido abierto o caras mal orientadas»).
  Había tres causas encadenadas:
  - el mismo vértice salía con dos valores separados por 1e-10 m, y redondear a 7 decimales los separaba;
  - un plano de dintel quedaba a ambos lados de otra frontera de redondeo y dejaba una cara interna;
  - quedaban púas de anchura nula en las jambas.

  Ahora el sólido se calcula en coordenadas locales (origen de metros enteros junto al muro). Los vértices y
  los planos se agrupan con tolerancia y no por redondeo (`geom/soldadura.py`), y se eliminan las púas. El
  validador de la extensión suelda igual.
- Scripts `generar_modelo_r25.py` y `verificar_cadena_r25.py` (edificio a cualquier ángulo, cerca o lejos
  del origen).
- 24 pruebas nuevas; 878 en total. La cadena completa da 0 errores EXPRESS a 0°, 27° y 61°, cerca y lejos del
  origen.

## 1.35.0-dev — 2026-11-19

Capas de material de los muros hacia el IFC (encargo R24, paquete P3 del plan de aportaciones a IngeTrazo;
trabajo de Codex revisado e integrado).

- La extensión de IngeTrazo pasa en la etiqueta de cada muro sus **capas** (`material_layers`, de la cara de
  referencia hacia dentro) y el **desplazamiento de la primera capa** (`layer_offset`). Este se calcula con la
  misma función que construye el sólido: −e/2 si la referencia es el eje, 0 si es la izquierda, −e si es la
  derecha. Las pruebas lo contrastan con las caras reales en cuatro orientaciones.
- Los demás elementos conservan `type` y `material`; las capas solo van en los muros.
- Con la ampliación P3 propuesta a IngeTrazo, el IFC lleva tipos compartidos (`IfcWallType`, `IfcDoorType`…),
  sus conjuntos de capas y su uso en cada muro. Con P2 y P3 juntos, el modelo sintético (tres fachadas,
  medianera, tabique, puerta, ventana, solera y dos recintos) da **0 errores EXPRESS**.
- **Límite conocido:** IngeTrazo aún no da a cada muro una colocación propia orientada según su eje, así que
  en los muros girados la dirección de las capas en el IFC no es fiable. Queda como paquete P3b.
- Scripts `generar_modelo_r24.py` y `verificar_cadena_r24.py` para reproducir la cadena con un modelo público.
- 18 pruebas nuevas; 854 en total.

## 1.34.0-dev — 2026-11-19

Datos que piden los programas de cálculo energético, según un IFC de referencia de un modelador comercial
y los requisitos públicos de los generadores de modelo analítico.

- **Norte del proyecto.** Nueva opción en PARAMETROSARQ › General, en grados en sentido horario desde +Y
  (0 = norte arriba). Viaja en el contrato (`project.north_deg`, normalizado a (−180, 180]), y la extensión
  lo pasa a la escena de IngeTrazo (`scene.north_deg`, Herramientas › Norte). Con la corrección
  propuesta en el PR #1498 de IngeTrazo, llega al IFC como `TrueNorth`.
- **Clase del forjado** (`slab_kind`):
  - forjado entre plantas: `FLOOR`;
  - **solera**: `BASESLAB`, exterior y en contacto con el terreno;
  - **cubierta plana**: `ROOF`, exterior.

  Se exporta con `Pset_SlabCommon.IsExternal` y con `ARQ_Forjado.Tipo` y `ContactoTerreno`. Se elige en la
  ficha de FORJADO o, antes del primer punto, con las opciones `Forjado`, `Solera` o `Cubierta`. Los forjados
  anteriores se leen como forjado entre plantas.
- **Tipo IFC de los recintos:** `INTERNAL`, o `EXTERNAL` para los exteriores cubiertos.
- Cadena comprobada con un modelo como el de la referencia (tres fachadas, medianera, tabique, puerta,
  ventana, solera y dos recintos):
  - con el IngeTrazo 0.6.2.1 oficial, el IFC sigue sin propiedades ni tipos (T-02 y T-05);
  - con las correcciones propuestas a IngeTrazo (T-17 y P1, plan de aportaciones), llegan 22 juegos de
    propiedades, los 10 identificadores, los tipos de todos los elementos y `TrueNorth`.
- 12 pruebas nuevas; 836 en total.

## 1.33.0-dev — 2026-11-19

Tipo IFC de los muros alineado con un IFC de referencia de un modelador comercial (prueba del
propietario: una medianera, tres muros de fachada, un tabique, una puerta, una ventana y una solera).
Son también los valores que piden los generadores de modelo analítico para el cálculo energético.

| Categoría | Antes | Ahora |
|---|---|---|
| Fachada | `STANDARD` | `USERDEFINED` + `ObjectType` `EXTERNALWALL` |
| Tabique | `PARTITIONING` | sin cambio |
| Medianera | `STANDARD` | `USERDEFINED` + `ObjectType` `PARTYWALL` |
| Muro de sótano | `STANDARD` | `USERDEFINED` + `ObjectType` `BASEMENTWALL` |

- `IsExternal` no cambia: verdadero en fachada, medianera y sótano, como en la referencia.
- La tabla está en `wall_categories.IFC_TYPES`, y `ifc_type()` da el par de cada categoría.
- El IFC de IngeTrazo 0.6.2.1 sigue perdiendo `PredefinedType` y `ObjectType` (T-02, T-05). Los
  valores viajan en el contrato y en el IGZ.

## 1.32.0-dev — 2026-11-18

Integra la **entrada revisada de LINEASAMURO** (R22, punto 3), entrega de Codex sobre la v1.31
(`2a2b4a0`), verificada por SHA-256 y revisada por Claude. 824 pruebas (71 nuevas) con IngeCAD 0.8.0.

- **Contrato `arq.entrada-revisada/v1`** (`entrada_revisada.py`, `docs/ENTRADA_REVISADA.md`): un DXF
  `plano.dxf` puede llevar al lado `plano.dxf.procedencia.json`, con su SHA-256, unidades en metros,
  escala comprobada, revisión terminada y el papel y estado de cada capa `REV-*` (y, si hace falta, de
  cada entidad). Solo las caras de muro, puertas y ventanas **confirmadas** se convierten; ejes,
  pendientes, rechazados y candidatos no. La fuente original (croquis, foto, PDF) es informativa y el
  plugin nunca la abre.
- Sin procedencia válida, LINEASAMURO trabaja como siempre, pero **nunca** reconoce las capas `REV-*`
  por su nombre ni las usa como contexto o dentro de bloques.
- Si un muro tiene una interrupción sin puerta o ventana confirmada, se conserva como dibujo y se avisa;
  no se inventa ni vano ni relleno.
- Cualquier cambio del DXF, del JSON o del dibujo invalida la vista previa (se comprueban los hashes al
  analizar y al convertir).
- LINEASAMURO busca la procedencia al empezar; también se carga con la opción `Procedencia` o desde el
  cuadro de clasificación.
- Revisión de Claude: importaciones de `entrada_revisada` al principio de los módulos, no dentro de los
  bucles; la sección del manual pasa al manual principal.
- Cadena con IngeTrazo 0.6.2.1 (caso sintético de un muro): 3,24 m³ en el análisis, el contrato y el
  IFC, sin errores EXPRESS; el IFC sigue sin Psets ni tipos (T-02, T-05).

## 1.31.0-dev — 2026-11-18

- **Retirado el puente antiguo a IngeTrazo** por decisión del propietario: EXPORTARIGZ, CONFIGIGZ y las
  órdenes 3D experimentales MURO3D y HUECO3D, cuyos elementos solo leía ese puente (`igz_bridge.py`,
  `tools3d.py` y las funciones `wall_command`, `opening_command`, `partition_solids` y `export_spec` de
  `architectural.py`). El paso a IngeTrazo es EXPORTARBIM con la extensión. `ensure_arch_layers` pasa a
  `architectural.py`.
- `arquitectura/README.md` (un leeme de la v1.2 ya sin validez) se sustituye por una nota que remite al
  manual y a la guía del código.
- Solo se prueba con la última versión de IngeCAD (0.8.0) e IngeTrazo (0.6.2.1), por directriz del
  propietario.

## 1.30.0-dev — 2026-11-18

Integra **R21 de Codex** (cambiar tipos desde IngeTrazo con vuelta a IngeCAD) y su revisión general de la
v1.28, sobre la v1.29. Entrega verificada (SHA-256); 753 pruebas con IngeCAD 0.8 y 744 + 9 con la 0.7.

- **Panel «Propiedades de Arquitectura» en IngeTrazo** (`ingetrazo_ext/_arq_edit.py`): tipo, apertura,
  hojas, materiales y perfiles de muros, puertas, ventanas y armarios, regenerados con el mismo código del
  plugin. Los cambios que alteran la planta quedan pendientes hasta aceptarlos en IngeCAD.
- **`.arqcambios` y SINCRONIZARARQ** (`roundtrip.py`, `roundtrip_model.py`): comprobación del dibujo de
  origen, conflictos elemento a elemento (por defecto se conserva IngeCAD), validación en una copia y un
  solo Deshacer.
- **Instalación de la extensión:** ahora se copia **toda** la carpeta `ingetrazo_ext` (incluida
  `arq_shared`), y hay que reiniciar IngeTrazo. Los modelos antiguos deben exportarse de nuevo para ser
  editables.
- **RG-01 (revisión de Codex):** una carpintería con medidas negativas (cerco, hojas, retranqueo…) se
  rechaza en la ficha y al crearla o editarla, y ARQVALIDAR señala los registros antiguos sin corregirlos
  en silencio (`openings.dimension_problems`).
- **Integración (dirección técnica):**
  - `ingetrazo_ext/arq_shared/` ya no se guarda en el repositorio: se copia de la fuente al construir el
    ZIP y al pasar las pruebas, así no puede quedar desfasada. Incluye `defensas.py` y
    `particiones_virtuales.py`; la orden PARTICIONVIRTUAL pasa a `wall_tools.py`, porque
    `particiones_virtuales.py` debe poder cargarse sin IngeCAD.
  - **La guía del código va en cada ZIP con su versión** (`GUIA_DEL_CODIGO_v<versión>.md` en la raíz y en
    `docs/`); una prueba lo comprueba.

## 1.29.0-dev — 2026-11-18

Dos elementos nuevos, estudiados en los manuales de herramientas BIM de arquitectura que aportó el
propietario, y la primera etapa de ordenación del código. 738 pruebas con IngeCAD 0.8 y 729 + 9 con la
0.7; cadena real con IngeTrazo 0.6.2.1 comprobada.

- **DEFENSA** (`defensas.py`): barandilla, balaustrada o antepecho dibujado como un muro con la categoría
  «defensa». Hereda encuentros, niveles, edición y Deshacer; cierra recintos (terrazas); no admite
  carpinterías; avisa del DB-SUA 1 si mide menos de 1,10 m. Exporta `IfcRailing` (GUARDRAIL o BALUSTRADE)
  con `Pset_RailingCommon`, o `IfcWall` PARAPET si es macizo. En 3D, la barandilla lleva pasamanos y
  montantes dentro de la huella de planta. La extensión de IngeTrazo admite `IfcRailing` (capa
  ARQ-DEFENSAS): **actualice también el fichero de la extensión**.
- **PARTICIONVIRTUAL** (`particiones_virtuales.py`): línea sin espesor que separa recintos. El reparto
  (`geom/spaces.split_by_partitions`) es exacto: las superficies de los dos lados suman la de la estancia.
  Una partición que no cruza la estancia no separa. Se edita con órdenes de IngeCAD y los recintos se
  rehacen solos. En el contrato va en `virtual_partitions`, y cada recinto cita las suyas
  (`virtual_boundaries`). IngeTrazo no escribe aún `IfcVirtualElement`.
- **CARPINTERIA**: una distancia escrita que no cabe en el muro (por ejemplo, en una defensa) ahora
  se informa; antes interrumpía la orden con un error.
- **Código:** guía en español (`docs/GUIA_DEL_CODIGO.md`) y resumen en español en la cabecera de los
  60 módulos.

## 1.28.0-dev — 2026-11-17

Revisión general de la aplicación (dirección técnica). Informe completo en el proyecto:
`REVISION_GENERAL_v1.28_2026-11-17.md`.

- **Rendimiento en planos grandes.** Edificio de prueba con 220 muros, 100 recintos y 100 puertas:
  añadir un tabique pasa de 2,67 s a 0,46 s; una puerta, de 2,66 s a 0,43 s; RECINTO, de 0,62 s a
  0,12 s; EXPORTARBIM, de 3,08 s a 0,78 s. Tres causas, corregidas sin cambiar ningún resultado:
  - cada recinto recalculaba la unión de toda la red de muros (`geom/spaces.components` se guarda ahora
    en el resultado, que es definitivo);
  - los niveles buscaban las carpinterías de cada muro recorriendo el dibujo entero una vez por muro
    (`wall_constraints.openings_by_wall`, un recorrido);
  - el motor de encuentros probaba todas las parejas de muros; ahora solo las que pueden tocarse, por
    cajas que contienen todo lo que cada prueba acepta. Se ha comprobado con escenas aleatorias que el
    resultado es idéntico, no solo parecido, al del motor anterior.
- **Espesor escrito en MURO, MUROPARALELO y MUROCURVO.** Antes, `25` hacía un muro de 25 m y `3,4`
  uno de 3,4 m de espesor. Ahora la coma decimal vale para espesores de hasta 1,5 m; `3,4` es el
  punto (3, 4) de IngeCAD; un número mayor de 1,5 se lee en cm (hasta 100) o en mm (hasta 1500), con
  aviso; lo demás se rechaza.
- **Persistencia comprobada:** guardar el DXF con IngeCAD y reabrirlo da el mismo contrato BIM, byte a
  byte (prueba nueva).
- **Cadena con IngeTrazo 0.6.2.1 oficial** sobre un edificio de 84 muros, 36 puertas y 36 recintos:
  mismos recuentos y volúmenes en el IFC; solo los errores ya conocidos de T-03.
- Eliminadas 13 funciones sin uso en `wall_network.py` (−196 líneas).

## 1.27.0-dev — 2026-11-16

Integra R23 de Codex (observaciones del usuario a la v1.24), revisada y adaptada a la v1.26: SHA-256 correcto;
718 pruebas con IngeCAD 0.8 y 709 + 9 con la 0.7; cadena IGZ comprobada con IngeTrazo 0.6.1 y 0.6.2.

- Iconos en todas las órdenes del menú; LINEASAMURO justo antes de «Intercambio BIM».
- Ficha de carpintería: planta y alzado a la misma escala, sin solaparse, con las medidas al pie.
- **Nivel activo** en la barra de herramientas del plugin (IngeCAD 0.8), con encendido, inutilizado y
  bloqueado sobre las capas nativas de cada nivel; un nivel bloqueado no se edita. En 0.7, `NIVELES ESTADO`.
- **Categoría del muro**: fachada, tabique, medianera y sótano, cada una en su capa (`ARQ-MEDIANERAS` y
  `ARQ-SOTANO` nuevas); `IsExternal`, PARTITIONING y marcas de medianera y contacto con el terreno.
- **Muro hasta un nivel** con desfases (la altura fija sigue por defecto); la altura resultante sigue a los
  niveles en un solo Deshacer, y cada recinto toma solo su tramo.
- **Armario adosado** por defecto (no corta el muro, reduce la superficie útil); el nicho se conserva.
  Cuerpo como `IfcBuildingElementProxy` ARMARIO_FIJO; requiere actualizar la extensión de IngeTrazo.
- C-08 (controles de plugins en la barra de capas de IngeCAD) documentada, sin enviar.
- Revisión de la dirección: las comprobaciones de bloqueo salen enseguida cuando no hay capas bloqueadas ni
  niveles organizados por capas (con 200 muros, un muro nuevo pasaba de 0,27 s a 0,46 s; ahora 0,30 s), y el
  monitor de la barra se detiene si el anfitrión cambia, en lugar de fallar cada medio segundo.
- Límite conocido: el IFC oficial de IngeTrazo 0.6.x crea una sola planta, relaciona mal los recintos y no
  transmite tipos, propiedades ni cantidades; el IGZ sí conserva los datos.

## 1.26.0-dev — 2026-11-16

Cotas temporales al dibujar muros y colocar carpinterías, como en los programas BIM habituales. Desarrollo
de la dirección técnica; 682 pruebas con IngeCAD 0.8 y 673 + 9 con la 0.7; comprobado con capturas de la
interfaz real.

- **CARPINTERIA**: al pasar el cursor por un muro aparecen la distancia a la referencia de cada lado (fin del
  paramento libre o jamba de otra carpintería) y el ancho del hueco, este en la otra cara para no cruzar el
  giro. La cota activa va en naranja: escribir un número (`1,20`, `120cm`) coloca el hueco a esa distancia.
  `F6` u opción `Cota` cambia la cota activa; `F4` u opción `Eje` mide a la jamba o al centro del hueco.
  Un número mayor de 30 sigue siendo el ancho de hoja en milímetros/centímetros, como antes.
- **MOVERCARP** (nueva): designar una carpintería y moverla con sus cotas temporales, escribiendo la distancia
  o con un clic en el muro (centro). Conserva la identidad BIM; un solo Deshacer; no la mueve si no cabe.
- **MURO**: muestra la longitud y el ángulo del tramo (`2,24 <0,0°`) y la distancia desde su extremo a la cara
  paralela más cercana a cada lado. Un número escrito es la longitud (distancia directa de IngeCAD).
- Las cotas no se dibujan: IngeCAD 0.8 las muestra como entidades virtuales con texto real, de tamaño
  constante en pantalla; en IngeCAD 0.7 solo se muestran sus líneas.

## 1.25.0-dev — 2026-11-16

Integra R16-3 de Codex (recintos limitados por la envolvente), revisada: SHA-256 correcto; 674 pruebas con
IngeCAD 0.8 y 665 + 9 con la 0.7; volúmenes analíticos y cadena IGZ/IFC comprobados.

- **RECINTO por envolvente** (por defecto): suelo en la cara superior del forjado inferior y techo en la cara
  inferior del forjado superior del nivel activo; con falso techo, bajo él. Los faldones futuros no recortan
  un recinto cubierto por forjado horizontal. Sin límite superior se usa la altura de reserva; `Altura` fija
  una altura manual y `Envolvente` vuelve al cálculo. Los recintos antiguos conservan su altura manual.
- Huecos y cobertura parcial de forjados por zonas: `Height` es la altura libre máxima y `NetVolume` el
  volumen exacto por zonas, contrastado con la malla estanca.
- **RECINTO por polilínea** (también cóncavo), con longitud temporal junto al cursor; el contorno sigue a la
  polilínea al moverla, copiarla o editar sus vértices. Un solo Deshacer.
- La ficha muestra el límite superior, la altura libre máxima y el volumen neto.
- Fuera de alcance: AJUSTARRECINTO por cubierta y forjado inclinado (R16-4).

## 1.24.0-dev — 2026-11-16

Integra la entrega R16-0 + R16-1/2 de Codex (inicio de la fase 5), revisada: SHA-256 correcto; 649 pruebas
con IngeCAD 0.8 y 640 + 9 con la 0.7 (32 nuevas). Cadena IGZ/IFC comprobada con IngeTrazo 0.6.1 y 0.6.2.

### Niveles (R16-1)
- **NIVELES:** catálogo de plantas (nombre y elevación) y nivel activo, que se aplica a muros, pilares y
  forjados nuevos. La primera confirmación (o `NIVELES MIGRAR`) asigna lo existente a «Planta baja» sin
  cambiar cotas ni identificadores; abrir un dibujo no lo migra. Cambiar la elevación desplaza los elementos
  del nivel; no se elimina una planta con elementos.
- **NIVELASIGNAR:** pasa la selección a otro nivel, conservando la cota absoluta o alineándola. Las puertas
  siguen a su muro.

### Forjados (R16-2)
- **FORJADO:** horizontal, con nombre, material, espesor (crece hacia abajo) y desfase de la cara superior
  respecto al nivel; contorno por puntos (también cóncavo) y huecos interiores con la opción `Hueco`.
- **HUECOFORJADO:** añade huecos a un forjado existente. Edición desde Propiedades; un Deshacer.
- `.arqbim` v3 (solo si hay niveles o forjados; los dibujos sin ellos siguen en v1/v2). Hay que actualizar
  la extensión de IngeTrazo.

### IngeTrazo
- Sus exportadores (0.6.1 y 0.6.2) siguen escribiendo una única planta «Storey» y no exportan el catálogo de
  niveles al IFC (T-03). El catálogo y los identificadores sí se conservan en el IGZ.

Pendiente: R16-3 (recintos limitados por forjado, cubierta o falso techo) y R16-4 (cubierta y falso techo).

## 1.23.0-dev — 2026-11-15

Integra la entrega R14-e de Codex, revisada: SHA-256 correcto; 617 pruebas con IngeCAD 0.8 y 608 + 9 con la
0.7. Cadena `.arqbim` → IGZ → IFC comprobada con IngeTrazo 0.6.1 y 0.6.2 (sin errores de esquema; volumen
del muro con nicho correcto).

- **ARMARIOBIM:** armario empotrado como **nicho parcial** en su muro anfitrión (ancho, fondo, altura, base,
  hojas y apertura corredera o abatible); el muro conserva el espesor restante en planta, 3D y cantidades.
  Los frentes son `IfcDoor` de armario. Si se reduce el espesor del muro, se valida antes para que el nicho
  no pase a ser un corte pasante.
- **LINEASAMURO:**
  - recupera los retornos escalonados de fachada cuyo solape es menor que la longitud mínima;
  - **rangos de espesor independientes** para muros, medianeras y tabiques (opción en la ficha), sin
    emparejar caras de categorías distintas.
- El IFC de IngeTrazo sigue omitiendo las relaciones de hueco y los atributos del frente (T-04, T-02).

## 1.22.3-dev — 2026-11-15

Integra la entrega R14-d + R19 de Codex (pruebas del usuario con planos reales, sin incluirlos), revisada:
SHA-256 correcto; 552 pruebas con IngeCAD 0.8 y 543 + 9 con la 0.7. En los dos planos de prueba: una puerta
más (13), los 28 huecos anteriores conservados, 11 de 11 ventanas con marco medido y los arcos de giro
retirados del dibujo original.

### LINEASAMURO
- **Ventanas:** se lee el marco entre jambas, su profundidad y su retranqueo (posición «a distancia»); el
  lado exterior sale de la envolvente o de un alféizar inequívoco.
- **Arcos de giro** reconocidos se retiran con la conversión (iban quedando en la capa original).
- **Puerta junto a un muro transversal** (extremo libre): se recupera si hay arco real.
- **Correderas por el exterior** del muro o tabique (dos hojas aparcadas fuera): se reconocen como pareja y
  piden «Puertas» para confirmarse.
- **Retornos cortos de fachada** apoyados en ambos lados: se recuperan (no explica todos los casos).
- **Armarios:** categoría propia; la geometría que no se interpreta ya no se oculta, y no se cortan muros de
  lado a lado en su zona. El nicho parcial BIM está diseñado (docs/R14d_R19.md) pero no implementado.
- **Escaleras:** aviso con el número de objetos clasificados que se conservan como dibujo.
- **Capas:** `guess_roles` reconoce ARQ-MUROS, ARQ-TABIQUES, ARQ-PUERTAS, ARQ-VENTANAS y ARQ-ARMARIOS; los
  tabiques se exportan como `IfcWall` PARTITIONING.

### Capas y rejilla
- `ARQ-PILAres` pasa a **`ARQ-PILARES`**; ARQMIGRAR renombra la capa de dibujos anteriores en un Deshacer.
- `ARQ-HIPERVINCULOS` ya no se crea con las demás capas: solo al usar HIPERVINCULO.
- **Rejilla:** las cotas quedan fuera de las burbujas y su texto tiene tamaño propio en mm de papel, editable.

Pendiente: fachada del plano concreto, nichos de armario, rangos mixtos de espesor, revisión visual en Windows.

## 1.22.2-dev — 2026-11-15

Integra la entrega R18 de Codex (fallos de uso encontrados por el usuario en Windows), revisada: SHA-256
correcto; 521 pruebas con IngeCAD 0.8 y 512 + 9 con la 0.7.

- **EJES no dejaba situar la rejilla:** la ficha creaba los botones Aceptar/Cancelar pero no los colocaba
  (también la de EDITAREJE). Ahora: número de ejes en X y en Y, **tabla de separaciones** por vano con
  totales y «Todas iguales», punto de inserción con la malla en vista previa y giro opcional. EDITAREJE
  cambia una separación y desplaza los ejes siguientes y sus pilares, en un solo Deshacer.
- **LINEASAMURO:** la zona se dibuja como rectángulo desde la primera esquina y se **resaltan** las entidades
  de las capas clasificadas que se leerán; usa la designación de IngeCAD (ventana o captura) y pasa esos
  mismos objetos al análisis.
- **Tipos de muro:** se muestra el **espesor total** (suma de capas) en la lista y en el detalle; la ficha
  MURO avisa si el espesor no coincide con el del tipo. Pendiente: exportar `IfcWallType`.

## 1.22.1-dev — 2026-11-14

Integra la entrega R14-c de Codex (LINEASAMURO tras la prueba del usuario con un plano real), revisada:
SHA-256 correcto, parche aplicado sobre 92eb4d9, 500 pruebas con IngeCAD 0.8 y 492 + 8 con la 0.7, y DXF de
ensayo sintéticos. Con el plano real del usuario (privado, ×4): 61 muros y 20 puertas (19 en la 1.22.0).

- **Puertas dobles:** dos giros con bisagras opuestas que abren al mismo lado hacen una puerta de dos hojas,
  también con hojas desiguales; el número de hojas se conserva hasta el registro BIM.
- **Ancho del hueco** medido entre jambas (tolerancia 5 mm), no por los radios de giro ni por un ancho de
  catálogo; con caras cortadas a distinta distancia, se toma la abertura común.
- **Correderas:** los paneles paralelos solapados pueden ser puerta o ventana; sin más datos se avisa y se
  deja un vano para que el usuario lo designe como Puertas o Ventanas. Igual con la corredera de bolsillo.
- **Encuentros oblicuos** (L, T y X): los espesores se proyectan según el ángulo antes de decidir si una
  interrupción es un encuentro o un hueco.

## 1.22.0-dev — 2026-11-14

Integra la entrega C1/D2 de Codex (encargos R13-A2 y R14), revisada: SHA-256 correcto, parche aplicado sobre
la v1.21 sin conflictos; 464 pruebas con IngeCAD 0.8 y 456 + 8 omitidas con la 0.7.

### Carpintería en el espesor del muro (A2)
- Posición «a distancia»: retranqueo desde la cara de apertura o la opuesta, validado contra el espesor.

### Carpintería curva (C1)
- En muros curvos, la ficha elige carpintería **plana** (en la cuerda) o **curva**: ventana fija, ventana
  corredera y puerta corredera siguen el arco, facetadas con la misma lista de estaciones en planta y en
  3D (flecha máxima 2 mm). Las abatibles curvas se rechazan con un aviso.
- Ancho y posición medidos sobre el arco (eje o cara). CURVAMURO conserva la carpintería y su posición.
- Pendiente: el IFC de IngeTrazo pierde las dimensiones y relaciones de los huecos curvos (T-09, T-04).

### Rejillas estructurales (D2)
- **EJES / REJILLA**: malla de una vez (`3x5,40 4,20`), números en una dirección y letras en la otra (sin I,
  O ni Ñ; después de Z, AA), prefijo y sufijo, burbujas en círculo o hexágono en ambos extremos, capa
  `ARQ-EJES` en trazo y punto gris fino. Eje suelto por dos puntos.
- **EDITAREJE** (mover, estilo, renumerar), **PILARESENEJES** (pilares en todas las intersecciones o en una
  zona, un Deshacer) y **ACTUALIZAEJES** (para IngeCAD 0.7).
- Un pilar en una intersección guarda su marca (por ejemplo `B-3`) y se mueve con el eje (reactores en 0.8).
  La marca viaja en `Pset_ColumnCommon.Reference` y, como IngeTrazo no escribe ese conjunto, también en el
  nombre exportado (`[B-3]`).
- Cotas en cadena y totales de la rejilla, regeneradas al mover un eje.
- Las rejillas viajan como datos (`reference_grids`) en `.arqbim` e IGZ; IngeTrazo no admite `IfcGrid`
  (T-14). Pendiente: ejes curvos o radiales y ortogonal según la rejilla.

## 1.21.0-dev — 2026-11-14

### Clasificación normativa de los recintos (CTE e ITC-BT-25)
- La ficha del recinto tiene un grupo nuevo con **una etiqueta por documento**: DB SI (uso y ocupación),
  DB SUA 4, DB SUA 9 (uso del recinto y unidad de uso), DB HE, DB HE 3, DB HR, DB HS 2, DB HS 3, DB HS 6 e
  ITC-BT-25. Son 11 conjuntos y 122 etiquetas, con las categorías de los propios documentos (catálogo
  facilitado por el usuario).
- «Proponer según el uso (vivienda)» rellena lo que se deduce sin ambigüedad del uso del recinto
  (Dormitorio → DB HR protegido, DB HS 3 dormitorio, ITC-BT-25 dormitorios…). El resto lo elige el usuario.
- La clasificación se guarda en el recinto, se edita con PROPIEDADESARQ o con doble clic (un Deshacer) y se
  exporta como conjunto de propiedades `ARQ_ClasificacionCTE`, que llega al IFC si IngeTrazo escribe los
  conjuntos propios (consulta #1222).
- Clasifica; **no comprueba el cumplimiento**. La densidad de ocupación del DB SI y su cálculo quedan para una
  versión posterior, con los valores verificados contra el texto oficial.

## 1.20.3-dev — 2026-11-14

Integra la entrega R14-b de Codex (calidad de LINEASAMURO), revisada: SHA-256 correcto, parche aplicado sobre
88f9756, 391 pruebas con IngeCAD 0.8 y 386 + 5 con la 0.7 reproducidas. Con un plano real del usuario
(privado, escalado ×4) pasa de 11 a 19 puertas reconocidas, con las mismas 16 ventanas, y desaparece el
muro duplicado de la entrada retranqueada.

- Trazos contiguos de una misma cara se reúnen antes de emparejar: tabiques de 0,10 cortados por los marcos.
- Puertas dobles con dos giros en las jambas, aunque no haya hoja dibujada; pivotes desplazados por el marco.
- Vidrio: cobertura acumulada de líneas fragmentadas, anclada a las jambas; tolera alféizar exterior.
- Machones alineados: cada discontinuidad se decide por separado (sin muros fantasma).
- Entrada retranqueada: el frente se separa solo con dos retornos y una puerta posterior dibujada.
- Previsualización con símbolos: puerta con su giro, ventana con su vidrio, vano con una X.
- Las desviaciones respecto al `walldetect` original de cad2ingetrazo están en `docs/DESVIACIONES_walldetect.md`.

## 1.20.2-dev — 2026-11-14

Prueba del usuario con un plano real de LINEASAMURO (privado; no se incorpora) y entrega R14 de Codex.

### Corregido (dirección técnica)
- **Planos que no están a escala real.** El plano de prueba estaba dibujado a 1/4: muros de 0,05–0,075 y
  giros de puerta de 0,20. LINEASAMURO lo trataba como metros y emparejaba líneas al azar (13 «muros» y 3
  huecos sin sentido). Ahora, si los giros de la carpintería miden menos de 0,35, **se detiene** sin tocar
  el dibujo y propone el factor (`ESCALA ×4`). Con el plano escalado salen 27 muros y 26 huecos.
- **Capas apagadas o inutilizadas.** Se leían igualmente. Ya no se convierten (salvo lo designado con
  clics); el aviso dice cuántos objetos se han omitido.
- **Designar con ventana.** «Designar gráficamente» solo admitía objetos uno a uno. Ahora, al pulsar en
  vacío, se abre una ventana: hacia la derecha toma lo que queda dentro; hacia la izquierda, lo que toca.

### Integrado de Codex (R14, revisado)
- Huecos en muros curvos reconocidos por LINEASAMURO (carpintería plana en la cuerda; la curva sigue
  pendiente).
- La previsualización dibuja los ejes curvos; la confirmación detecta cambios en definiciones de bloques
  y unidades; los identificadores de huecos se conservan al Deshacer/Rehacer; HATCH de aristas rectas.
- Reabrir el cuadro respeta las capas puestas en «No convertir».

## 1.20.1-dev — 2026-11-14

Revisión a fondo de LINEASAMURO para planos con la carpintería en una sola capa (puertas y ventanas
dibujadas con líneas y polilíneas, como en muchas aplicaciones LISP).

### Corregido
- **Carpintería en una capa.** El cuadro de R12 solo ofrecía «Puertas», «Ventanas» y «Vanos», y la categoría
  elegida se imponía a todos los huecos de esa capa: una capa con puertas y ventanas salía entera como
  puertas. Nueva categoría **«Carpintería (puerta o ventana según el dibujo)»**, que no impone tipo: el giro
  dibujado hace la puerta y las líneas de vidrio, la ventana. «Puertas» y «Ventanas» siguen siendo órdenes
  explícitas, también para excepciones designadas con clics (por ejemplo, una puerta corredera sin arco).
- **Planta dentro de un bloque.** Las entidades de un bloque se clasificaban con la capa de la referencia,
  no con la suya: todas las líneas del bloque recibían una única categoría. Ahora cada una va por su propia
  capa (la capa «0» toma la de la referencia, como en DXF), salvo que la referencia se designe con clics. El
  cuadro lista también las capas interiores de los bloques. Los votos de puerta y ventana y el tipo de muro
  (muro, medianera o tabique) se leen igualmente dentro de los bloques.

### Añadido
- El cuadro propone, la primera vez, la categoría de cada capa por su nombre (*pared*, *muro*, *pilar*,
  *carp*, *puert*, *ventan*, *escal*, *reja*, *barand*…); las de *cámara*, *aislamiento* y *cota* quedan sin
  convertir. El operador confirma o cambia.
- Si falta `_arqbim_sync.py` en IngeTrazo, la importación se detiene antes de tocar nada y explica qué copiar.

## 1.20.0-dev — 2026-11-14

Integra la entrega R12 de Codex (encargo de frentes abiertos), revisada por la dirección técnica: SHA-256
correctos, parche aplicado sobre 5e49bbe y las mismas cifras reproducidas (329 pruebas con IngeCAD 0.8; 324
y 5 omitidas con la 0.7; 6 pruebas aparte con el núcleo oficial de IngeTrazo 0.6.1).

### Reimportar en IngeTrazo sin duplicar (R12, F1)
- Volver a abrir un `.arqbim` **actualiza** el modelo en lugar de añadir otra copia.
  - Los elementos se reconocen por su identificador BIM.
  - Los cambiados se sustituyen conservando su objeto, los nuevos se añaden y los que ya no existen se retiran.
  - Todo es **un solo paso de Deshacer**. Si nada ha cambiado, no se toca la escena.
- Usa la orden de historial que IngeTrazo ofrece a las extensiones (`_arqbim_sync.py`, junto a la extensión;
  hay que copiar los dos ficheros).
- Límites: las importaciones anteriores a esta versión no se migran solas, y si chocan se rechazan. Dos
  modelos con el mismo nombre de fichero se tratan como el mismo.

### LINEASAMURO con clasificación (R12, F4)
- Al lanzarla se abre un **cuadro de clasificación**: cada capa se asigna a muros, medianeras, tabiques,
  pilares, puertas, ventanas, vanos, rejas, barandillas o escaleras, o se excluye.
  - «Designar gráficamente» permite asignar objetos con clics; prevalecen sobre la capa.
- Lee también **rellenos y rayados simples** (HATCH/SOLID) y la geometría de **bloques**, sin explotarlos.
- **Previsualización** de ejes y recuento antes de tocar el dibujo; Intro o «Confirmar» aplica, «Cancelar»
  descarta. Un Deshacer devuelve el plano original.
- Rejas, barandillas y escaleras se clasifican pero **quedan pendientes**: no se convierten todavía.
- Sin ventana (pruebas, scripts) se conservan las opciones de siempre (K/L/R).

### Fichas auxiliares (R12)
- `element_sheets.element_form` reúne las fichas de muro y pilar (con esquema de la sección) y prepara las de
  viga, pasamanos, barandilla y reja. Estas cuatro solo recogen parámetros: aún no hay orden que las inserte.

### Pruebas y estudios (R12)
- Regresiones de partición de polígonos (F5): sin cambios en el algoritmo.
- T-09 medido con el IngeTrazo oficial: un muro curvo de 4,44 m sale en el IFC con 0,33 m de longitud y 2,70 m
  de espesor; ya está cubierto por la consulta #1222.
- C-07: IngeCAD 0.8 guarda la XDATA con acentos correctamente; el aviso no se ha reproducido.

## 1.19.0-dev — 2026-11-14

Incorpora lo que la auditoría R10 de Codex propone y conviene ya (carpinterías 3D, ficha de carpintería,
identidad del intercambio, higiene del repositorio), tras evaluarla una a una.

### Carpinterías en 3D (R10, S1)
- **Puertas y ventanas ya no llegan a IngeTrazo como un bloque.** Cada una se construye con sus piezas reales:
  - el **marco**, un solo anillo alrededor del hueco (en una puerta, jambas, cabecero y un umbral de 5 mm);
  - las **hojas** donde cierran: una o dos en las puertas abatibles y fuera del cerco en las correderas;
  - en las ventanas, los cuatro **perfiles** de cada hoja con su **vidrio** (corredera en sus guías);
  - el **alféizar**, que sobresale de la fachada.
- **Mismo origen que la planta.** Las piezas salen del mismo registro y de las mismas reglas que el símbolo en
  planta (`openings.carpentry_parts` junto a `plan_symbol`).
- **Una sola malla en IngeTrazo.** Todas las piezas van en la malla de la puerta o la ventana, con el material
  de cada pieza en sus caras (vidrio translúcido). Así el IFC las escribe todas en el mismo `IfcDoor` o
  `IfcWindow`, y IngeTrazo mide bien su ancho y su alto (`OverallWidth/OverallHeight`), porque la cara del
  marco es el contorno completo.
  - Un contenedor con piezas hijas, como hace el ejemplo Windowizer, se habría perdido en el IFC: es T-08,
    reproducido y registrado.
- **Datos de cada pieza.** El volumen es el de las piezas, no el del hueco. Las piezas (nombre, función,
  material y volumen) viajan en el `.arqbim` y en el IGZ, que sirve como base de una memoria de carpintería.

### Ficha de carpintería (R10, S2)
- **Vista previa** del alzado (desde la cara hacia la que abre) y de la planta, con las medidas.
  - Se dibuja con el mismo código que la planta y el 3D.
  - Se actualiza al cambiar cualquier dato.
- **Materiales por pieza:** marco, hojas, vidrio y alféizar.
  - Se guardan en la carpintería y llegan al 3D.
  - Al pasar de puerta a ventana, cambian a los habituales de cada tipo.
- **Validación:** un cerco más ancho que el hueco desactiva «Aceptar» y se explica.
  - La ficha indica qué piezas tendrá en 3D.
- **DB-SUA (R10, H12):** el aviso dice solo lo que comprueba, el ancho de paso de la puerta frente al anejo A
  («cumple / no cumple; no evalúa el itinerario»), y ya no habla de «válida» o «NO válida».

### Intercambio (R10, S3)
- El tipo de apertura viaja con su valor canónico (`SWINGING`, `SLIDING`, `SIDEHUNG`, `FIXED`), no con su
  nombre traducido.
- La extensión de IngeTrazo comprueba las piezas: índices de pieza válidos, y piezas solo en puertas y
  ventanas.

### Repositorio (R10, H07 y H08)
- La CI no se ejecuta por cambios solo de documentación, y un envío nuevo a la misma rama cancela el anterior.
- El README ya no copia cifras de pruebas que caducan.

## 1.18.0-dev — 2026-11-10

Responde a la primera prueba del usuario con IngeCAD 0.8 e IngeTrazo 0.6.1 en Windows 10: la cadena completa
funcionó (dos IFC sin errores de validación). Corrige lo que señaló y añade las fichas que pidió.

### Fichas
- **TIPOSMURO** sin argumentos abre el catálogo de tipos de muro del dibujo: cada tipo con sus capas (espesor
  y material, desde la cara dibujada), su espesor total, nuevo, duplicar, eliminar y ordenar capas.
- **La ficha de MURO** elige el tipo del catálogo y muestra sus capas; el espesor sale de ellas. Si luego se
  cambia el espesor a mano, el muro deja de llevar unas capas que ya no suman.
- **USOSARQ** sin argumentos abre la ficha de usos del edificio: certificado energético, DB-HE (con carga y
  horario en «otros usos») y DB-SI/DB-SUA.
- **El uso del recinto** se elige de una lista de usos habituales, o se escribe.
- **La ficha de PILAR** elige el punto de inserción (cuatro esquinas, mitad de las caras o centro, como el
  teclado numérico), el recubrimiento y el perfil metálico.
- Las órdenes cuelgan sus fichas de la ventana de IngeCAD. Antes solo lo hacían las herramientas: el cuadro de
  problemas de EXPORTARBIM y la ficha de recinto al hacer doble clic no llegaban a abrirse.

### Correcciones
- **PILAR usa las referencias a objetos de IngeCAD** (extremo, punto medio, intersección, rejilla...) al
  colocar el pilar. Antes la herramienta se declaraba «de designación» y recibía el cursor sin forzar; ahora
  solo lo es mientras pide caras de muro (opciones P y U).
- **Recubrimiento de pilares**: un pilar aislado se recubre entero; uno que corta un muro, solo por la parte
  que queda fuera de él. Los muros recuperan la parte del recubrimiento que quedaba dentro. La superficie del
  IfcCovering es ahora la superficie vista (caras al aire por la altura); el área en planta va en
  ARQ_Recubrimiento.
- **MUROCURVO y CURVAMURO con el ORTO activo**: el punto de paso del arco ya no se fuerza a la recta de los
  extremos, que daba un muro recto o un error. Se usa `Tool.ortho_applies` de IngeCAD.
- **Carpintería más rápida**: con el plano de la prueba (11 muros, dos curvos y cuatro pilares) el análisis
  de la vista previa pasa de 0,66 s a 0,14 s, y colocar una puerta, de unos 2 s a 0,3 s. Mismo resultado:
  cajas envolventes antes de intersecar, puntos ordenados al partir aristas y triangulación que solo prueba
  vértices cóncavos.
- **Falso «no cabe»** al colocar una puerta cuando la cara opuesta del muro estaba partida por un pilar u otro
  muro: se tomaba el tramo más largo de esa cara y no el que queda enfrente del clic.
- **Codificación del DXF**: los parámetros del dibujo se guardaban con acentos sin escapar en un DXF que se
  declara ANSI_1252. Ahora el DXF es todo ASCII.

### IngeTrazo (registro T-09, sin enviar)
- La medición (metrado) de un muro curvo en IngeTrazo es la superficie de su huella, no la de su paramento:
  IngeTrazo mide el muro por su cara mayor, y un muro curvo son muchas caras pequeñas. Además sustituye las
  cantidades exactas que envía el plugin (longitud 16,62 m pasa a 0,62 m). Se documenta; no se envía hasta que
  respondan #1221 y #1222.

## 1.17.0-dev — 2026-11-09

Integra la auditoría independiente de la v1.15 (25 hallazgos), con las decisiones del usuario: el plugin
funciona siempre con IngeCAD e IngeTrazo oficiales, nada se bloquea sin explicación y las órdenes de
IngeCAD se aceptan.

### Comprobación antes de exportar
- EXPORTARBIM revisa el dibujo antes de escribir el modelo:
  - datos BIM ilegibles;
  - elementos sin identidad o con identidad copiada (también recintos);
  - puertas y ventanas sin muro;
  - huecos que no caben o se solapan;
  - medidas imposibles.
- Si encuentra algo, abre un cuadro con la lista. Al seleccionar un problema se resaltan sus elementos en el
  dibujo. El operador decide entre exportar sin ellos o cancelar y corregir. Antes, esos elementos se perdían
  sin aviso o se exportaba un modelo con identidades repetidas.
- ARQVALIDAR informa de lo mismo.
- Hallazgos de la auditoría: ARQ-AUD-0001, 0005, 0013 y 0024.

### Órdenes de IngeCAD sobre elementos BIM
- Mover, girar, escalar, simetría y copiar funcionan con el IngeCAD oficial y sin parches. Cada elemento lleva
  un marco de referencia invisible que IngeCAD transforma con él. Al regenerar o exportar, el plugin lee la
  transformación y ajusta los datos BIM:
  - espesores y capas de los muros;
  - sección de los pilares;
  - lado del muro y cara hacia la que abre la puerta (en la simetría);
  - punto interior del recinto.
- Nada se rechaza. Lo que no se puede representar exactamente se avisa: un perfil metálico escalado pasa a
  sección rectangular genérica.
- Hallazgos de la auditoría: ARQ-AUD-0003, 0015, 0021 y 0022.

### Geometría e historial
- Los encuentros se resuelven por bandas de altura: dos muros que no comparten altura no se recortan (0002).
- La curvatura de un muro se toma del dibujo (0004).
- Áreas y volúmenes no dependen de la distancia al origen (0016).
- Una regeneración que falla no deja restos (0006).
- Rehacer no acumula contornos (0023).

### Extensión de IngeTrazo
- Valida el contrato entero antes de importar (0012):
  - identidades y GlobalId únicos;
  - sólidos cerrados;
  - huecos dentro de su muro;
  - relaciones hueco–relleno;
  - cada clase solo con sus atributos (por ejemplo, un recinto no puede llevar capas de muro).
- Las coordenadas lejanas siguen la regla oficial de IngeTrazo (`formats/recenter.py`): a más de 100 km, el
  modelo se desplaza cerca del origen en metros enteros, se avisa y se guarda el desplazamiento. Un segundo
  modelo usa el mismo desplazamiento.
- Si IngeTrazo ofrece importar geometría y datos en un solo paso, se usa; si no, se importa como hasta ahora.
- La definición guardada conserva la planta y las capas de material (0014).
- Probado con IngeTrazo 0.6.1 oficial con 12 modelos (el plano del usuario, coordenadas UTM, 3 km, 100 huecos,
  muros curvos…): 0 errores en IfcOpenShell. El IFC de IngeTrazo oficial todavía no escribe los huecos ni sus
  relaciones; las propuestas para IngeTrazo están preparadas.

### LINEASAMURO para planos reales
Probado con el plano 563 del usuario.
- Reconoce las capas por su nombre: muros (pared/muro), pilares y carpintería. Las opciones `K`, `L` y `R` las
  fijan y quedan guardadas en el dibujo. Escaleras, cotas y cámaras ya no se leen como muros.
- Lee las plantas que están dentro de un bloque, sin modificarlo.
- Reconoce las medianeras dibujadas con una sola cara: las cierra con la línea paralela más próxima de otra
  capa, normalmente el límite con el vecino.
- Los pilares dibujados como contorno cerrado pasan a PILAR.
- La opción `P` fija la tolerancia de paralelismo para muros antiguos.
- Las líneas de muro que se quedan sin pareja no se ocultan: quedan seleccionadas para revisarlas.

### IngeCAD 0.8: lo oficial, cuando existe
IngeCAD 0.8.0, todavía en desarrollo (la versión publicada es la 0.7.0), incorpora lo que este plugin había
pedido. Se usa cuando está presente; con IngeCAD 0.7, la versión instalable hoy, todo sigue como antes y está
probado.
- **Reactores.** Tras mover, girar, escalar, hacer una simetría o copiar con IngeCAD, el plano se regenera
  solo, en el mismo paso de deshacer; ya no hace falta `UNIONESARQ`.
- **Doble clic.** Sobre un muro arranca MURO con sus propiedades; sobre una carpintería, CARPINTERIA con su
  modelo; sobre un pilar, PILAR con su sección; sobre un recinto, abre su ficha.
- **F5.** Llega a MURO por la vía oficial (`Tool.on_key`); el atajo provisional queda solo para versiones
  anteriores. Con IngeCAD 0.8 los dos a la vez cambiaban la cara dos veces: era el fallo de la integración
  continua.
- **Selección.** La selección y el encuadre de los elementos con problemas usan las funciones oficiales.

### Opciones generales (PARAMETROSARQ, pestaña General)
- Trabajar con usos de recinto (0025): con usos, la ficha pide el uso y es el uso el que clasifica el recinto;
  sin usos, lo clasifica el nombre.
- Cota mínima de COTAMUROS.

## 1.16.0-dev — 2026-11-09

### Corregido
- **La importación en IngeTrazo fallaba** con «Volumen distinto … 0.278689 != 0.278775» en un plano real
  situado a unos 35 m del origen. IngeTrazo 0.6.1 calcula el volumen con números de 32 bits en
  coordenadas absolutas y, lejos del origen, pierde unas décimas de litro. La extensión ahora:
  - exige a IngeTrazo solo que cada sólido sea estanco;
  - comprueba el volumen con su propio cálculo de 64 bits, referido a un vértice del sólido;
  - muestra el error en un diálogo si la importación falla, en vez de cerrarse en silencio.

  Probado con el plano del usuario (`Pruebadwg.arqbim`) en IngeTrazo 0.6.1 sin cambios: 23 elementos,
  todos estancos, e IFC escrito. Anotado como T-01 en `docs/REGISTRO_UPSTREAM.md`.

### Añadido
- **SUPERFICIES dibuja el cuadro de superficies en el plano**, en el punto que se indique. Columnas: Nº,
  Recinto, Uso, superficie útil, coeficiente, superficie computable, altura y si es habitable. Incluye los
  totales y el criterio de cómputo.
  - Se dibuja en la capa `ARQ-CUADROS`. `A` actualiza el cuadro existente en su sitio y `T` cambia la
    altura del texto.
  - Se crea y se deshace en una sola operación.
- **COTAMUROS: cotas automáticas.** Se dibuja una línea con dos clics:
  - si atraviesa los muros, acota en cadena todas las caras, pilares y jambas que cruza;
  - si va por fuera y paralela a una fachada, acota sus esquinas y sus huecos.

  Añade la cota total; la opción `O` la quita. Los puntos salen del mismo contorno que el modelo 3D.
  Son cotas normales de IngeCAD en la capa `ARQ-COTAS`, con el estilo `ARQ` (metros, dos decimales con
  coma y trazo oblicuo).
- **Símbolos de carpintería más detallados en planta:**
  - puertas con jambas de cerco con rebaje y hoja dibujada con su grueso;
  - ventanas con perfiles de hoja, vidrio, marca de encuentro entre hojas y alféizar cerrado;
  - correderas con sus carriles.
- **Pruebas en Windows.** La integración continua pasa las pruebas también en Windows. Es una prueba sin
  pantalla, no la del IngeCAD instalado, que sigue pendiente.

### Cambiado
- **Menú.** Las órdenes que dibujan sin datos BIM se han pasado al submenú «Herramientas antiguas (sin
  datos BIM)»: PUERTA, VENTANA, MURO3D, ESCALERA, TRAMA y otras. Los submenús principales son
  Construcción, Documentación e Intercambio BIM, y solo contienen órdenes BIM.
- **El ZIP de la versión incluye las pruebas** (`tests/`), `scripts/` y `docs/`, con las propuestas
  enviadas a IngeCAD e IngeTrazo. Así, quien instala desde el ZIP puede pasar `python -m pytest -q`.

## 1.15.0-dev — 2026-11-07

### Añadido
- **Ficha de carpintería.** CARPINTERIA, PUERTAARQ, VENTANAARQ y HUECOARQ abren al empezar una ficha, como
  MURO y PILAR. La ficha recoge:
  - el tipo (puerta, ventana o hueco), la apertura y el número de hojas;
  - la hoja, con las medidas UNE 56803 o la comercial de 925 mm, y la segunda hoja;
  - el ancho del hueco, la altura, el antepecho, el ajuste del cerco, el cerco y el remate;
  - el nombre, el tipo, el material y la clase IFC.

  En las puertas muestra al momento el paso libre según DB-SUA. La opción `D` la vuelve a abrir.
- **Ficha de recinto.** RECINTO abre al empezar una ficha con el nombre, el número, el uso, si es interior
  o exterior cubierto, la altura libre, el falso techo y el nivel. La opción `D` la vuelve a abrir.
- **PROPIEDADESARQ y EDITARARQ reconocen carpinterías, huecos y recintos.** Se designan por su símbolo, su
  portador, su contorno o su rótulo, y se editan en su ficha conservando su identidad.
  - Una carpintería puede cambiar de modelo, de medidas y de posición.
  - En un muro curvo, el ancho de la carpintería es el plano.
- EXPORTARBIM informa también de cuántas puertas, ventanas y huecos ha exportado. Antes solo contaba muros,
  pilares y recintos, aunque las carpinterías ya se exportaban.

## 1.14.1-dev — 2026-11-07

### Corregido
- **MURO no creaba ningún tramo en IngeCAD** («No module named 'shapely'»). El cálculo de superficie útil,
  añadido en la v1.11, usaba la biblioteca shapely, que IngeCAD no instala. Como se ejecuta en cada
  regeneración, fallaba cualquier orden que creara o cambiara un elemento. Las pruebas no lo detectaron
  porque su entorno sí tiene shapely. Ahora ese cálculo usa solo Python (casco convexo y rectángulo mínimo).
- Pruebas nuevas (`tests/test_sin_dependencias.py`):
  - el código del plugin y de la extensión solo puede importar la biblioteca estándar, IngeCAD y lo que
    instala su `requirements.txt`;
  - una sesión completa (muros, pilar, muro curvo, ventana, recinto, SUPERFICIES y exportación) se ejecuta
    con shapely bloqueado.

## 1.14.0-dev — 2026-11-07

### Añadido
- **Manual de uso** (`docs/MANUAL.md`, también en el ZIP): se actualiza con cada versión. Una prueba
  comprueba que corresponde a la versión del plugin y que documenta todas las órdenes de la barra.
- **Edición de muros curvos:**
  - ESTIRAMURO los alarga o acorta siguiendo su circunferencia, hasta un punto o hasta el corte con una línea;
  - PIVOTAMURO mueve un extremo y conserva el ángulo de arco;
  - BORRATRAMO borra el tramo entre cruces con muros rectos o curvos;
  - PARTEMURO abre un vano y deja dos muros sobre la misma circunferencia;
  - UNIRMURO une dos muros curvos de la misma circunferencia.
- **CURVAMURO con carpinterías:** al curvar o enderezar un muro, sus puertas y ventanas conservan su ancho
  real y su posición relativa. Si alguna deja de caber, no se aplica nada.
- **Muro circular:** opción `O` de MUROCURVO, con centro y punto o radio. Son dos medias circunferencias.
- **LINEASAMURO reconoce arcos:** dos arcos concéntricos (ARC o tramos curvos de polilínea) separados un
  espesor de muro son un muro curvo.

### Corregido
- Sólidos 3D: los vértices separados menos de 1 µm se funden en uno. Una jamba que caía a una fracción de
  micra de un vértice de una cara curva dejaba dos puntos que la precisión simple de IngeTrazo fundía, y el
  muro dejaba de ser estanco (encontrado con una ventana en un muro circular). Lo cubre una prueba.
- ARQVALIDAR distingue los arcos por su punto medio. Las dos mitades de un muro circular comparten
  extremos y se contaban como líneas sobrantes.
- La ayuda (AYUDAARQ) mostraba «v0.8»; ahora muestra la versión real, definida en un solo sitio.

### Limitaciones conocidas
- MUROPARALELO y DIVIDEMURO solo toman referencias rectas.
- El gesto de esquina en L al terminar un MURO solo recorta muros rectos.
- LINEASAMURO no reconoce puertas ni ventanas en muros curvos.

## 1.13.0-dev — 2026-11-07

### Añadido
- **Muros curvos.** Un muro curvo es el mismo muro BIM que uno recto, con su curvatura (`bulge`) en el
  registro y en el eje CAD (un arco de polilínea). Sus caras son arcos concéntricos verdaderos.
  - El motor de encuentros los resuelve con los mismos tres pasos que los rectos. Las esquinas se calculan
    donde se cruzan de verdad las caras: recta con circunferencia o dos circunferencias. Valen para L, T
    contra un muro curvo, cruces, nudos de tres muros y referencia por una cara.
  - La huella se sigue en cuerdas de 1 mm como máximo. Planta, recintos, 3D e IFC usan los mismos polígonos.
  - En planta las caras curvas se dibujan como arcos (ARC). ARQVALIDAR las compara igual que las rectas.
  - Los recintos se cierran contra caras curvas, con su superficie.
  - El IFC lleva la longitud desarrollada y, en los parámetros, el radio y el centro.
  - **MUROCURVO** dibuja un muro curvo: punto inicial, punto final y punto de paso (o la flecha en metros).
    Encadena el siguiente muro desde el final.
  - **CURVAMURO** curva un muro existente por un punto de paso o una flecha. Con 0 lo endereza.
    Sus extremos, y por tanto sus encuentros, no cambian.
  - Una simetría u otra edición del eje en IngeCAD se recoge en UNIONESARQ y en el reactor: el dibujo manda.
- **Carpinterías en muros curvos:** puertas, ventanas y huecos.
  - El hueco tiene jambas radiales y caras curvas, en planta, en 3D y en el vacío IFC.
  - La carpintería es plana y va sobre la cuerda entre sus jambas, dentro de la banda que es muro en las
    jambas y en el centro. Si no cabe un cerco plano en el espesor, se avisa.
  - El ancho que se pide es el de la carpintería (la cuerda); el registro guarda además su desarrollo
    sobre el muro.
- Iconos MUROCURVO y CURVAMURO; MUROCURVO entra en la barra.

### Limitaciones conocidas
- Hasta media circunferencia por muro: no hay muros circulares completos.
- ESTIRAMURO, PIVOTAMURO, BORRATRAMO, PARTEMURO y UNIRMURO aún no trabajan con muros curvos (lo dicen
  al designarlos). Un muro con carpinterías no se curva.
- LINEASAMURO no reconoce todavía arcos como caras de muro.

## 1.12.0-dev — 2026-11-07

### Añadido
- **LINEASAMURO**: convierte las líneas de un plano antiguo (dos clics enmarcan la zona) en muros con su
  espesor, y los huecos con giro o acristalamiento dibujados en puertas, ventanas o vanos, en un solo paso
  de deshacer. Las líneas de origen pasan a la capa apagada ARQ-PLANO-ORIGEN (o se borran / conservan).
  Lectura geométrica de `cad2ingetrazo` (GPL-3.0-or-later), incorporada sin cambios en `arquitectura/vendor/`.
- **USOSARQ**: tres clasificaciones independientes del edificio: tipo para la certificación energética,
  uso DB-HE (residencial / otros, con carga interna y horario) y uso DB-SI. Se exportan al proyecto IFC
  y a cada espacio (`ARQ_Usos`).
- Paso libre DB-SUA de cada puerta (≥ 0,80 m en el marco y ≥ 0,78 m abierta), en el eco al crearla y en el IFC.
- Altura habitable por tipo de estancia: 2,50 m en general y 2,20 m en baños, aseos, vestíbulos, pasillos
  y distribuidores (Decreto 10/2019, Anexo I).
- La hoja de 925 mm se avisa como medida comercial (UNE 56803 normaliza 625, 725 y 825).
- IngeTrazo: la definición arquitectónica completa viaja en `scene.plugin_data` y se conserva en el IGZ.
- **Iconos nuevos** (25) para menús y barra de herramientas, dibujados como un plano: un muro son sus dos
  caras, una puerta su hoja y su giro, un pilar un cuadrado aspado. Siguen la paleta de IngeCAD (trazo
  claro, acento azul acero, amarillo solo para lo que se borra) y se generan con `scripts/iconos.py`.
  La barra queda con 15 órdenes.

## Qué cambia

1. **`geom/` (nuevo, Python puro, sin dependencias):**
   - `geom/junctions.py`: motor de encuentros por nodos. Esquinas L con inglete exacto
     a cualquier ángulo y con espesores distintos, uniones T (el muro pasante conserva su
     huella), cruces X, nodos de 3 o más muros, escalones colineales, referencias de eje
     o de cara, y esquinas dibujadas hasta la cara (caso `35.dxf`). Cada muro recibe UNA
     huella propia; las huellas no se solapan entre sí ni con los pilares.
   - `geom/solids.py`: sólido 3D estanco de cada muro a partir de esa misma huella, con
     puertas y ventanas como huecos reales (sin caras interiores).
   - `geom/polygon.py`: núcleo de polígonos (recortes convexos y pegado de piezas).
2. **`UNIONESARQ`** usa el motor nuevo dentro del mismo comando con deshacer/rehacer. Cada
   línea del contorno conserva el ID del muro al que pertenece.
3. **`EXPORTARBIM` (nuevo):** escribe un `.arqbim` (JSON, contrato versionado) con la geometría
   final, los GUID IFC estables, nivel, material, tipo, Psets, cantidades y huecos. Ya no
   hace falta configurar fuentes ni un Python de IngeTrazo.
4. **Extensión para IngeTrazo** (`ingetrazo_ext/arquitectura_bim.py`, en el ZIP): abre los
   `.arqbim` desde IngeTrazo instalado o portable y los inserta como grupos BIM etiquetados.
5. **Eje CAD como fuente de verdad:** la exportación toma el eje de la polilínea visible; si el
   XDATA `a/b` quedó desfasado (MOVE/ROTATE/MIRROR genéricos) lo avisa. Un ID duplicado
   (COPY) bloquea la exportación con un mensaje claro.
6. **`reactor.py`:** si IngeCAD incorpora el gancho de reactores propuesto (parche en
   `upstream/ingecad/`), tras MOVE/COPY/MIRROR/ROTATE el plugin reasigna ID a las copias,
   sincroniza el XDATA y regenera el contorno **en el mismo paso de deshacer**. En un IngeCAD
   sin el gancho, el plugin funciona como antes.
7. `EXPORTARIGZ`/`CONFIGIGZ` siguen disponibles como «puente antiguo».

## Reglas del motor (explícitas)

- Tolerancia de mismo punto: 1 mm. Nada se une por simple proximidad.
- Esquina dibujada hasta la cara: se une si cada extremo cae dentro de la franja del otro
  muro, cerca de su extremo.
- T: el extremo dentro de la franja de otro muro (lejos de sus extremos) se prolonga hasta la
  cara opuesta y se recorta contra el pasante.
- Ángulo mínimo entre muros: 5°. Por debajo se tratan como paralelos.
- Inglete máximo: 6 × espesor. Por encima, corte recto.
- Propiedad de solapes: pilar > muro. En una T gana el pasante. En los demás casos decide
  `join_priority` (XDATA, opcional), luego el espesor y luego el orden de dibujo.

## Pruebas (carpeta `tests/` del ZIP)

| Archivo | Qué comprueba |
|---|---|
| `test_junctions.py` | 66 casos L/T/X/nodos/colineal/caras/proximidad/pilares, contrastados con shapely |
| `test_dxf_regression.py` | `34.dxf`, `35.dxf`, `36.dxf`: solape 0, geometría ideal y 8 líneas por recinto (16 en 35/36) |
| `test_solids.py` | Sólidos estancos; volumen = área en planta × altura − huecos |
| `test_ingecad_integration.py` | Plugin cargado con el **cargador real** de IngeCAD, `Document`/`History` reales, deshacer/rehacer, COPY/MOVE/MIRROR |

Para ejecutarlas hacen falta las fuentes de IngeCAD en `PYTHONPATH` y `pytest`, `ezdxf` y
`shapely` (shapely solo se usa en las pruebas).

## v1.6.1-dev (5-11-2026, tras la primera prueba en Windows)

- `UNIONESARQ` no se veía hasta regenerar la pantalla: el comando ahora pide la regeneración
  a IngeCAD (`needs_regen`).
- `EXPORTARBIM` (y el antiguo `EXPORTARIGZ`) fallaban al abrir el diálogo de guardar: se pasaba
  como ventana padre el método `window` de Qt en lugar de la ventana. Nuevo `compat.dialog_parent`.
- Regresión: el contorno de `36.dxf` coincide línea a línea con `36_contornos_v1.4.2.dxf` (16 líneas).

## v1.6.2-dev (6-11-2026) — Fase 1: el muro se maneja como un objeto

Problema visto en Windows: el eje BIM del muro está en una capa apagada y lo visible son
líneas de contorno derivadas. Al copiar esas líneas quedaba un «recinto fantasma»: dibujado,
pero sin muros BIM.

- **Un grupo nativo por muro** (`ARQ_<handle>`): eje + sus líneas de contorno, con el indicador
  *seleccionable* de los grupos de IngeCAD. Al pinchar o designar por ventana cualquier línea
  del muro se selecciona el muro completo, y COPIAR, DESPLAZAR, BORRAR o SIMETRÍA actúan sobre
  el objeto BIM y su dibujo a la vez. Los grupos se guardan en el DXF (diccionario ACAD_GROUP).
- **`UNIONESARQ` repara lo que dejan los comandos genéricos**, en un solo paso de deshacer:
  - una copia (mismo ID que su original) recibe identidad nueva con `copied_from`; el original,
    el de handle más antiguo, conserva la suya;
  - un eje o un pilar desplazado actualiza `a`/`b`/`center` desde la geometría CAD;
  - regenera el contorno, eliminando las líneas sobrantes, y rehace los grupos.
  Funciona con IngeCAD oficial; con el gancho de reactores propuesto ocurre automáticamente al
  terminar la COPIA o el DESPLAZAMIENTO.
- `UNIONESARQ` ya no destruye entidades: igual que el BORRAR de IngeCAD, desvincula las líneas
  antiguas y las conserva, y deshacer/rehacer devuelve los mismos objetos. Corrige un fallo al
  deshacer una COPIA reparada por el reactor.
- **`ARQVALIDAR`** compara el contorno del dibujo con el que producen los muros: avisa de
  líneas sin muro BIM (recinto fantasma), de líneas que faltan y de muros sin grupo.
- `EXPORTARBIM` con identificadores duplicados indica ahora que `UNIONESARQ` lo resuelve.
- Pruebas: `tests/test_seleccion_grupos.py` (selección por grupos real de IngeCAD, COPY/MOVE
  reales, recinto fantasma, guardado en DXF, deshacer/rehacer). 95 correctas + 4 omitidas con
  IngeCAD oficial; 99 con el gancho de reactores.

## v1.7.0-dev (6-11-2026) — Fase 2: dibujo de muros

- **`MURO`**:
  - **I** o **F5** cambia la cara por la que se dibuja (cuerpo del muro a un lado u otro de la
    línea trazada). F5 funciona como tecla mientras `MURO` está activo; IngeCAD no la usa.
  - **G** (iGual) toma espesor, altura, cota, referencia, tipo, material y planta de un muro
    existente designado por su contorno.
  - **Gesto T/L**: terminar el muro en la cara **próxima** de otro hace una T; terminar en la
    cara **alejada** hace una L y recorta el otro muro, que conserva su parte más larga y su
    identidad BIM. Sus carpinterías mantienen la posición; si el recorte eliminara una, la
    esquina se rechaza con un aviso. Todo en un solo paso de deshacer.
- **`MUROPARALELO`**: muro paralelo a una cara (o a cualquier línea) a una distancia dada, en
  el lado que se indica; sus extremos se ajustan a las caras de los muros vecinos, también
  oblicuos, para que formen T. Repetible.
- **`ESTIRAMURO`**: alarga o acorta el extremo designado de un muro hasta una línea límite.
- **`PIVOTAMURO`**: mueve un extremo de un muro; el otro queda fijo.
- **Motor de encuentros** (fallo encontrado por las pruebas de esta fase):
  - El centro del nodo es el cruce de los **ejes**, no el de las líneas de referencia. Con un
    muro referido a su cara, la huella se partía con un solape.
  - Dos extremos cuyos ejes terminan en el mismo punto forman una esquina aunque se hayan
    dibujado por caras distintas (antes, a 45°, se tomaba por T).
- Pruebas nuevas: `test_drafting.py` (46 casos de geometría contra el motor y shapely),
  `test_wall_tools.py` (las herramientas con Document/History reales) y `test_f5_ventana.py`
  (F5 en la ventana real de IngeCAD, en un proceso aparte).
- **`RECINTO`** (espacios BIM básicos, véase `docs/DISENO_ESPACIOS.md`):
  - Con un clic dentro de una estancia se crea un recinto `IfcSpace`: contorno exacto entre las
    caras de muros y pilares, con los pilares exentos descontados como islas, y etiqueta con
    nombre y superficie. Opciones antes del clic: Nombre, Altura y Uso.
  - Es **asociativo**: guarda el punto interior y `UNIONESARQ` recalcula su contorno, superficie
    y etiqueta cuando se mueven los muros. Copiar un recinto lleva su punto con él y le da
    identidad nueva.
  - Se rechaza, con un aviso, un clic dentro de un muro, en una estancia abierta o en una
    estancia que ya es otro recinto. `ARQVALIDAR` avisa de recintos abiertos, duplicados o
    desactualizados.
  - Exportación: `IfcSpace` con `Qto_SpaceBaseQuantities` (Height, Gross/NetFloorArea,
    Gross/NetPerimeter, Gross/NetVolume), `Pset_SpaceCommon` y `ARQ_Recinto`. En IngeTrazo van
    en la capa `ARQ-RECINTOS`, apagada y semitransparente.
  - **Muros exteriores automáticos:** `Pset_WallCommon.IsExternal` se calcula; es exterior el muro
    que tiene una cara en el contorno exterior del edificio.
  - Pendiente de las decisiones del usuario: criterio de superficie útil y altura (hoy, superficie
    libre entre caras y altura = altura de muro por defecto, modificable).
  - El exportador IFC actual de IngeTrazo contiene los `IfcSpace` en la planta en lugar de
    agregarlos (errores de reglas IFC4). Corrección preparada en
    `docs/propuestas_upstream/ingetrazo/0002-…`: con ella, el IFC de prueba da 0 errores.

## v1.8.0-dev (6-11-2026) — muros y tabiques: segundo repaso del programa de referencia

Repaso a fondo de manuales, ayuda y vídeos (fotograma a fotograma) centrado en muros y tabiques.

- **Tipos de muro con nombre** (`IfcWallType`): Tabique, Tabicón, Medio pie, Un pie, Pie y medio y
  Dos pies, editables por dibujo con `TIPOSMURO` (listar, `TIPOSMURO Nombre 0,12 [material]`,
  `TIPOSMURO -Nombre`). En `MURO`, `MUROPARALELO` y `DIVIDEMURO`, la opción **T** elige el tipo por
  número o por el principio del nombre.
- **Cambio automático de cara**: un muro que arranca en la cara de otro o en una esquina interior
  cambia solo de cara si la elegida invadiría el muro existente (F5 la sigue invirtiendo).
- **`MUROPARALELO`** de tres clics: línea base, lado de la paralela y lado del espesor (con
  distancia = medio espesor y el espesor hacia la línea, queda centrado en un eje). Tras un muro,
  un clic en vacío crea el siguiente paralelo a partir del recién hecho (encadenado). La distancia
  se cambia tecleándola en cualquier momento.
- **`ESTIRAMURO`** como «estirar/acortar»: hasta un punto libre (sobre la dirección del muro), una
  línea o la cara de otro muro (cara próxima = T; alejada = L, que recorta ese muro); también con
  la longitud tecleada.
- **`DIVIDEMURO`**: divide un tramo en N partes iguales (luces libres iguales) con muros
  perpendiculares hacia la izquierda del sentido indicado; longitud dada o hasta el muro de enfrente.
- **`BORRATRAMO`**: borra el tramo de muro entre dos cruces (o entre un cruce y el extremo) y
  rehace los encuentros; el tramo central parte el muro en dos.
- **`PARTEMURO` / `UNIRMURO`**: abre un vano partiendo el muro en dos (las carpinterías pasan al
  tramo que las contiene; un vano sobre una carpintería se rechaza) / une dos muros alineados del
  mismo espesor (el primero conserva su identidad y recibe las carpinterías del segundo).
- Corrección: al deshacer el borrado de un muro, su grupo de selección se restaura en el orden
  correcto.
- Pruebas: `tests/test_wall_tools_2.py` (15 casos con Document/History reales).

## v1.8.1-dev (6-11-2026) — espesor total primero; tipos multicapa

Petición del usuario: los nombres tradicionales (tabique, tabicón, pies) ya no describen lo que
se construye; hacen falta muchos más tipos (Termoarcilla, placa de yeso laminado, multicapa) y
el dato principal es el **espesor total**.

- **`MURO`**: antes del primer punto, un número tecleado es el **espesor total**. Si un solo tipo
  del catálogo lo tiene, se aplica; si varios, se elige por número (Intro = muro genérico); si
  ninguno, muro genérico «Muro 0,33». Después del primer punto un número sigue siendo la
  longitud. `MUROPARALELO` y `DIVIDEMURO` siguen la misma regla con la opción E.
- **Tipos multicapa**: cada tipo es una lista de capas (espesor y material) desde la cara
  dibujada; el espesor total es su suma. El muro guarda sus capas, y la exportación las lleva en
  `material_layers` y en el Pset `ARQ_Capas` (el IFC `IfcMaterialLayerSet` queda pendiente de
  IngeTrazo). Se avisa si las capas no suman el espesor.
- **Catálogo por defecto** (editable por dibujo): PYL 78/48, 98/48, 100/70, 120/70, 120/90 y 140/90
  (designación espesor total / montante, Placo); Termoarcilla 14, 19, 24 y 29 (Hispalyt);
  tabique de LHD 7 guarnecido; una fachada multicapa de ejemplo. Se retiran los nombres
  tradicionales.
- **`TIPOSMURO`**: lista agrupada por espesor total; `TIPOSMURO 0,24` muestra las capas de los
  tipos de ese espesor; `TIPOSMURO Nombre = 0,015 Yeso + 0,07 LHD + 0,015 Yeso` crea un tipo
  multicapa; `TIPOSMURO importar ruta.csv` / `exportar ruta.csv` («Nombre;capas» o
  «Nombre;espesor;material»), para cargar catálogos completos de una vez.

## v1.9.0-dev (6-11-2026) — pilares embebidos y metálicos

- **`PILAR`** nuevo:
  - **Secciones** tecleadas con S: rectangular (`0,30x0,30`, `30x40` en cm), circular (`D0,35`) y
    **perfiles metálicos** IPE, IPN, HEA, HEB, UPN, **2 UPN en cajón** y **2 UPN empresillados**
    con su separación.
  - **9 puntos de enganche** (teclado numérico: 7 8 9 / 4 5 6 / 1 2 3), **G** gira 90°, **R** ángulo
    tecleado, **A** autorrotación según el muro o la línea bajo el cursor.
  - **P, a distancia de dos paramentos:** clic en dos caras (o líneas) y en la esquina donde va el
    pilar; sus lados quedan a d1 y d2 de ellas. Es el caso del pilar de fachada retranqueado 5 cm
    de las caras exteriores que corta la cara interior del muro.
  - **U, a distancia de un paramento** (pilares intermedios de fachada).
  - **C, recubrimiento.**
- **Tablas de perfiles** con sus fuentes en `profiles.py`. Los contornos son exactos, con alas
  inclinadas (IPN 14 %, UPN 8 % / 5 %) y radios de acuerdo, y reproducen el área de tabla con un
  desvío máximo del 0,8 % (IPE/HEA/HEB ≤ 0,41 %).
- **Modelo:** la huella del pilar (lo que corta el muro y rodea el recinto) incluye el recubrimiento
  o el cajeado del perfil; la sección real (hormigón o perfil) es el `IfcColumn`; la diferencia se
  exporta como `IfcCovering` («Recubrimiento» o «Interior del cajeado del perfil»). Muros, pilares,
  revestimientos y recintos siguen teselando la planta sin huecos ni solapes.
- El perfil se dibuja en planta dentro de su contorno y forma grupo de selección con el pilar;
  `UNIONESARQ` lo regenera. Un giro con `GIRA` de IngeCAD actualiza la rotación del pilar.
- Exportación: `ARQ_Perfil` (designación, área nominal, masa kg/m) y `NetWeight`.
- Corrección: el pilar rectangular ignoraba la rotación.
- **Recintos:** descuentan la parte del pilar que sobresale del muro (prueba con el pilar de
  esquina: 5 × 5 cm).
- Cadena completa probada: plano → `.arqbim` → IngeTrazo (8 elementos estancos) → IFC (0 errores
  con la corrección de `IfcSpace` propuesta).

## v1.10.0-dev (6-11-2026) — carpinterías en muros y tabiques

- **`CARPINTERIA`** (y `PUERTAARQ`, `VENTANAARQ`, `HUECOARQ`, que arrancan con ese tipo): un clic
  en la **cara del muro o tabique hacia la que abre** inserta la carpintería; el muro se reconoce
  por la línea pinchada, sin seleccionarlo antes. La orden sigue activa para la siguiente.
  - **Tipos:** puerta de 1 o 2 hojas (hoja principal y segunda), ventana de N hojas con alféizar,
    vierteaguas o ventanal, y hueco sin carpintería (vano).
  - **Colocación:** libre (el clic es la jamba de la bisagra; el segundo clic da el sentido a lo
    largo del muro y la cara a la que abre; Intro, hacia el lado más largo), **a distancia fija** de
    la esquina más próxima del paramento, **centrada** en el paramento pinchado, **centrada en el de
    la otra cara** y, en ventanas y huecos, **longitud máxima**. El paramento libre es el tramo de
    cara entre encuentros; si no cabe, se dice cuánto mide y no se crea nada.
  - **Cerco:** ancho de jamba (puerta 3 cm: el hueco es la hoja + 6 cm) y profundidad (0 =
    automática: 15 cm en puertas y 5 cm en ventanas, nunca más que el muro; en un tabique ocupa su
    espesor); enrasado con la cara a la que abre, centrado o con la otra cara.
  - **B** cambia la bisagra y **S** el sentido de la última; pinchar una carpintería existente
    **sustituye su modelo** conservando su identidad y su centro (y su ancho, si no se tecleó otro).
- **Planta:** el contorno del muro se interrumpe en el hueco y se dibujan las **mochetas**. Puertas:
  jambas del cerco, hoja y arco de giro; ventanas: marco, vidrio, divisiones de hojas y remate
  exterior. Todo se deriva del registro y lo regenera `UNIONESARQ`; el portador del registro va en
  la capa oculta de huecos y forma grupo de selección con su dibujo. Los recintos no se unen a
  través de las puertas.
- **Asociatividad:** mover el muro arrastra sus carpinterías; mover una carpintería cambia su
  posición en el muro; copiarla a otro muro la aloja en él con identidad nueva; borrar el muro
  borra sus carpinterías (deshacer las recupera). Registro de esquema 3; los de esquema 2 se
  actualizan solos al regenerar.
- **Exportación:** cada puerta o ventana es un `IfcDoor`/`IfcWindow` (con la identidad del
  registro, alto y ancho totales, `Pset_DoorCommon`/`Pset_WindowCommon.IsExternal` y hojas, hoja,
  cerco o antepecho y remate en `ARQ_IngeCAD`) que **rellena** el `IfcOpeningElement` de su muro.
  Propuesta a IngeTrazo `0003` para escribir `IfcRelFillsElement`: con ella, cadena completa
  (2 puertas, 1 ventana, 1 vano, 2 recintos) → IFC con 0 errores en IfcOpenShell (reglas EXPRESS).

## v1.10.1-dev (6-11-2026) — carpinterías y recintos: criterios del usuario

- **Ajuste del cerco** como en los modeladores BIM habituales: plano **interior** (hacia el que
  abre la puerta o la ventana), **medio** o **exterior**; las ventanas pasan a ir por defecto
  ajustadas al plano interior.
- **Hojas normalizadas:** `72`, `82`, `92` (y `62`) dan hojas de 725, 825, 925 (625) mm; un ancho
  mayor de 10 se lee en centímetros.
- **Tipo de apertura (T):** puerta abatible o corredera (1 o 2 hojas, dibujadas solapadas en la cara a
  la que abren, con la dirección de corrida); ventana abatible, corredera (hojas en dos carriles) o
  fija (una hoja). Se exporta en `ARQ_IngeCAD.Apertura`, junto con el `Ajuste`.
- **Punto de inserción (I):** lateral (jamba) o medio (centro del hueco) para la colocación a
  distancia fija.
- **RECINTO, F falso techo:** el recinto es el volumen de aire hasta el falso techo (altura libre
  bajo él); 0 vuelve a «hasta el forjado». Se exporta `FinishCeilingHeight` y `ARQ_Recinto.Techo`;
  la altura, el volumen y el sólido del `IfcSpace` usan esa altura.
- Cadena completa con puerta corredera, ventanas corredera y fija, vano y recintos con falso techo:
  IFC con 0 errores en IfcOpenShell (con las propuestas 0002 y 0003 a IngeTrazo).

## v1.10.2-dev (6-11-2026) — falsos techos y tipos IFC de carpintería

- **Falso techo:** un recinto con falso techo exporta también su `IfcCovering` (tipo
  `CEILING`, 15 mm por defecto) con el contorno del recinto, apoyado en su cara superior. La cara
  superior del espacio queda así coplanaria con la del elemento que lo cierra, como piden las
  herramientas de análisis térmico. Va a la capa `ARQ-TECHOS` en IngeTrazo.
- **Puertas y ventanas:** `PredefinedType` y `OperationType` (abatible a izquierda o derecha,
  corredera, doble hoja) o `PartitioningType` (1, 2 o 3 hojas) en el IFC. La propuesta `0004` a
  IngeTrazo escribe estos atributos enumerados; 0 errores en IfcOpenShell.
- **CARPINTERIA:** si el clic cae sobre otra entidad dibujada en la cara del muro (el contorno de un
  recinto, una cota), el muro se busca geométricamente.

## Registro de IngeCAD e IngeTrazo (6-11-2026)

- `docs/REGISTRO_UPSTREAM.md`: errores, inconsistencias y carencias de IngeCAD e IngeTrazo, con
  evidencia, estado, parche y rodeo en el plugin. Una prueba exige que todo parche propuesto figure
  en él. Nueva inconsistencia de IngeCAD reproducida: borrar una entidad de un grupo y deshacer
  tras guardar la deja fuera del grupo (C-02).

## v1.11.0-dev (6-11-2026) — superficie útil según el Decreto 10/2019 de Extremadura

- **Superficie útil de cada recinto** según el art. 2.3 del decreto: la cerrada por la cara interior
  de los cerramientos, descontando tabiquería y puertas (el recinto se detiene en las caras de sus
  muros, así que el paso de una puerta no computa) y los elementos estructurales verticales,
  canalizaciones o conductos de más de 100 cm² de sección. Los de hasta 100 cm² **no se descuentan**.
  El suelo con altura libre menor de 1,50 m no computa.
- **RECINTO, T tipo:** interior o **exterior cubierto** (terraza, galería, balcón, tendedero,
  porche). Computa el 50 % si su fondo es de al menos 50 cm, y se exporta con `IsExternal`.
- **Superficie útil habitable:** recintos interiores con altura libre de al menos 2,50 m. Es un
  parámetro: la cifra exacta está en el anexo del decreto y debe comprobarse.
- La etiqueta del recinto muestra la superficie útil y, si difiere, la computable. El `IfcSpace`
  lleva en `ARQ_Recinto` la superficie útil, el coeficiente, la superficie computable, si es
  habitable y el criterio aplicado. Su geometría y `NetFloorArea` siguen siendo las reales, entre
  caras, coplanarias con los elementos que lo limitan.
- **`SUPERFICIES`:** cuadro de superficies útiles de todos los recintos, con los totales interior,
  exterior computable, útil computable y habitable.
- Pendiente: descontar las escaleras interiores, cuando se modelen.
