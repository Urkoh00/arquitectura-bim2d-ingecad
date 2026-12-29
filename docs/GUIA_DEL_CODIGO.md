# Guía del código del plugin Arquitectura

### Vistas, fase 3: referencias de origen y edición de fuente con vista atómica

`geom.vistas._puntos` conserva la unión geométrica y todos los propietarios de
los tramos unidos. La forma de la línea no decide su fuente: un tramo compartido
requiere elección explícita. `vistas_origen` separa las identidades proyectadas
de las fuentes editables, usando relaciones declaradas y sin interpretar UUID.

`VistaArq._detalle` persiste esas referencias solo en geometría ortogonal. La
cámara de perspectiva mantiene su gesto propio. Títulos y guías conservan el
propietario de vista. La representación pasa a 5; Actualizar la reconstruye.

`vistas_modelo.ContextoDesdeVista` delega en el contexto público y envuelve su
execute: orden existente y actualización diferida de la vista en una transacción.
La proyección se calcula después de regenerar la fuente, y un fallo revierte
ambas. Guarda una lectura de las fuentes para rechazar una ficha que haya quedado
antigua. Tras editar selecciona representantes nuevos e inequívocos por identidad.

`arq_properties`, doble clic y `PropiedadesTexto` usan las fichas y validadores
existentes. El texto escoge propietarios por número y no llama al selector Qt.
`escalera_tools.campos_edicion` sirve también a las propiedades textuales de
escalera. La paleta reutiliza sus filas de planta; no hay otro cálculo de huecos.
Los agarres nativos de geometría proyectada se suprimen con la API pública, sin
cambiar el comportamiento de LINE/HATCH ajenos al plugin. Véanse
[alcance y pruebas](VISTAS_FASE3_v1.49.21.md).

### Vistas, fase 2: cámara, navegación y previsualización sin escritura

`perspectiva_edicion` define los campos y su interpretación para ficha, paleta
y texto. Reutiliza `perspectiva_modelo.resolver` y la cámara canónica. Sus
movimientos devuelven cambios de valores, nunca órdenes sobre el documento.
Las excepciones de entrada conservan la clave del campo para corregirlas por
texto. La edición guarda identidad, inserción y planta explícita.

`perspectiva_ficha` lee las caras una vez al abrir. El widget proyecta aristas
recortadas sobre esa copia; un temporizador agrupa gestos y evita recalcular
por cada evento de movimiento. No altera XDATA. Aplicar vuelve a validar la
fuente y regenera mediante `VistaArq`; Cancelar no ejecuta nada. La proyección
definitiva sigue eliminando líneas ocultas con el motor existente.

`vistas_guias` ofrece agarres de observador, objetivo y traslado conjunto.
`vistas_reactor` transforma sus puntos en WCS y conserva las alturas relativas
a la planta. No toma el tamaño del dibujo como una escala del edificio. Los
auxiliares no imprimibles no añaden agarres al seleccionar el grupo completo.
La representación pasa a 4. Véanse [alcance y pruebas](VISTAS_FASE2_v1.49.20.md).

### Vistas, fase 1: guía, colocación y definición comparten una transacción

`vistas_edicion` resuelve cada representación a una única ancla por identidad,
valida capas y datos y prepara `VistaArq`. Ficha, paleta y agarres usan esa misma
operación. Los campos ocultos del alzado por cara no se interpretan: pasar a
línea es una decisión explícita, no el efecto de editar una coordenada invisible.

`vistas_guias` calcula líneas y agarres desde la cámara canónica. La previsualización
solo toca el portador capturado por `SnapshotCommand`; el anfitrión lo restaura
antes de ejecutar `CambioAgarreVista`. No cambia metadatos durante el arrastre.
`vistas_propiedades` utiliza `Row` público y vuelve a seleccionar el portador
regenerado. No accede a proveedores ni a fábricas privadas del anfitrión.

`vistas_reactor` sigue transformaciones nativas de la guía libre en el mismo
historial. Lee vértices en WCS porque un espejo puede invertir la extrusión OCS.
Las guías por cara se conservan si una transformación rompería su vínculo.
La captura de entidades de guía se agrupa en una pasada; no se reconstruye el
contrato durante el movimiento del ratón. Borrar la vista retira sus guías.

La representación pasa a 3. `ARQVISTA_<id>` contiene ancla y dibujo, mientras
`ARQGUIA_<id>` contiene marcas y guías de planta. `VistaArq` conserva exactamente
la composición y existencia anteriores de ambos grupos para Deshacer y fallos.
La capa auxiliar no se imprime; las marcas sí. Los datos del modelo no cambian.
Véanse [alcance y pruebas](VISTAS_FASE1_v1.49.19.md).

### Usabilidad, mejora 3: presencia, formato y geometría compartida

`validacion_fuentes` consulta los obligatorios de `esquemas_modelo`: no completa
registros ni sustituye los validadores físicos. Comprueba presencia, nulos,
representación de puntos y medidas finitas antes de construir controles o
interpretar una plantilla. La paleta ofrece un aviso de lectura; el doble clic
consume el evento sin abrir una ficha incompleta. Edición textual, operación
común, editor de mobiliario y Crear similar comparten esa guarda. `integrity`
la usa al auditar fuentes e incluye mobiliario; `quality` localiza además las
vistas incompletas sin convertirlas en elementos físicos del contrato.

`manillas` define una L por su eje de 0,12 y 0,05 m y dos cajas de material sin
solape. `box` conserva solo la envolvente para las proyecciones frontales y las
alturas existentes; `boxes` y `axis` derivan el material y su trazo en planta.
`exchange` une las celdas y suma su volumen real, sin llenar el rincón de la L.
El conjunto sigue siendo una sola IfcDoor/IfcWindow, con piezas de material.
La hoja curva sitúa el herraje rígido en una tangente y obtiene la sección desde
sus caras finales, para no dibujar aristas internas entre las dos cajas.
Traslaciones de frentes de armario conservan también cajas y ejes. El módulo
puro viaja mediante `bundle_roundtrip`; no importa IngeCAD en IngeTrazo.

MEMORIACARP pasa a representación 5: una memoria con 4 se diagnostica obsoleta
y Actualizar mantiene su identidad e inserción. Las vistas comparan las caras
del contrato en su huella existente, por lo que reconocen el cambio geométrico.
Véanse [alcance, pruebas y límites](USABILIDAD_ETAPA3.md).

### Usabilidad, etapa 2: una definición y dos intenciones explícitas

`paleta_arq` aporta únicamente filas públicas `Row` mediante
`PluginSpec.properties_sections`. Resuelve contornos a propietarios y usa
`cambio_propiedades`, `normalizar_muro`, `opening_change` y los validadores
existentes. `validar_conjunto` comprueba además las posiciones finales de todas
las carpinterías preparadas, antes de ejecutar la transacción; no basta con
validar cada una frente al estado anterior de sus vecinas. Los cambios de
longitud/centro se ofrecen solo a un muro recto para no sobrescribir encuentros
con órdenes independientes preparadas sobre el mismo estado previo.

`muebles_edicion` comparte `muebles_catalogo.validar` con la ficha y las variantes
textuales; `muebles.nombre_bloque` y `dibujar_bloque` sirven a creación y edición.
Mantiene INSERT, manejador e identidad BIM, toma las transformaciones nativas
a través de `frame.reconcile` y normaliza la escala del INSERT para no aplicarla
dos veces. El comando conserva atributos presentes/ausentes y testigo de marco
para Deshacer, respeta bloques compartidos y retira solo sus recursos nuevos
sin uso. Cambiar de planta conserva el montaje. No se toca el objeto original
antes de ejecutar. La ficha de edición no genera miniaturas del catálogo.

`double_click.on_double_click` siempre delega en la edición de la fuente.
`crear_similar.CrearSimilarTool` usa `PluginContext` público y la activación
síncrona de la herramienta original. La definición temporal se consume una vez
y se limpia también si el anfitrión rechaza el arranque. No guarda contextos ni
modelos entre documentos. La nueva identidad se crea por el camino normal de
inserción. La prueba nativa usa controles reales del panel y eventos de ratón;
los accesos a widgets del anfitrión se limitan a ese recorrido de prueba.
Véanse [alcance y pruebas](USABILIDAD_ETAPA2.md).

### Auditoría 78, fase 4: código auxiliar compartido

`arquitectura_bim._paquete_auxiliares` crea una identidad privada por carpeta
resuelta. No ejecuta su `__init__` ni guarda aplicaciones o escenas. La carga
usa `importlib.import_module`: Python registra los submódulos, serializa su
inicialización y retira una carga fallida. Edición, sincronización y revisión
reutilizan ese código. Cada `setup(app)` conserva sus widgets y observadores
por ventana; no se cachean modelos, propuestas, capas ni resultados de cálculo.
La actualización de archivos se aplica al reiniciar IngeTrazo. Véanse
[alcance, medidas y pruebas](AUDITORIA78_FASE4.md).

### Auditoría 78, fase 3: fuentes válidas antes de derivar

`bano_distribucion._pilar_resuelto` resuelve primero los vínculos a niveles y
valida después los campos requeridos, las cotas y la sección; informa identidad
BIM y entidad sin sustituir una altura ausente por cero. La propuesta solo lee.
`memoria_carpinteria._altura_manillas` valida las cajas producidas por el mismo
motor de carpintería y añade contexto al error antes de preparar marcas o plano.
No se guardan tipos incompletos. Huecos y fijas conservan su ausencia de manilla.
Véanse [alcance y pruebas](AUDITORIA78_FASE3.md) y el índice de APIs y documentos.

### Auditoría 78, fase 2: recuperación y valores de creación

`CubCsvTool` reutiliza `ErrorValidacionCampo(path)` y la escritura atómica: solo
los errores recuperables de archivo vuelven al campo. Los de fuente se registran
y terminan. `PluvialCubiertaTool` prepara el punto sobre una copia y distingue
el reintento de datos del fallo de restauración; conserva la transacción común.
`parameters_arq` toma los valores iniciales de ventana de `openings.DEFAULTS`.
Herramienta, ficha Qt y variante textual leen `load_defaults` al crear o cambiar
de familia; los catálogos y las ediciones explícitas conservan sus medidas.
Véanse [alcance y pruebas](AUDITORIA78_FASE2.md).

### Auditoría 78, fase 1: un único diario de capas derivadas

`wall_network._new_details` garantiza cada capa al generar sus contornos mediante
`_asegurar_capa_contorno`, igual que los contornos de muros. Se elimina la lista
paralela que solo preparaba el aislamiento. Las órdenes públicas de capas permiten
retirar y reincorporar el mismo objeto con sus propiedades y manejador, sin
apropiarse de capas preexistentes. El perfil no cambia el modelo y no se crean
capas sin dibujo. Véase [alcance y pruebas](AUDITORIA78_FASE1.md).

### Usabilidad, etapa 1: agarres y paleta públicos

`muros_agarres` despacha los agarres de los muros rectos y conserva `GridGrips`.
`sync.build_wall_groups` señala un portador visible porque IngeCAD no indexa el
eje de una capa apagada. El portador solo presta su selección: al confirmar se
edita el eje propietario con `reshape_wall`, se conservan las esquinas de los
muros rectos de su planta y se regeneran los dependientes en una transacción.
La previsualización es el segmento de referencia del portador; no modifica
los datos ni las superficies. Esc utiliza la instantánea del anfitrión.

`paleta_arq` resuelve y deduplica propietarios, ofrece las filas públicas `Row`
y prepara toda la selección antes de ejecutar. Comparte `cambio_propiedades`
con las fichas y `comandos_extremos` con los agarres. No mantiene otro modelo
ni sustituye métodos del anfitrión. Los espesores definidos por capas y las
alturas derivadas aparecen en lectura, sin convertir el modo de los elementos.
Los encuentros en T y el control de curvas se amplían en la etapa siguiente.

`EditArchitecturalCommand.undo` conserva también la ausencia del atributo DXF
`invisible`; añadir un cero equivalente visualmente invalidaba la huella exacta.
Véase `docs/USABILIDAD_ETAPA1.md` para el alcance y las pruebas.

### Auditoría 72, fase 6: lecturas locales y responsabilidades

Las propuestas comparten su lectura de entidades con los barridos. La lista
vive solo durante esa llamada. La regeneración agrupa los detalles sin guardar
un índice entre órdenes. `geom.vistas._Proyeccion` reutiliza coordenadas por
llamada y descarta conservadoramente sólidos fuera de los semiespacios; el
motor exacto y la rejilla de ocultaciones siguen decidiendo la geometría.
No se invalida una caché persistente porque no se añade ninguna.

`configuracion_ficha` lee controles y valida una copia mediante el validador
existente. `parameters_arq` conserva validación y persistencia. `vistas_huella`
serializa la entrada ya seleccionada por `vistas_estado`; no calcula geometría
ni importa Qt. El esquema y los bytes canónicos se conservan.

`scripts/medir_fase6.py` reutiliza DXF sintéticos y registra contadores,
medianas y huellas de las cuatro salidas. Las pruebas no dependen de segundos.
Véanse [medidas y límites](AUDITORIA72_FASE6.md).

### Auditoría 72, fase 4: entrada y transacciones

`tabulador` respeta el booleano de consumo antes de borrar texto o emitir cambios.
`wall_network` conserva en el comando las capas de contorno recién creadas y las
restaura con las órdenes públicas de capas, sin apropiarse de las preexistentes.
Las herramientas de cubierta y pluviales usan `incidencias_ejecucion` para datos
rechazados; el resumen se prepara antes de aplicar el cambio. `PreguntasTexto`
conserva las respuestas cuando una pendiente necesita corregirse.

En IngeTrazo, `_arq_edit` trata frente y cuerpo como una familia pendiente y
resuelve la exportación con `estado_editable`. El menú de importación informa
una vez y registra la traza, sin cambiar la apertura programática.
Las fichas y validadores existentes siguen siendo la única lógica de edición.
Véase [alcance, pruebas y límites](AUDITORIA72_FASE4.md).

### Auditoría 72, fase 5: inventario y representación

`scripts/inventario_ordenes.py` carga la especificación real para cada perfil,
restaura el entorno y genera el bloque de referencia del manual y su JSON.
No mantiene una segunda mesa de órdenes. `--comprobar` permite contrastarlos
sin escribir. Las pruebas verifican también alias, menús y barras.

`muebles_miniaturas` muestra un aviso cuando la proyección no ofrece una
extensión representable. No cambia ni inventa la geometría del componente;
las miniaturas válidas conservan sus píxeles. La leyenda sigue usando la misma
herramienta al ejecutarla desde la barra. Referencias y alcance en
[AUDITORIA72_FASE5.md](AUDITORIA72_FASE5.md) y
[REFERENCIAS_API_AUDITORIA.md](REFERENCIAS_API_AUDITORIA.md).


### R52: baño accesible y equipos juveniles

`muebles_r52_tipos` y `muebles_juveniles` registran opciones y clasificación;
`muebles_accesibles`, `muebles_informatica`, `muebles_deporte` y `muebles_cultura`
definen piezas propias sobre el catálogo existente. `muebles_fisicos` ensambla
prismas, tubos y anillos con los motores de sólidos, pluviales y celdas que ya
usa el plugin. No copia un motor geométrico ni incorpora bibliotecas de modelos.
Las juntas separan material; las uniones prismáticas usan `desde_piezas`.
La escala de detalle transforma caras y volumen; las vistas consumen lo mismo.

`accesibilidad_bano` reúne criterios contrastados y avisos, sin certificar un
edificio. `bano_distribucion` planifica sin mutar y usa la transacción existente
del amueblado. El círculo de giro se comprueba analíticamente. Las reservas
pertenecen al INSERT del aparato: no hay reactor asociativo nuevo ni otro modelo.
Las clases específicas son intención IFC; el contrato conserva el proxy explícito.
La altura física se mide en local y no se confunde con la cota de montaje.
Fichas, texto y catálogo comparten validación. Véanse [manual y alcance](r52/MANUAL_R52.md)
y [fuentes oficiales](r52/NORMATIVA_Y_ALCANCE.md).


### R51: siete piezas con detalle físico ligero

`muebles_detalle3d.py` solo define los siete tipos del encargo R51. Sus perfiles
alimentan la planta; `muebles_modelo` obtiene sus sólidos con la frontera afín
existente y después transforma las caras. Las demás piezas conservan el camino
anterior, comprobado contra la instantánea de v1.48.51. No se copia otro motor.

`cotas_superiores` contiene las alturas del techo en los vértices del plato:
es un descriptor interno generado, no un dato guardado o un campo del contrato.
`muebles_catalogo.geometria` lo escala junto a las otras medidas. Las celdas de
estos siete diseños no solapan sus interiores. Las partes y el volumen se
integran en local, sin redondear vértices ni deducir una identidad por coordenadas.
Planta, miniatura, alzado y sección comparten esa definición.

Las pruebas R51 conservan clases, anclajes y el resto de la biblioteca. Atlas,
recorridos de ventana, límites e incidencia previa de simetría se documentan en
[r51/INFORME_R51.md](r51/INFORME_R51.md). No se cambia el modelo por perfil.

### R50: modelador verificado y comparación de cantidades

La CI y `VERSION_ENSAYADA` identifican IngeTrazo 0.6.4.2. `CADENA_ACTUAL`
conserva el umbral de las capacidades anteriores. No se ejecutan instalaciones
antiguas ni se añade una tabla de compatibilidad.

En la extensión, `_arq_metrado.py` lee los objetos una vez y llama al metrado
nativo. Vincula por GlobalId y referencia de origen, sin buscar por coordenadas.
Una unidad desconocida o una medida ausente se informa: no es cero y no se
sustituye por otra cantidad con un nombre parecido. La tolerancia se muestra.
El CSV incluye también las incidencias y conserva el archivo anterior si falla.

`_arq_revision.py` presenta esos datos y selecciona mediante la API nativa.
`_arq_presentacion.py` delega USDZ en el escritor oficial; no cambia la escena
ni reconstruye un modelo alternativo. Su guarda de ocultos anidados responde
al caso real documentado de 0.6.4.2. No se modifican los anfitriones.

`perfiles.py` viaja como copia literal para consultar `incluye` en la extensión.
Los perfiles deciden la oferta, nunca los datos. Ningún módulo compartido importa
IngeCAD al cargarse. Los auxiliares nuevos deben viajar junto a la extensión.

Base, manual, incidencias y pruebas en [R50](r50/INFORME_R50.md). R49 es una
propuesta independiente sobre la misma base y no se reaplica aquí.

### R48B: eje necesario para las capas

La extensión solo entrega capas aceptadas por object_issues y con eje recto
válido. No se infiere un marco para una pared curva. El ensayo opcional de
cadena usa ARQ_R48B_INGETRAZO_PROPUESTA para cargar una copia aislada en un
subproceso; el anfitrión publicado queda intacto. verificar_capas_r48b.py
contrasta el IFC real con las caras y cantidades de la misma definición.
La propuesta 0005 y sus límites se explican en R48B_CAPAS_IFC_PROPUESTA.md.


### R48: versión y capacidades del escritor IFC

`version_ingetrazo.py` es puro y se copia al paquete compartido. El editor lee
el literal del archivo de versión opcional mediante AST; la extensión consulta
su propio proceso. No se importa el núcleo del modelador desde IngeCAD.
`bim_export.aviso_ifc` selecciona el aviso sin alterar el contrato exportado.

`arquitectura_bim._preparar_capas_muro` compone el descriptor local y conserva
el orden y los materiales. `_problemas_capas_muro` comprueba forma y clase:
en 0.6.4.1 el validador final rechaza IfcWall. Los datos se conservan en IGZ
y no se envía un bloque que impida exportar el modelo entero. No se cambian
las reglas ni la colocación del anfitrión. Véanse los límites del referencial,
el caso mínimo y la cadena real en [R48](R48_CADENA_INGETRAZO_0641.md).

La CI actual usa IngeTrazo 0.6.4.2 e IngeCAD 0.8.0 (actualización R50). Los escenarios de versiones
anteriores son valores simulados del aviso y de la guarda, no ensayos de
instalaciones antiguas ni una nueva capa general de compatibilidad.

### R46: biblioteca de amueblado 2D

`muebles_catalogo.py` es la fuente pura de tipos, dimensiones, clases y trazos
locales. `muebles.py` crea una referencia INSERT con identidad y su definición
nativa, mediante AddEntityCommand y SafeArchitecturalCommand. El bloque se retira
al deshacer si no está en uso; una creación parcial usa el respaldo común. No se
sustituye ninguna fábrica interna del anfitrión. No se crean sólidos ni se cambia
el contrato de exportación. Uso y reservas en [AMUEBLADO_2D_R46.md](AMUEBLADO_2D_R46.md).

`muebles_tools.py` comparte validación, vista previa e inserción entre BLOQUE y
-BLOQUE. `muebles_ficha.py` solo ofrece parámetros y representa los mismos trazos.
La edición usa el reactor, sync y frame existentes; el nuevo portador INSERT
aporta su huella de transformación. No hay otro editor ni reactor paralelo.
La copia tiene su propio UUID, y los diarios existentes conservan ese UUID al
rehacer. El nivel usa el catálogo y las capas nativas; `space_id` es una referencia
informativa del mueble, no convierte su capa en la del recinto ni lo bloquea.

El número inicial de sillas y módulos depende del largo elegido en el catálogo.
Se conserva en la definición cuando se escala el bloque con una orden CAD, para
que los parámetros sigan reconstruyendo sus trazos exactos. La asociación a un
recinto exige la pieza completa, no el primer trazo. No se usan coordenadas ni
redondeos como identidad; no se añaden dependencias ni código ajeno.

Los símbolos usan polilíneas con presupuesto de vértices, sin splines ni
sombreados. Los detalles ovalados tienen 16 vértices. Las referencias comparten
definición por SHA-256 de sus trazos exactos: el hash identifica ese recurso,
no la pieza. Sus UUID siguen siendo independientes. El aspa roja es solo un
marcador de la imagen de elección, de tamaño fijo en pantalla; no entra en DXF.

### R41: frente en partición y maletero

`cabinets.ajustar_frente` comparte la colocación y la regeneración. Reutiliza
`openings.free_span`, `frente_en_tramo` y `hojas_en_tabique` sin reescribirlos.
El ancho y las hojas se derivan; el tamaño objetivo, el tope y la posición
relativa designada conservan la intención. El modo nuevo corta todo el espesor.

`piezas_con_maletero` usa el generador original para ambas filas y añade el
travesaño. Vista previa, memoria y modelo consumen las mismas piezas. La
definición distingue maletero y división; la representación de memoria es v4.
`aplicar_tabla` comparte la edición entre tabla y selección, con una transacción.

`red_recintos` modifica una copia de las huellas para detectar la comunicación
del dormitorio; no altera las franjas usadas por los sólidos. La regeneración
aplica los huecos antes de recalcular recintos. El cuerpo conserva su tratamiento
en los dos criterios de superficie útil. La compatibilidad conserva Adosado y
Nicho, sin migraciones ni conversión automática de modo.

Uso, pruebas, criterio de coronación y propuesta sobre el cuerpo redundante en
[ARMARIOS_R41.md](ARMARIOS_R41.md). Los auxiliares y modelos de prueba son sintéticos.

### R34b: bordes de patio y paredes SHS/RHS

`cubiertas_estructura.descriptores` obtiene los brochales de las aristas
identificadas del patio en la solución completa, también cuando el hueco queda
en los contornos recortados de los paños. Mantiene las referencias de R34 y
declara los enlaces de montaje por referencias semánticas, no por un cruce.
`estructura_enlaces.py` transporta las reacciones en orden topológico y detecta
enlaces no resueltos o cíclicos. Se copia literalmente a la extensión.

`estructura_secciones.anillos` conserva exterior y huecos para la extrusión;
área, perímetro, tapas y volumen usan ambos. SHS/RHS emplean el criterio de
modelado r_ext=2t, r_int=t y las propiedades nominales de R37. La selección
admisible por familia queda en la fuente de verificación y se comparte entre
ficha y texto. «Todas» conserva el criterio anterior sin cambiar el material.

Uso, criterio de radios y alcance en [RESERVAS_R34B.md](RESERVAS_R34B.md).
Pruebas: `test_r34b_reservas.py`, `ventana_reservas_r34b.py` y
`ventana_reservas_3d_r34b.py`. No se amplían los estados límite de R37.

### R40: aceptación de Planos 2D

`tests/test_r40_aceptacion_planos2d.py` obtiene el inventario desde el perfil,
menús, barras y alias. Los auxiliares `aceptacion_planos2d.py` y
`recorridos_planos2d.py` aportan datos sintéticos y comparan el estado; usan
las herramientas, transacciones e invariantes originales. No duplican el
motor geométrico. Cada orden de dibujo o edición debe ocupar una sola marca
y restaurar geometría, datos, capas y grupos al deshacer y rehacer.

La carga aislada usa solo el paquete publicado y las fuentes del anfitrión.
`scripts/aceptar_planos2d.py` distingue el ensayo exploratorio de Windows.
Alcance, resultados, cinco regresiones y límites de la comprobación se
documentan en [ACEPTACION_PLANOS2D_R40.md](ACEPTACION_PLANOS2D_R40.md).

### R37: catálogo, modelo biapoyado y asignación de perfiles

El estado actual, los apoyos del esquema par-hilera y los límites de este tramo
se explican en [ESTRUCTURA_MODELO_R37.md](ESTRUCTURA_MODELO_R37.md).
`estructura_modelo.py` consume R34 sin duplicar barras ni guardar resultados.
`estructura_apoyos.py` consulta el material de muros/pilares en los extremos;
`estructura_secciones.py` comparte contorno, cantidades y propiedades resistentes.
`estructura_tools.py` usa los mismos campos y acciones para ambas interfaces.
La consulta no modifica el modelo. Aplicar una propuesta sí regenera la cubierta,
en su transacción existente, conservando sus referencias y un único Deshacer.

`estructura_catalogo.py` reúne las 29 filas del encargo y reutiliza las
dimensiones de IPE/HEB/UPN de `profiles.py`. Los registros de consulta no se
comparten por referencia. Un rectángulo a medida conserva sus dimensiones
y clase resistente; su etiqueta no sustituye una identidad de tipo.

`estructura_calculo.py` aplica flexión simple y flecha instantánea bajo las
hipótesis expresas de R37. Comprueba entradas finitas y nunca asigna una
densidad o apoyo por defecto. La búsqueda de candidatos mantiene el material
y recalcula su peso propio. Solo usa `math` y módulos propios del plugin.
El motor numérico no cambia el modelo. La orden conecta cuadro/CSV y asignación
transaccional. El criterio del director fija los apoyos por defecto; el patio
B0-04 deja documentada una carencia de brochales de R34 y se diagnostica como
`SIN DATOS`, sin inventar barras. Los módulos puros se incluyen también en la
copia compartida con la extensión, mediante `scripts/bundle_roundtrip.py`.

Alcance, unidades, fuentes normativas y decisiones pendientes se explican en
[ESTRUCTURA_VERIFICACION_R37.md](ESTRUCTURA_VERIFICACION_R37.md).
Pruebas: `test_r37_catalogo.py`, `test_r37_calculo.py`, `test_r37_modelo.py`,
`test_r37_apoyos.py`, `test_r37_ordenes.py` y `ventana_verificacion_r37.py`.

### R32: obsolescencia de secciones y alzados

`vistas_estado.py` obtiene el alcance desde las caras efectivas del contrato y
los semiespacios de la misma cámara que dibuja la vista. Conserva los IDs y una
huella SHA-256 del JSON canónico de registros, caras, cámara y niveles afectados,
sin redondear ni admitir números no finitos. Se incluyen objetos ocultos y se
repite la selección para detectar altas, bajas y entradas en el alcance.

La obsolescencia se consulta, no se persiste como una segunda verdad. ARQVALIDAR
comparte el modelo entre vistas. Deshacer del modelo recupera por sí mismo el
estado. `vistas_arq.actualizar` conserva su regeneración y transacción; admite
solo las obsoletas o los IDs designados. `vistas_ficha` comparte diagnóstico y
acción entre PROPIEDADESARQ y su variante de texto. Los detalles y las marcas
resuelven la vista original por view_id, también al hacer doble clic.

No se añade un reactor costoso en cada orden ni una marca visual impuesta.
Uso, alcance conservador y propuesta opcional en [VISTAS_DERIVADAS_R32.md](VISTAS_DERIVADAS_R32.md).
Pruebas: test_r32_vistas_estado.py y test_r32_vistas_fichas.py.

### R30: solución única de cubierta y procedencia del frente

`geom/esqueleto_cubierta.py` adapta el frente ponderado y el recorrido de trazas
de «Tejados y tejas», de Pesi: `PESI3D/ingetrazo-roof-tiles`, `roof_tile_tool.py`
v1.3, árbol `324fd60ff00039b8069479dd5154e923fa63fb21`, blob
`8eba7e28983b8bd61f62bfbad0e596b4ffc65bd6`. Se conserva el copyright
**(C) 2026 Pesi (pesi3d.de)** y **GPL-3.0-or-later**, incluido «o posterior».
Se leyó el frente completo; no se copian la interfaz, las tejas ni sus utilidades.
ArchXQ confirma la procedencia, pero esta adaptación parte directamente del origen.

El original perturba los vértices para separar eventos simultáneos. Se elimina
esa perturbación: las pruebas B0 exigen el dominio y sus cotas reales. El frente
sin perturbación resuelve los casos 01, 02, 03, 05 y 07. Los anillos interiores
horarios se rechazan en el original: no se confunde admitir varios polígonos
independientes con resolver patios. R53 P02 amplía esta adaptación: el 04
automático conserva el patio abierto; el 06 automático reproduce su referencia
analítica mediante nodos iniciales por lado. El 08-T/2 continúa rechazándose.
En 08-2T se unen los tramos colineales solo dentro del frente; la fuente conserva
sus dos lados e identificadores, que el paño referencia juntos.

`cubiertas.py` conserva la fuente `arq.cubierta/v1`, calcula su huella canónica
SHA-256 y valida cobertura, solapes, incidencias y planos antes de aceptar una
solución. Los paños conservan UUID por referencias de lado que sobreviven, nunca por posición o coordenadas. La identidad de una arista de trabajo no se
guarda como identidad BIM. La solución alimenta planta, sólidos y mediciones.

Se añaden al esquema dos propiedades opcionales: `ifc_class=IfcRoof` y
`manual_facets`, los paños prescritos del modo manual. Estos últimos pertenecen
a la fuente, por lo que editar un plano invalida la huella; `solution` sigue
siendo resultado. No se abre otro almacén ni se excluyen parámetros manuales
de la invalidación. El paso a manual debe pedirse expresamente.

`geom/dominio_cubierta.py` valida contornos y los recorta sin repararlos.
`geom/solido_afin.py` deriva una frontera cerrada de celdas entre planos afines:
resta tapas interiores, separa intervalos laterales y nodifica sus encuentros
por distancia. Soporta espesor vertical o normal, sin confundir el volumen de
material con la integral de altura bajo el plano. Las pruebas comprueban ambas
medidas, la estanqueidad y coordenadas alejadas. Estos módulos no importan los
anfitriones ni añaden dependencias; Shapely y jsonschema solo son oráculos B0.
Las mejoras del núcleo se prepararán para revisión de sus autores en un paquete
aparte; esta entrega no autoriza enviarlas ni mantener una derivación sin avisar.

La integración y su uso se explican en [CUBIERTAS_R30.md](CUBIERTAS_R30.md).
`cubiertas_cad.ActualizarCubiertas` forma parte del mismo diario de regeneración
que los muros. Resuelve las identidades de copias, escribe XDATA, dibuja únicamente
las incidencias derivadas y actualiza alturas de los muros dependientes. La
geometría del contrato recorta cada banda del muro por los planos inferiores,
incluidos huecos y nichos. No se aproxima el intradós por una altura fija.

`cubiertas_ficha` comparte campos y normalizadores con `cubiertas_tools`, también
en `-CUBIERTAARQ`. Los campos numéricos de cubierta pueden usar
`Campo.decimales=None` para no cuantizar las medidas al introducirlas por texto;
los campos anteriores conservan su precisión predeterminada. La ficha preserva
el valor original si el control solo lo ha abreviado para mostrarlo. Nada de
esto decide identidad por redondeo. Las propiedades manuales ocultas se conservan.

Los paños triangulados del sólido no añaden limas a la representación 3D: la
extensión marca como ocultas solo las costuras coplanares, decididas con las
coordenadas dobles del contrato y la tolerancia común. No cambia las caras ni
las cantidades. Las capturas se toman en las ventanas nativas de ambos programas.

`test_r30_edificio_completo.py` detecta una pérdida de extremos por ulps que no
aparecía en el muro aislado. La nodificación registra explícitamente el inicio
de cada arista antes de buscar puntos interiores. El control con la función
anterior falla en seis de siete edificios; la nueva pasa el validador completo.
`test_r30_cubiertas_cad.py` incluye también el rechazo con rollback de una edición
propia inválida y la recuperación por Deshacer de BORRA nativo: History 0.8.0 no
revierte la orden CAD si falla el reactor, por lo que ese último caso avisa al
usuario. La posible API transaccional queda como identificador pendiente, sin
modificar el anfitrión ni comunicarla.

### R29-E: recubrimiento hacia el interior

La capa `ARQ-AISLAMIENTOS` se crea únicamente si el resultado contiene una
capa aislante real. La regeneración incluye `NewLayerCommand`, público de
IngeCAD, en su propio Deshacer y revierte su creación si falla el dibujo.
No se elimina una capa que ya existiera. No se consulta el perfil para crear
o borrar geometría: un modelo térmico abierto en Planos 2D conserva su capa.
Pruebas: `test_r29_e_cierre_capas.py`.

Cada franja del pilar conserva los lados exteriores de sus muros de contacto
en `cover_sides`. La anulación explícita del muro prevalece sobre el contorno
geométrico; los patios declarados también son exteriores. No depende del perfil.
Antes de resolver encuentros, `geom.bands` recorta la huella del recubrimiento
por la cara interior y conserva completo el núcleo estructural. Las curvas
usan las mismas cuerdas del muro. Se descartan bandas separadas del núcleo por
el propio muro. Así planta, recintos, sólidos y cantidades comparten la huella.

Una fachada abierta sin lado decidido no recibe un forro exterior supuesto:
se conserva el núcleo y se avisa «interior indeterminado» también en Planos 2D.
La partición interior sigue recubriéndose hacia ambos recintos. Las cantidades
de área comprueban que la cara expuesta pertenezca al material, para no medir
la cara desnuda del núcleo como si fuera revestimiento.
Pruebas: `test_r29_e_cierre_interior.py`, incluidas referencias de cara,
sentidos de dibujo, patio, curva, cantidades analíticas y Deshacer/Rehacer.

### R29-E: controles del recubrimiento y catálogo del dibujo

Las fichas y preguntas consultan `perfiles.incluye(perfil_activo(), TERMICO)`
para ofrecer aislamiento y clasificación constructiva. En Planos 2D solo se
ofrece la partición. Leer la ficha conserva los datos ocultos y la auditoría
omite sus avisos térmicos. La resolución geométrica y el contrato no consultan
el perfil: cambiarlo no modifica el modelo. `test_r29_e_perfiles.py` comprueba
campos, creación del tabique e igualdad completa del contrato entre perfiles.

`recubrimientos_pilar.aplicar_tipo` comparte la selección de partición entre
la ficha de PILAR y sus preguntas por texto. El registro conserva por separado
la partición, su material y el modo, espesor y material del aislamiento.
Los valores iniciales de los pilares nuevos incluyen una partición de 7 cm;
un `cover` numérico existente conserva su espesor, también si es cero.

`materiales_constructivos.py` valida las clases explícitas del catálogo
guardado en PARAMETROSARQ, pestaña Materiales constructivos. Su variante de
texto pregunta las mismas clases de los materiales de TIPOSMURO. La clase
ausente queda sin resolver: no se deduce por el nombre ni por conductividad.
La integración geométrica se prueba por separado de estos controles.
Pruebas: `test_r29_e_pilar_configuracion.py` y paridad de fichas R27.

`resolver_franjas` separa las cotas de contacto de los muros: un pilar no
extiende a toda su altura el aislamiento encontrado en una sola planta.
`exchange.read_model` calcula una copia sin escribir el dibujo; las franjas
se usan en `geom.bands` para los mismos encuentros, recintos y sólidos.
Solo la regeneración transaccional guarda los resultados y el portador.
`RegenerateContoursCommand` conserva puntos, registro, marco e invisibilidad
anteriores para Deshacer/Rehacer, incluidos cambios de tipo y clasificación.

El portador completo de un pilar con partición se oculta; sus detalles
agrupados muestran núcleo y caras libres de cada capa en ARQ-PARTICIONES y
ARQ-AISLAMIENTOS. Así no se dibuja un anillo que invada los muros. Las capas
se exportan como IfcCovering CLADDING/INSULATION con host, franjas, material,
área expuesta y volumen. Si cambia el material entre alturas, cada material
aislante tiene una identidad derivada estable. Un espesor variable no se
reduce a una medida Width falsa. Las copias compartidas se generan desde
estas mismas fuentes, sin importar anfitriones al cargar sus módulos.
Pruebas analíticas, recintos, falta de clasificación, escala nativa y un
solo Deshacer: `test_r29_e_pilar_geometria.py`. Las limitaciones del escritor
IFC se comprueban en la cadena oficial y se documentan por separado.

### Cobertura de las copias cargadas por IngeCAD

Las pruebas de integración cargan una copia temporal del plugin, como el
cargador real. Medir solo el directorio original excluye esas ejecuciones.
`.coveragerc` incluye las copias y las fuentes compartidas generadas y las
asocia con su fichero original al combinar los datos. El `__init__.py`
generado de `arq_shared` se excluye porque no es copia del del plugin.

Se usa `pytest --cov --cov-config=.coveragerc`; `--cov=arquitectura` vuelve a
limitar la medición al directorio y no sirve para este cargador. La prueba
`test_cobertura_copias.py` ejecuta la soldadura desde una copia y comprueba
que sus líneas se atribuyen a `arquitectura_ingecad/geom/soldadura.py`.

### Depuración D1: avisos nuevos y cierres de bucles

`tests/test_depuracion_estatica.py` ejecuta las reglas F, B023, B006, B008 y
E722 de Ruff. Compara cada aviso, con su multiplicidad, con el registro
`tests/ruff_admitido.json`; no se ignoran reglas ni ficheros enteros. Cambiar
la versión fijada de Ruff exige repetir el triaje. Las importaciones y
variables revisadas se conservan cuando no ocultan un fallo funcional.

`test_depuracion_cierres.py` comprueba los carriles alternos de los armarios,
la separación de categorías al convertir y la validación que ejecuta el
contorno de muro aunque se descarte su retorno. Los cierres señalados se
consumen antes de pasar a la siguiente iteración. No se aplican correcciones
sugeridas a esos cierres porque estas pruebas no reproducen el fallo.

### R29: adenda de manillas y memoria v3

`openings.alturas_manillas` comparte la validación de altura con la generación
de las piezas: las puertas abatibles llevan una pareja enfrentada en la hoja
activa, o en las dos hojas con `handles_mode=ambas`. En ventanas, `handles=2`
reparte dos palancas interiores a tercios de la hoja; una altura explícita es
el centro de la pareja. Se rechazan las parejas sin espacio suficiente, sin
encoger sus piezas. Las correderas y los frentes de armario conservan un tirador
por hoja activa. No se modelan cierres ni pestillos.

La ficha, sus variantes de texto, el catálogo, el contrato y la definición de
tipos comparten esos campos. En los registros anteriores, los valores ausentes
son `activa` y `1`. Solo los campos que modifican piezas separan tipos. El plano
de memoria pasa a versión 3; los planos v2 requieren Actualizar con el mismo
mecanismo de aviso y la misma identidad y posición que en C3.

Pruebas: `test_r29_adenda_manillas.py`, `test_r29_manillas.py` y
`test_r29_memoria_version.py`. La posible opción de tirador largo vertical
(`handle_kind`) queda como propuesta para una versión posterior.

### R29-E: núcleo integrado de recubrimientos

`recubrimientos_pilar.py` separa el espesor de la partición (`cover`) del
aislamiento resuelto y no modifica las entradas. Las fichas y la regeneración
usan sus mismas reglas; el contrato contiene las piezas de cada capa.

La heurística preliminar de primera cara y nombres de materiales queda
sustituida por el criterio recibido el 24-11: lado exterior geométrico,
orden explícito de capas y clasificación de materiales en el catálogo.
La colocación de las capas del muro ya llega a las fichas, al registro y al
contrato. El recubrimiento del pilar se integra por franjas de altura.
El criterio completo y los casos obligatorios constan en
`docs/REVISION_EXTERNA_D1_2026-11-24.md`. Las pruebas del núcleo no certifican
por sí solas el resultado: también se comprueban sólidos, recintos y persistencia.

Solo los recintos declarados `exterior_cubierto` o `exterior_descubierto`
exponen la cara del anillo interior: una clasificación desconocida no se
interpreta como exterior. Lo comprueba `test_r29_e_caras_exteriores.py`.

### R29-G: precisión de la carpintería curva

La ficha desactiva `facet_sagitta` cuando la geometría es plana y explica su
significado con una ayuda emergente. La variante por texto solo lo pregunta
al elegir geometría curva. Ambas conservan el mismo valor para reutilizarlo
si se cambia de geometría; la validación y el facetado siguen en
`curved_carpentry.py`. Pruebas: `tests/test_r29_precision_curva.py`.

Esta guía es para quien vaya a **leer, estudiar o mantener** el código. No sustituye al manual de uso (`docs/MANUAL.md`). Explica cómo está organizado el plugin, qué recorrido hace un elemento desde el clic hasta el IFC y dónde buscar cada cosa.

Versión de referencia: **1.49.74-dev**. La versión ensayada es IngeCAD 0.8.3; no se vuelven a ensayar las versiones anteriores. El nombre visible del plugin es **ARQBIM-CTEX**; el identificador (`arquitectura_ingecad`), el paquete y el APPID de XDATA no cambian, para que los dibujos y ajustes anteriores sigan valiendo. Con IngeCAD 0.8.1 (`api_version=3`) el selector de nivel es un `BarControl` (`level_layers.selector_de_nivel`) y `on_deactivate` retira los filtros Qt (`al_desactivar`); con 0.8.0 se detecta la ausencia de esos campos y se sigue usando la barra propia con temporizador. El dosier `AUDITORIA_FUENTES` del paquete ofrece el inventario exacto de módulos del núcleo y de la extensión; el ZIP de fuentes conserva el árbol versionado completo.

---

## 1. La idea en cuatro frases

1. **El dibujo de IngeCAD es la única fuente.** Cada muro es una polilínea de IngeCAD (su eje o su cara de referencia) que lleva sus datos BIM en XDATA: identidad, espesor, altura, nivel, tipo… No hay otra base de datos.
2. **Todo lo demás se deriva y se regenera:** el contorno del muro con sus encuentros, los recintos, los símbolos de puertas, los rótulos y los grupos de selección. Tras cada cambio se borra y se vuelve a calcular. Así nunca queda nada desactualizado.
3. **Planta, 3D e IFC salen de la misma geometría.** El motor de encuentros (`geom/junctions.py`) calcula una sola huella por elemento. Con ella se dibuja la planta, se levanta el sólido 3D y se miden las cantidades.
4. **Cada orden es un solo paso de Deshacer**, aunque cambie muchas entidades (`transactions.py`).

---

## 2. Recorrido de un elemento: de un clic al IFC

```
 Usuario                IngeCAD + plugin                                   IngeTrazo
 ───────                ─────────────────                                  ─────────
 clic en MURO ──► wall_tools.MuroCarasTool  (interacción: puntos, opciones)
                     │  crea la orden
                     ▼
                architectural_v10.create_wall  (registro BIM + polilínea + XDATA)
                     │
                     ▼
                transactions.apply_architectural_change   ← un solo Deshacer
                     │  ejecuta la orden y después…
                     ▼
                wall_network.RegenerateContoursCommand (regeneración)
                     ├─ exchange.read_model ............ lee muros, pilares y huecos del dibujo
                     ├─ geom/bands.solve_records ....... encuentros por franjas de altura
                     │     └─ geom/junctions.solve ..... UNA huella por muro
                     ├─ dibuja contornos, símbolos y rótulos
                     └─ space_envelope.outline ......... recintos (geom/spaces)

 EXPORTARBIM ──► bim_export → exchange.build ─┬► fichero .arqbim (JSON)
                                              └► ifc_directo ──► fichero IFC4
                     ├─ geom/solids ......... sólidos 3D cerrados desde la misma huella
                     └─ cantidades, Psets, relaciones
                                                     │
                                                     ▼
                                    arquitectura_ingetrazo/arquitectura_bim.py
                                    (valida el contrato y crea los grupos)
                                                     │
                                                     ▼
                                            IGZ  ──►  IFC (exportador de IngeTrazo)
```

**Si una edición se hace con órdenes de IngeCAD** (DESPLAZA, GIRA, pinzamientos), la detecta `reactor.py`. Este lanza la misma regeneración, y `frame.py` traduce el movimiento a los datos BIM.

---

## 3. Mapa de módulos por capas

Las capas van de abajo (geometría pura, sin IngeCAD) a arriba (órdenes que ve el usuario). **Una capa solo usa las de debajo.**

### 3.1 Geometría pura: `geom/` (no importa nada de IngeCAD)
Se puede probar sin IngeCAD. Es la parte más delicada y la mejor probada.

| Módulo | Qué hace |
|---|---|
| `geom/polygon.py` | Núcleo de polígonos: área, recorte por semiplano, trozos convexos, unión (`merge`), resta. |
| `geom/junctions.py` | **Motor de encuentros.** De los muros (eje, espesor, referencia) a una huella por muro: esquinas, T, cruces, encuentros a cara, pilares embebidos. |
| `geom/origen_local.py` | Traslado a un origen cercano antes de resolver geometría (coordenadas UTM) y vuelta al dibujo. Todo cálculo de encuentros, recintos o sólidos entra por él. |
| `geom/bands.py` | Encuentros por franjas de altura (muros de distinta altura) y la entrada de pilares. Lleva las particiones virtuales al resultado. |
| `geom/spaces.py` | Recintos: el hueco que dejan los muros alrededor de un punto, el reparto por particiones virtuales y los muros exteriores. |
| `geom/solids.py` | Sólidos 3D cerrados desde las huellas: prismas, muros con huecos, comprobación de caras. |
| `geom/curves.py` | Arcos de los muros curvos; `MAX_SWEEP` (350°) es el arco mayor de un muro. |
| `geom/drafting.py` | Las decisiones geométricas de los gestos de dibujo (dónde termina un muro, qué cara se pincha…). |
| `geom/curved_drafting.py` | Los mismos gestos cuando la referencia es un arco: esquina en L contra un muro curvo, paralela a un arco o círculo, división radial, alargar hasta caras curvas. Python puro. |

### 3.2 Elementos BIM: registro, creación y edición
| Módulo | Qué hace |
|---|---|
| `architectural.py` | Lectura y escritura de los datos BIM en XDATA (`metadata`, `_xdata`) y la comprobación de un muro con sus huecos (`validate_wall`). |
| `architectural_v10.py` | **Crear y editar** muros y carpinterías (`create_wall`, `edit_wall`, `create_opening`, `edit_opening`). Es el núcleo actual, aunque su nombre diga «v10». |
| `wall_categories.py` | Categorías de muro (fachada, partición, medianera, sótano, defensa) y sus capas; `layer_name` conserva ARQ-TABIQUES en dibujos sin migrar. |
| `vistas_arq.py` | SECCIONARQ y ALZADOARQ: dibujan y regeneran (Actualizar) las vistas derivadas, con su ancla, sus detalles y la marca en planta. |
| `geom/vistas.py` | Corte y proyección de los sólidos del contrato con una cámara horizontal y eliminación exacta de líneas ocultas (Python puro). |
| `catalogo_constructivo.py` | CATALOGOEC: catálogo de elementos constructivos del usuario (IFC importados), contraste con la biblioteca térmica del Ministerio y tipos de muro. |
| `wall_constraints.py` | Altura del muro de nivel a nivel (restricción superior). |
| `defensas.py` | Barandillas, balaustradas, de vidrio, antepechos y vallados de malla: un muro con categoría «defensa». `railing_solid(…, kind)` levanta pasamanos y montantes, el vidrio continuo (`_franja`) o los postes con la malla entre ellos (`P.subtract`); `coping_solid` da la albardilla del antepecho sobre su huella (`exchange._albardilla`, IfcCovering USERDEFINED «Albardilla»). |
| `slabs.py` (bordes) | `edges` = {"índice de lado": borde}; `bordes_validos` descarta los rectos y los lados que ya no existen; `solido_con_bordes` parte el canto por los escalones de todos los lados y resta `_franja_borde`; los descuelgues son prismas bajo la cara inferior. `slab_tools.BordeForjadoTool` (`BORDEFORJADO`) toma el lado más próximo al clic. |
| `escaleras.py` (meseta partida) | `PARTIDAS` da las fracciones del giro de las contrahuellas de la meseta; `eje_y_lineas` las crea como radios del arco del eje (`T._linea`) y `disposicion` como sectores desde la esquina interior, marcados `peldano` para que `celdas` los baje como huellas. |
| `familias_exportacion.py` | Familias de la exportación (`familia`), `filtrar` del contrato con sus dependencias y uniones, `leer` desde texto. Lo usan `exchange.write(familias=…)` y EXPORTARBIM. |
| `preseleccion_clima.py` / `preseleccion_tools.py` | Preselección de soluciones por clima: dimensiona el aislante de las plantillas del Ministerio (`_espesor_aislante`), comprueba con `higrotermia.comprobar` y ordena; la orden PRESELECCIONHE (ficha `construir_ficha`, texto `texto`) y `crear_tipo_de_muro`. |
| `plantas_referencia.py` | Plantas 2D por nivel para IngeTrazo: `por_nivel` reúne los segmentos de las capas del nivel y de las entidades que citan un elemento de ese nivel (`_citados`), en orden canónico. En la extensión, `_crear_plantas_referencia` las lleva a la carpeta `ARQ-PLANTAS` y `_capas_por_planta` reparte los grupos en capas «familia · planta». |
| `cubiertas_acabado.py` | Pavimento horizontal sobre plots: `huella` (cubierta menos la franja del peto), `medidas` (cota por los extremos de la superficie plana por trozos bajo el pavimento, plots mínimo y máximo, estimación de plots) y `avisos` (protección del DB SUA 1). `cubiertas_cad._acabado` lo exporta como IfcCovering FLOORING. |
| `expediente.py` / `expediente_tools.py` | EXPEDIENTEARQ: contrato `.arqexp` (`arqbim-ctex.expediente/1`) que lee MEMORIAS-CTEX. `construir` reúne datos de partida, niveles, superficies, soluciones, envolvente y las filas de `cumplimiento.evaluar` con los elementos por identidad BIM; `huella` (SHA-256 de metadatos y parámetros) dice si la memoria quedó desactualizada; `validar` comprueba la forma; un bloque ilegible va a `incompletos`. |
| `escala_dibujo.py` | Escala de las vistas previas (`paintEvent`): `escala(util_x, util_y, dx, dy)` devuelve `None` si el dibujo no tiene extensión o el cuadro es menor que sus márgenes; manda la dirección con extensión. Lo usan las doce vistas previas de los cuadros. |
| `capas_dxf.py` | Estado de una capa aunque no esté en la tabla del DXF: `capa`, `visible`, `bloqueada`. Una capa ausente cuenta como encendida y sin bloquear, como en los programas de CAD. |
| `carpetas_usuario.py` | `configuracion()` y `cache()`: `IngeCAD/arquitectura_ingecad` y `.cache/arquitectura_ingecad`; trasladan una vez la carpeta antigua `arquitectura`. Las usan la biblioteca térmica, el catálogo constructivo, las tipologías y las miniaturas. |
| `arquitectura_ingetrazo/_arq_virtuales.actualizar` | Recalcula los recintos virtuales en cada cambio del documento de IngeTrazo (`on_document_changed`: edición, Deshacer, Rehacer). Escribe fuera de `History` a propósito: es estado derivado del estado nativo, que sí está en el historial; un comando aquí crearía un paso en cada Deshacer y vaciaría el Rehacer. |
| `incidencias_ejecucion.primero` | Sustituye a `next()` sin valor por defecto: `ValueError` con mensaje legible, que las órdenes capturan. Los `next()` que quedan tienen una guarda previa y los fija `tests/test_v14959_auditoria_externa.py`. |
| `cubiertas_formacion.py` | Formación de pendientes de la cubierta plana: `celdas` (Voronoi de las cazoletas recortado con `D.recortar`), `_abanico` (triángulos desde la cazoleta con el pie de la perpendicular; falla si la celda no se ve), `plano`, `facetas`, `tributarias` y `avisos`. `cubiertas_formacion_tools.CazoletaTool` (orden CAZOLETA). `cubiertas_pluviales._descriptores_formacion` da cazoleta y bajante por punto de recogida. |
| `cubiertas.py` (peto) | `franja_peto`: un cuadrilátero por lado con peto (`lados_con_peto`), inglete con el vecino si también lo lleva y testero recto si no. `avisos_peto`: inclinada con más de 0,25 m o delante de un alero. `celdas_peto`: esa franja, troceada por triángulos y cortada con cada celda de `celdas_cubierta`; suelo = plano superior del faldón, techo = `horizontal(cima + altura)`. `cubiertas_cad._peto` la cierra con `solido_afin.frontera`. |
| `escaleras.py` (U partida) | `PARTIDAS_U` y `abanico_u`: semirrectas desde el centro del extremo del ojo, cortadas con el rectángulo de la meseta; en `eje_y_lineas` cada una es una `T.Linea` con sus cortes en los dos bordes y en el eje. |
| `levels.py` (generar) | `generar_plantas` (nombres y cotas de cara superior a cara superior) y `combinar_generadas` (conserva id y código del nivel que ya está a cada cota). |
| `isometrias.py` | `ISOMETRIAARQ`: perspectivas con `proyeccion = isometrica` (misma regeneración y gestor). `geom/perspectiva.CamaraParalela` proyecta en paralelo a 35,26° con medida real en los ejes, se encaja sola (`encajar`) y reutiliza el eliminador de ocultas de la cónica. Las esquinas salen de las fachadas (`alzados_edificio.direcciones`, o de la arista más larga de los muros). |
| `particiones_virtuales.py` | Límites de recinto sin muro, y su orden. |
| `perfiles.py` | Perfiles de trabajo (Planos 2D, Modelo BIM, Modelo Térmico): órdenes ofrecidas, campos térmicos de las fichas y avisos de ARQVALIDAR. No cambian el modelo. `ARQ_PERFIL` fuerza uno; las pruebas usan el térmico. |
| `openings.py` | Carpinterías: hueco, piezas (marco, hojas, vidrio), símbolo en planta y medidas. |
| `curved_carpentry.py` | Carpintería curva en muros curvos. |
| `cabinets.py` | Armarios adosados y empotrados. |
| `columns.py`, `sections.py`, `profiles.py` | Pilares: huella, secciones y perfiles de acero. |
| `slabs.py` | Forjados: el sombreado de IngeCAD es su geometría. |
| `levels.py`, `level_layers.py` | Niveles del edificio y sus estados (encendido, inutilizado, bloqueado) sobre las capas de IngeCAD. |
| `parameters_arq.py` | Valores por defecto del dibujo, tipos de muro y usos. |
| `grids.py` | Rejillas de ejes estructurales. |

### 3.3 Regeneración y coherencia
| Módulo | Qué hace |
|---|---|
| `transactions.py` | Una acción arquitectónica = un paso de Deshacer (orden + regeneración). |
| `wall_network.py` | **La regeneración:** contornos, recintos, rótulos, símbolos y grupos de selección. |
| `space_envelope.py` | Contorno y altura libre de un recinto (forjados, falsos techos y particiones). |
| `superficies.py` | Superficie útil según criterio normativo y tabla de superficies. |
| `reactor.py`, `frame.py`, `sync.py` | Ediciones hechas con órdenes de IngeCAD: detección, traducción y resincronización. |
| `integrity.py`, `quality.py` | Comprobaciones antes de exportar (ARQVALIDAR) que informan sin bloquear. |

### 3.4 Intercambio con IngeTrazo
| Módulo | Qué hace |
|---|---|
| `exchange.py` | **El contrato `.arqbim`:** `read_model` lee el dibujo y `build` compone elementos, sólidos, cantidades, Psets, niveles y relaciones. |
| `bim_export.py` | Orden EXPORTARBIM: ficha, elección de ficheros y avisos. |
| `ifc_directo.py`, `ifc_esquema.py` | IFC4 desde el contrato, sin bibliotecas; tabla del esquema. |
| `arquitectura_ingetrazo/arquitectura_bim.py` | Extensión de IngeTrazo: valida el contrato y crea grupos, capas y materiales. |
| `arquitectura_ingetrazo/_arqbim_sync.py` | Reimportación por identificador, sin duplicar. |
| `arquitectura_ingetrazo/_arq_edit.py` | Panel «Propiedades de Arquitectura» en IngeTrazo: proponer cambios de tipo y medidas y exportar el `.arqcambios`. |
| `arquitectura_ingetrazo/arq_shared/` | **Copia generada** del código del plugin que necesita la extensión (geometría, carpinterías, contrato). La crea `scripts/bundle_roundtrip.py` al construir el ZIP y al pasar las pruebas. **No se edita ni se guarda en el repositorio**: se corrige la fuente en `arquitectura_ingecad/`. |
| `roundtrip.py`, `roundtrip_model.py` | Ida y vuelta con IngeTrazo: instantánea del dibujo en el contrato, propuestas de cambio, conflictos y SINCRONIZARARQ. |

### 3.5 Órdenes (interacción con el usuario)
Las órdenes solo interactúan: piden puntos, leen opciones y crean las órdenes de 3.2. No contienen geometría propia.

| Módulo | Órdenes |
|---|---|
| `wall_tools.py` | MURO, DEFENSA, PARTICIONVIRTUAL, MUROPARALELO, ESTIRAMURO, PIVOTAMURO, BORRATRAMO, PARTEMURO, UNIRMURO, DIVIDEMURO, RECINTO |
| `curve_tools.py` | MUROCURVO, CURVAMURO |
| `opening_tools.py` | CARPINTERIA, PUERTAARQ, VENTANAARQ, HUECOARQ, MOVERCARP |
| `temp_dims.py` | Cotas temporales de MURO y CARPINTERIA |
| `tabulador.py` | Tab recorre las cotas temporales y fija su valor (filtro de teclado mientras la orden lo admite) |
| `column_tools.py` | PILAR |
| `cabinet_tools.py` | ARMARIOBIM (la geometría está en `cabinets.py`) |
| `roundtrip.py` | SINCRONIZARARQ |
| `slab_tools.py` | FORJADO, HUECOFORJADO |
| `grid_tools.py`, `grids.py` | EJES, EDITAREJE, REJILLA, PILARESENEJES, ACTUALIZAEJES |
| `levels.py` | NIVELES, NIVELASIGNAR |
| `entrada_revisada.py` | Contrato de procedencia, hashes y autorización por capa/entidad de las entradas revisadas. |
| `convert_tools.py` y `conversion_*.py` | LINEASAMURO (de un plano de líneas a muros BIM) |
| `cotas.py`, `cotas_asociadas.py` | COTAMUROS y el reactor que mantiene sus cadenas |
| `superficies.py` | SUPERFICIES |
| `arq_properties.py`, `tools_v10.py`, `double_click.py` | PROPIEDADESARQ, EDITARARQ, doble clic |
| `parameters_arq.py` | PARAMETROSARQ, TIPOSMURO, USOSARQ |
| `quality.py`, `bim_export.py` | ARQVALIDAR, EXPORTARBIM |
| `bim_dialogs.py`, `element_sheets.py`, `conversion_dialog.py` | Fichas (ventanas de propiedades) |
| `__init__.py` | Registro del plugin, menú y barra. Además, las **herramientas heredadas** de la v1.5 (CAPASARQ, CAPASAUTO, VERTICES…), en el menú «Herramientas antiguas». |

### 3.6 Utilidades
`compat.py` (adaptación a la API de IngeCAD), `cte_usos.py` (clasificación normativa de recintos), `vendor/` (copias de bibliotecas que IngeCAD no instala).

---

## 4. Convenciones

- **Datos BIM:** `metadata(entidad)` los lee y `_xdata(msp, entidad, registro)` los escribe. Son un diccionario JSON con, al menos, `kind` (`wall`, `column`, `opening`, `space`, `slab`, `virtual_partition`…), `id` (identidad persistente, uuid) y `schema`. **Nunca se escribe XDATA a mano fuera de esas funciones.**
- **Órdenes deshacibles:** todo cambio pasa por una orden de IngeCAD (`AddEntityCommand`, `EditArchitecturalCommand`…) y, si toca la planta, por `apply_architectural_change`.
- **Errores de usuario:** las funciones de 3.2 lanzan `ValueError` con un mensaje en español. Las órdenes de 3.5 lo capturan y lo muestran (`ctx.echo`). La orden sigue viva.
- **Versiones del anfitrión (directriz del propietario, 18-11-2026):** IngeCAD e IngeTrazo aún no son estables, así que **solo se trabaja con la última versión publicada de cada uno** (en esta entrega, IngeCAD 0.8.3 e IngeTrazo 0.6.6). No hace falta probar ni mantener versiones anteriores. El código que ya distingue versiones (`hasattr`) puede quedarse, pero no se añade más.
- **Archivos antiguos (misma directriz):** el plugin aún no se usa profesionalmente, así que no hace falta que los dibujos o contratos de versiones anteriores sigan funcionando. Las migraciones no son prioritarias. Esto cambiará cuando la depuración coincida con un IFC que pueda entregarse con confianza a otras aplicaciones de cálculo (térmico, estructural, instalaciones): desde entonces, la compatibilidad con archivos anteriores será obligatoria.
- **Sin marcas comerciales** en código, comentarios ni interfaz. Se describe el comportamiento, no el programa que lo inspira.
- **Código que viaja a IngeTrazo:** los módulos de `scripts/bundle_roundtrip.py` (geometría, carpinterías, contrato, defensas, particiones) **no pueden importar IngeCAD al cargarse**. Si necesitan algo del anfitrión, lo importan dentro de la función que lo usa.
- **Estilo:** una instrucción por línea, nombres descriptivos y un comentario que explique el porqué de cada paso no evidente. El código compacto de varias instrucciones por línea (como el de R21) se irá reescribiendo en la etapa 3.
- **Idioma:** los mensajes al usuario están en español. Los comentarios antiguos están en inglés. Los módulos nuevos (`defensas.py`, `particiones_virtuales.py`) y los resúmenes de cabecera están ya en español, y los demás se irán pasando por etapas (apartado 8).

---

## 5. Cómo añadir un elemento nuevo (ejemplo real: v1.29)

La v1.29 añadió dos elementos por caminos distintos. Sirven de plantilla.

### Camino A: el elemento es una variante de otro. Ejemplo: la **defensa** como muro.
1. **Vocabulario y reglas** en un módulo propio (`defensas.py`): tipos, valores por defecto, comprobación, clase IFC y sólido 3D.
2. **Categoría** en `wall_categories.py` (nombre y capa).
3. **Datos admitidos** en `create_wall` y `edit_wall` (`architectural_v10.py`), y comprobación en `validate_wall`.
4. **Orden:** una subclase de la orden existente (`DefensaTool(MuroCarasTool)`) que cambia valores de partida y opciones.
5. **Exportación:** en `exchange.build`, la rama de la categoría (clase IFC, Psets, sólido).
6. **Extensión de IngeTrazo:** admitir la clase IFC y su capa.
7. **Registro:** `__init__.py` (orden, menú e icono en `icons/`) y la capa en `LAYERS`.
8. **Pruebas** (`tests/test_defensas_y_particiones.py`) y **manual**.

Todo lo demás (encuentros, recintos, niveles, Deshacer, edición) se hereda.

### Camino B: el elemento es nuevo. Ejemplo: la **partición virtual**.
1. **Módulo propio** (`particiones_virtuales.py`): `kind`, capa, `read(drawing)` y `create(...)` (una orden deshacible). La orden de usuario va en `wall_tools.py`, porque el módulo no debe importar IngeCAD: viaja también a IngeTrazo.
2. **Dónde interviene:** aquí, en los recintos. `solve_records(..., partitions)` la lleva al resultado y `geom/spaces.split_by_partitions` reparte el recinto.
3. **Edición nativa:** añadir el `kind` a `reactor.KINDS`.
4. **Capa** en `transactions.apply_architectural_change`.
5. **Exportación** en `exchange.build`.
6. Registro, pruebas y manual, como en A.

---

## 6. Pruebas

```bash
INGECAD_SRC=/ruta/a/ingecad QT_QPA_PLATFORM=offscreen python3 -m pytest -q
```

- Las pruebas usan **IngeCAD real** (solo la última versión publicada) y cargan el plugin como lo hace IngeCAD. La sesión de prueba (`tests/test_wall_tools.Session`) simula clics y opciones: `draw(s.tool('MURO'), (0, 0), (5, 0))`.
- Cada entrega ejecuta la batería con la versión vigente de IngeCAD y comprueba su extensión con la versión vigente de IngeTrazo; no se ensayan anfitriones anteriores.
- `tests/test_revision_persistencia_y_escala.py` vigila dos cosas: que guardar y reabrir no cambie el modelo, y que el coste por cambio no vuelva a crecer con el número de recintos.
- La cadena completa con IngeTrazo real (`.arqbim → IGZ → IFC`) se ensaya fuera del repositorio, con las fuentes oficiales de IngeTrazo (pendiente P5: incorporarla como prueba opcional).

---

## 7. Dónde buscar cuando algo falla

| Síntoma | Dónde mirar |
|---|---|
| Un encuentro de muros mal resuelto en planta | `geom/junctions.py` (`solve`) |
| La planta bien y el 3D mal | `geom/solids.py`, y `exchange.build` para el elemento |
| Un recinto que no se cierra o mide mal | `geom/spaces.py` (`space_at`, `split_by_partitions`) y `space_envelope.py` |
| Una orden no hace lo que debe | El módulo de la orden (apartado 3.5) |
| Algo se desactualiza tras una orden de IngeCAD | `reactor.py`, `frame.py`, `wall_network.py` |
| IngeTrazo rechaza el fichero | `arquitectura_ingetrazo/arquitectura_bim.py` (`validate_contract`) |
| El IFC sale incompleto | Casi siempre es IngeTrazo: véase el registro de errores (T-02, T-03, T-05, T-15) |
| Lentitud con planos grandes | `wall_network.py` (regeneración), `geom/spaces.components` y `geom/junctions` |

---

## 8. Plan de ordenación del código (en curso)

| Etapa | Contenido | Estado |
|---|---|---|
| 1 | Esta guía y un **resumen en español** en la cabecera de cada módulo | **Hecho en la v1.29** |
| 2 | Cambiar de nombre `architectural_v10.py` → `elementos.py` y `tools_v10.py` → `muro_base.py`. Llevar las herramientas heredadas de `__init__.py` a `heredadas.py`. Dividir `wall_tools.py` (1700 líneas) en un módulo por familia de órdenes | Tras integrar R21-a, para no chocar con el trabajo de Codex |
| 3 | Documentar en español todas las funciones públicas (hoy, el 28 % de 1222 funciones y clases), empezando por el núcleo: `geom/junctions`, `geom/spaces`, `geom/solids`, `exchange` y `wall_network` | Después de la etapa 2 |
| 4 | Retirar el puente antiguo (EXPORTARIGZ, CONFIGIGZ, MURO3D, HUECO3D: `igz_bridge.py` y `tools3d.py`) | **Hecho en la v1.31**, por decisión del propietario |


### R24-P3: capas de material hacia IFC

La extensión `arquitectura_ingetrazo/arquitectura_bim.py` añade `material_layers` y
`layer_offset` a las etiquetas de los muros, conservando los datos del contrato.
El desplazamiento reutiliza `geom/junctions.offsets`, a través de la copia
generada: eje `-e/2`, izquierda `0`, derecha `-e`. No se modifica la geometría
ni se versiona `arq_shared/`. Los demás elementos conservan sus etiquetas
`type` y `material` y no reciben capas. Las pruebas están en
`tests/test_r24_materiales.py`; se compara el desplazamiento con los vértices
reales de muros con varias orientaciones. El escritor de IngeTrazo se amplía
en una propuesta independiente sobre P1, sin un escritor alternativo.

El ejemplo público se genera con `scripts/generar_modelo_r24.py` desde órdenes
de IngeCAD y se comprueba con `scripts/verificar_cadena_r24.py` en IngeTrazo.
Este último valida la relectura IGZ, las capas y los tipos; exige los tres
errores de recintos pendientes de P2 y no los presenta como una validación
IFC completa. Ambos scripts reciben la carpeta de resultados como argumento.

### R25-P3b: línea de referencia del muro

La extensión añade `axis` únicamente a los muros rectos. Sus extremos son
`params.a` y `params.b`, a la cota absoluta `params.base`, restando el mismo
origen de escena que los vértices. No se deduce el eje del contorno ni se
mueve la línea cuando cambia la referencia de espesor. Los muros curvos
conservan la exportación anterior. Las pruebas están en `tests/test_r25_eje.py`.

`scripts/generar_modelo_r25.py` recibe carpeta, ángulo y, opcionalmente,
`lejano`; crea el edificio mediante órdenes de IngeCAD. El verificador
`scripts/verificar_cadena_r25.py` se ejecuta en el entorno de IngeTrazo y
comprueba la cadena con IfcOpenShell geom, incluyendo las interfaces de
las capas, los vértices mundiales y los volúmenes.

### Soldadura de vértices (`geom/soldadura.py`)

`Soldador` une los puntos a menos de una tolerancia (1e-7 m por defecto)
buscando en la celda del punto y en sus 26 vecinas, así que no tiene las
fronteras de `round()`: dos copias del mismo vértice a 1e-10 m se unen siempre.
Lo usan `geom/solids.py::boundary` (vértices y planos) y el validador de
contratos de la extensión. `boundary` calcula además en coordenadas locales
(resta un origen de metros enteros y lo suma al final) y limpia los lazos
(`_clean_loop`: repetidos seguidos y púas A→B→A). Pruebas:
`tests/test_soldadura_lejos_del_origen.py`.

### Herramientas antiguas (`ArchitectureTool` y `_ContextoPregunta`)

Las herramientas v0.7 se conservan (decisión del propietario). Escriben sus
preguntas con `echo`; `_ContextoPregunta` envuelve su contexto y manda como
aviso (`prompt`) toda línea que termina en dos puntos, para que IngeCAD no
repita con la respuesta el aviso de otra orden.

### Ayuda (`ayuda.py`, orden AYUDAARQ)

`SECCIONES` es la única fuente de la ayuda: órdenes agrupadas por tema, con un
resumen de una línea y sus opciones. `dialogo` la muestra en un cuadro con
buscador, árbol por secciones y detalle; `texto` la escribe ordenada en la
línea de órdenes cuando no hay ventana. `tests/test_ayuda_y_parametros.py`
exige que la ayuda contenga exactamente las órdenes registradas en
`PluginSpec` (herramientas y órdenes), de modo que una orden nueva sin ayuda,
o una ayuda de una orden retirada, hace fallar la batería. La misma prueba
comprueba que el código no lleva nombres comerciales.

### Biblioteca térmica (`biblioteca_termica.py`, orden BIBLIOTECAHE)

El plugin no distribuye el catálogo de la Herramienta Unificada: el usuario
importa su `BDCatalogo.bdc` (de la instalación, el `.bdc.utf8.gz` del IETcc o
un ZIP). `importar` lee los bloques BDL `MATERIAL`, `LAYERS`, `GLASS-TYPE`,
`NAME-FRAME` y `GAP` (g⊥ = SHADING-COEF × 0,86, criterio del IETcc), normaliza
los espacios repetidos de los nombres y avisa de las referencias rotas sin
descartarlas. `guardar` escribe un JSON atómico en la carpeta de configuración
del usuario (`ARQ_BIBLIOTECA_TERMICA` la cambia), nunca en el dibujo ni en el
repositorio. `u_opaco` calcula la U con las resistencias superficiales del
DA DB-HE/1. Es la base de E1–E3 (exportador a EnvolventeCTE). Pruebas:
`tests/test_biblioteca_termica.py` (BDL sintético; con `ARQ_BDC_PRUEBA`
también el catálogo instalado).

### Catálogo de elementos constructivos (`catalogo_constructivo.py`, orden CATALOGOEC)

v1.48.1. Mismo criterio que la biblioteca térmica: el plugin lleva solo el
lector; el usuario importa los IFC4 que exporta la aplicación web del
catálogo autonómico y el resultado va a un JSON de su carpeta de
configuración (`ARQ_CATALOGO_CONSTRUCTIVO` lo cambia). `leer_step` es un
lector STEP mínimo (sin IfcOpenShell): quita los comentarios `/* */`,
decodifica `\S\`, `\X\` y `\X2\` y repara `IFCREAL(15,00)`.
`soluciones_de` toma cada `IfcWallType`, `IfcSlabType` o `IfcRoofType` con
su conjunto de capas y sus conjuntos de propiedades; la clave es el código
de la solución (los GlobalId del catálogo se repiten entre ficheros). Los
textos con coma decimal son números y un 0 en magnitudes que no pueden ser
nulas (`SIN_CERO`) es «sin dato». `importar` acumula ficheros y avisa si un
código llega con datos distintos.

**Rango de las fuentes.** La biblioteca del Ministerio prevalece y no puede
haber contradicciones: `tipo_de_muro` solo copia nombres de material y
espesores (las propiedades térmicas se leen siempre de `biblioteca_termica`
por nombre) y `contrastar` compara solo materiales de **nombre idéntico**
(sin tildes, mayúsculas ni espacios repetidos), avisa de cada diferencia y
calcula la U con el Ministerio cuando todas las capas tienen
correspondencia. Las referencias al catálogo estatal solo se anotan si el
fichero las declara. Pruebas: `tests/test_catalogo_constructivo.py` (IFC
sintéticos; con `ARQ_CEC_PRUEBA` también una carpeta de IFC reales).

### Secciones y alzados (`geom/vistas.py`, `vistas_arq.py`)

v1.48.2. Primera vía de la 1.0: directa en IngeCAD, sin pasar por
IngeTrazo. La entrada son las caras de `exchange.build`, las mismas que van
al IFC, de modo que planta, 3D y vistas no pueden contradecirse.

- `Camara(p, q, lado, seccion, profundidad)`: coordenadas (s, z, t). Ese
  triedro no es directo, así que la normal de cada cara se calcula en el
  sistema del dibujo y se proyecta (`normal_local`).
- `cortes`: intersección de cada cara con t = 0, emparejando los cruces a lo
  largo de la recta (vale para caras cóncavas y con huecos) y encadenando los
  segmentos con la soldadura por tolerancia.
- `vistos`: aristas de las caras que miran a la cámara, recortadas a la franja
  de la línea. Para cada cara que puede taparlas (rejilla de 1 m), los tramos
  ocultos se calculan exactamente: cruces con sus bordes y el punto donde la
  arista atraviesa su plano. La superficie cortada tapa como una cara en t = 0.
- Juntas: una arista colineal con la de otra cara coplanaria situada al otro
  lado no se dibuja, entre dos masas (`MASIVOS`) o dentro de una misma pieza.
  Las piezas de una carpintería sí marcan sus líneas.
- `_sin_duplicados`: une los tramos colineales solapados, agrupando rectas por
  ángulo y distancia con la soldadura, sin redondear.

Aspecto (v1.48.3): las opciones generales `vista_relleno` (color, rayado
diagonal o cruzado), `vista_color` (gama de grises, `GAMA`) y `grosor_corte`,
`grosor_tierra` y `grosor_visto` (`GROSORES`, en mm) se aplican a las capas
`ARQ-VISTA-*` al generar cada vista. Lo que cambia en capas ya existentes se
guarda en `capas_cambiadas`, y el Deshacer lo restituye. La línea de tierra es
la cota ±0,00 en `ARQ-VISTA-TIERRA`. Los petos y barandillas de cubierta
(defensas) salen sin código propio, porque son elementos del contrato.

`VistaArq` (Command) sigue el patrón del plano de carpintería: ancla con los
datos, detalles etiquetados con `view_id`, grupo y capas `ARQ-VISTA-*`.
Actualizar sustituye todos los detalles en un Deshacer. Pruebas:
`tests/test_vistas_geometria.py` (cajas sintéticas con resultados calculados a
mano) y `tests/test_vistas_arq.py` (casa en la sesión real; con
`ARQ_VISTAS_DXF` guarda un DXF para revisarlo a ojo).

### Particiones (antes «tabiques»)

v1.48.1. La categoría `particion` sustituye a `tabique` y la capa
`ARQ-PARTICIONES` a `ARQ-TABIQUES`. Compatibilidad: `wall_categories.ALIASES`
lee `tabique`; `conversion_plan.role_name` lee el papel `tabiques`;
`layer_name(cat, capas)` devuelve ARQ-TABIQUES si el dibujo solo tiene esa,
y `_ensure_layers` no crea la nueva en él (desde la 1.49.07 no hay orden
que la renombre). Pruebas:
`tests/test_particiones_nombre.py`.

### R26-P4: huecos y medidas reales en el IFC

La extensión transmite `predefined` y `quantities` junto a la geometría ya
recentrada del hueco. En muros, usa las medidas del registro y el espesor;
los nichos llevan `RECESS` y su fondo. El contrato `.arqbim` no cambia.

En forjados, `Depth` es siempre el espesor. El contorno procede del
`footprint` o de las caras superiores. Se identifica un rectángulo por sus
cuatro vértices, ángulos rectos y lados opuestos iguales usando la tolerancia
de `geom/soldadura.py`: `Width` es el lado mayor real y `Height` el menor.
Para un contorno no rectangular se envía únicamente su `Area` exacta en
planta y `Depth`. No se usan cajas envolventes para inventar medidas.
El área se calcula trasladando primero el origen para evitar cancelaciones
en coordenadas topográficas. La copia compartida de la soldadura es la
misma que utiliza el validador de la extensión, sin importar IngeCAD.

`tests/test_r26_huecos.py` cubre rectángulos girados, círculo facetado, L,
fronteras de redondeo, puertas, ventanas, huecos libres y nichos.
`scripts/generar_modelo_r26.py` añade los casos de ensayo de P4, un forjado
con los cuatro contornos y el caso `aceptacion` (hueco sin carpintería y
cubierta de 30 cm sobre muros y recintos de 2,70 m), que es el modelo de la
prueba en la plataforma de cálculo; `scripts/verificar_cadena_r26.py` compara las
relaciones, las posiciones y el volumen leído con y sin sustracciones de
huecos por IfcOpenShell. Cada script se ejecuta en el entorno de su anfitrión.

### Variantes por línea de órdenes (R27)

`linea_campos.py` contiene las preguntas, sus valores por defecto y la lectura
con coma o punto y unidades explícitas. `ContextoLinea` conserva el contexto
real y señala que esa orden no debe abrir fichas. `PreguntasTexto` es una
mezcla de la herramienta nativa: no crea otra geometría ni otra historia.
Mientras se pide un texto, las palabras no se interpretan como referencias
a objetos. Al terminar las preguntas vuelven los mismos handlers nativos,
incluidas sus cotas temporales, referencias geométricas y validaciones.

`linea_fichas.py` describe los campos editables y sus condiciones (por ejemplo,
la altura fija o la derivada de niveles). Las fichas Qt y la entrada textual
usan los mismos normalizadores de muros, pilares y carpinterías para que no
se calculen de dos maneras las capas, el perfil o el ancho de una puerta.
`linea_ordenes.py` registra las variantes de creación con guion. Los campos
identificadores no se exponen para editarlos y una pregunta cancelada no
modifica el dibujo.

Las herramientas antiguas agrupan sus órdenes ya ejecutadas mediante
`History.fold`: crear varias líneas y capas sigue siendo un único Deshacer.
Las entradas inválidas de ejes conservan la fase, muestran el motivo y
permiten reintentar; un clic prematuro en BLOQUE conserva la elección de tipo.

`linea_configuracion.py` presenta por texto los parámetros, usos, tipos de muro,
niveles y asignación de nivel. Comparte las funciones de guardado con las fichas;
los identificadores de nivel se eligen por nombre y no se editan. En preguntas con
nombres coincidentes se puede elegir una opción mediante `#` y su número.

`linea_edicion.py` pregunta los valores de las fichas de elementos y ejes. Las
propiedades se aplican mediante `arq_properties.cambio_propiedades`; la ficha de
ejes y su variante comparten `GridEditTool.apply_axis`. Las coordenadas se editan
sin sustituir las identidades BIM ni las referencias a rejillas.

`linea_archivos.py` sustituye selectores de archivo y decisiones de conflictos
por preguntas. La lectura de cambios y el resultado final se comparten con la
sincronización con ficha; no cambia el contrato ni se añade una migración.

`linea_conversion.py` pregunta la clasificación, procedencia, rangos y asignación
gráfica de LINEASAMURO. Reutiliza `Classification`, el plan de solo lectura y la
confirmación transaccional. Nunca permite convertir REV-* por su nombre de capa.

`tests/escenarios_r27.py`, `tests/ventana_r27.py` y `tests/verificacion_r27.py`
preparan modelos sintéticos, ejecutan las órdenes por teclado en MainWindow y
registran historial, datos BIM y guardado real en DXF/DWG. Sus informes distinguen
la ejecución de la orden de las comprobaciones adicionales; un proceso sin
excepciones no demuestra por sí solo que el resultado sea correcto.

El recorrido R27 espera al renderizado antes de cerrar la ventana y conserva el
título de un selector mientras existe su objeto Qt. Para Deshacer/Rehacer, las
cotas comparan también el contenido de sus bloques gráficos anónimos: cambiar
el nombre interno del bloque no cambia la cota. Se comparan todos los datos BIM,
la geometría y la XDATA; la visibilidad DXF omitida equivale a su valor cero.

`linea_campos.entrada_con_prefijo` permite escribir `x 3x5` y `renumerar 4` sin
que el espacio confirme solo la primera palabra. Consulta la entrada de la
ventana mediante el contexto; no captura las coordenadas ni cambia IngeCAD.
La restauración de grupos en `sync.py` reutiliza sus manejadores antes de añadir
los miembros, para conservar también sus referencias DXF al deshacer.

El recorrido de ventana acepta también respuestas de prueba con tecla (F4, F5,
F6, Tab y Mayús+Tab). Activa la ventana después de cerrar una ficha y registra
el estado antes y después de la tecla, para comprobar la entrega del teclado sin
confundir la falta de activación de la pantalla virtual con un fallo de la orden.

Los campos de forjado comparten también `normalizar_forjado` con su ficha.
`parameters_arq.nuevo_tipo` centraliza Nuevo y Duplicar del catálogo tanto en Qt
como en texto. La precisión de cada pregunta coincide con la de su control;
mostrar un valor legible no modifica el valor almacenado al aceptar Intro.

Para reproducir opciones de archivo o campos condicionales, el recorrido admite
`R27_ORDEN_INICIAL` (orden con argumentos), `R27_ARCHIVO` (ruta que se teclea en
el selector real) y `R27_VALORES` (objeto JSON con respuestas por clave de campo).
Son datos del ensayo: la aplicación sigue recibiendo las respuestas por teclado.

`tests/ejecucion_sin_qt_r27.py` ejecuta órdenes en un proceso sin QApplication:
permite detectar un aborto de un selector o ficha sin cerrar pytest. Se usa para
parámetros, biblioteca, exportación y sincronización; el caso de niveles conserva
su comprobación aislada. `tests/probar_eje_sin_ventana.py` comprueba el mismo
límite para la edición de ejes. Las órdenes con ficha informan cuando falta Qt;
las variantes con guion continúan por texto. Una sincronización con conflictos
sin ventana no aplica cambios y remite a la decisión textual.

### Memoria de carpinterías (R28)

`memoria_carpinteria.py` es la definición pura de las piezas y sus marcas.
Obtiene medidas, materiales y plantillas del mismo `openings.carpentry_parts`
que usa el 3D, incluidos los desarrollos curvos y los frentes de `cabinets.fronts`.
La igualdad compara medidas con `geom.soldadura.TOLERANCIA`; no redondea claves,
y excluye la posición y la mano. La asignación devuelve un catálogo nuevo sin
escribir en el dibujo: sus contadores conservan la retirada de números y sus
marcas se reutilizan solo para piezas que siguen siendo iguales. Los grupos
comparan todos sus miembros, para evitar cadenas no transitivas de tolerancia.

`memoria_modelo.py` recorre las fuentes BIM, distingue los frentes de armario y
prepara una transacción para guardar `mark` en cada registro y el catálogo en un
POINT invisible con XDATA propia. La lectura nunca modifica el dibujo. La marca
manual se valida al reagrupar: renombra todas las piezas iguales y rechaza una
marca que ya describe otra pieza; `mark_manual` distingue la intención del usuario
de la marca automática que debe cambiar al cambiar las medidas. Las fichas y
las preguntas de R27 exponen `mark` mediante el mismo normalizador.

ELEMENTOS, SELATRIB, HIPERVINCULO, URL y LISTATEXTOS se retiraron en la
v1.49.27. MEMORIACARP se rehace a partir
de las fuentes BIM.

El recorrido de ventana de R27 admite `R27_VALORES_CUADRO` para teclear campos
QLineEdit de una ficha real antes de aceptarla. R28 lo usa para comparar la edición
de `mark` en PROPIEDADESARQ y su variante; el ensayo conserva las identidades y
comprueba que la variante no abre cuadros.

### Plano de carpintería derivado (R28-A)

`memoria_tools.py` registra MEMORIACARP y -MEMORIACARP. La primera ofrece Ficha o
Actualizar antes de abrir un cuadro, de modo que Actualizar no pregunta nada.
La segunda usa PreguntasTexto. Ambas comparten `campos_memoria` y
`normalizar_memoria` de `linea_fichas.py`; las preguntas no tienen otro generador.
La escala inicial se lee de General → Escala de documentación, también editable
en -PARAMETROSARQ, y queda guardada en la configuración de cada plano.

`memoria_modelo.filas` filtra por planta/huecos, agrupa por marca o marca/planta,
cuenta unidades y manos vistas desde el exterior, consulta recintos y el espesor
de muro más frecuente. Las áreas de vidrio proceden de las piezas cerradas de
openings. La U solo se estima si coinciden exactamente los nombres normalizados
de vidrio y marco de la biblioteca: se pondera por áreas y se identifica «sin ψ»;
si faltan datos se muestra «sin datos», sin asignar valores genéricos.

`memoria_dibujo.py` utiliza las plantillas de `carpentry_parts`, sus desarrollos y
los símbolos comunes de `simbolos_apertura_alzado`. Las cotas son DIMENSION con
el estilo activo del dibujo, con anulación DIMSCALE igual a 20, 25 o 50. Los
tamaños gráficos se expresan en metros de papel, conservando las proporciones
de flechas y separaciones del estilo y un texto de 2,5 mm. No se modifica el
estilo del usuario. La geometría se dibuja en metros a tamaño
real. La tabla reutiliza `core.tables.insert_table`: en IngeCAD 0.8.0 ya produce
LINE/TEXT estables, por lo que no se introduce otro ACAD_TABLE ni un motor de tabla.

`memoria_plano.PlanoMemoria` conserva inserción, configuración, filas y huellas de
fuente/biblioteca en un POINT con XDATA `carpentry_schedule`. Cada derivado lleva
`carpentry_schedule_detail`, versión y `schedule_id`. Las capas de plano y cotas
se crean bloqueadas; Actualizar las escribe mediante su propia transacción.
Sus grupos ARQMEM_ son independientes de los grupos de fuentes ARQ_. Se guardan
las entidades y sus bloques de cotas para recuperar el mismo estado al deshacer.

La regeneración común recalcula marcas cuando existe catálogo y reconstruye los
rótulos `opening_mark`, incorporados al grupo de su carpintería. No rehace un
plano por sorpresa: ARQVALIDAR avisa cuando la planta o la biblioteca lo dejan
obsoleto. Actualizar reemplaza los derivados en su sitio, en un solo Deshacer.


### Continuidad de cubiertas: adenda 2, fuera de R28-A

La base futura de B2 es `roof_tile_tool.py` de PESI3D/ingetrazo-roof-tiles v1.3 y
`roof_any.py` de equipexq/archxq-it-lite v0.13.0, adaptado del primero con crédito.
Claude comunica GPL-3.0-or-later y pesos por lado/velocidad cero en piñones.
Antes de proponer una incorporación deben pasar los ocho casos de B0 y comprobar
patios y arranques distintos. Se anotarán los copyrights y la procedencia exactos
en la cabecera de cualquier módulo reutilizado y aquí, sin retirar «o posterior»
ni créditos. Las mejoras se ofrecerán a los autores, sin mantener una copia
divergente sin avisar. La estimación se rehace sobre esa base. Véase
`docs/ADENDA_2_R28_BASE_B2.md`. R28-A no incorpora ninguno de esos módulos.

### Presentación de medidas (R29-B)

`presentacion.py` centraliza los dos o tres decimales de longitud y las
anulaciones DIMDEC, DIMDSEP, DIMZIN y DIMLFAC de las cotas del plugin. Solo
produce textos y parámetros gráficos: nunca devuelve coordenadas redondeadas.
La mitad exacta se escribe siempre por exceso (0,885 → «0,89»), con una holgura
de una millonésima de la última cifra para que el error de coma flotante del
cálculo no cambie el texto; no se usa `round()`.
Lee `general.precision_medidas` (cm por defecto, o mm) y las fichas y preguntas
de PARAMETROSARQ guardan la misma configuración. La cota mínima nueva es 0,05 m;
los dibujos que guardaban otro valor lo conservan.

Las cotas temporales reciben el documento desde MURO, CARPINTERIA y MOVERCARP;
las fichas y la tabla de memoria usan el mismo formateador. Las áreas siguen
con dos decimales. COTAMUROS conserva la orden nativa de DIMENSION y aplica
las anulaciones antes de su único renderizado; su eliminación de tramos cortos
mantiene los extremos y la suma real de la cadena. SUPERFICIES usa la precisión
solo para las longitudes de las notas, no para calcular áreas o decidir usos.
Cambiar la precisión invalida la presentación guardada de MEMORIACARP; Actualizar
la rehace en su posición, sin modificar las fuentes BIM.

### Hoja principal en carpinterías dobles (R29-C)

`openings.normalise` añade `main_leaf` sin cambiar el esquema 3: izquierda o
derecha vistas desde el exterior. Si falta, la deduce de la bisagra y la cara
guardadas. `indice_hoja_principal` traduce esa elección al índice a lo largo del
muro; planta y alzado lo comparten para limitar la basculación a una hoja.
Las dos hojas mantienen su apertura lateral. Los anchos `leaf` y `leaf2`
siguen describiendo las hojas desde el inicio del muro, para conservar las
dimensiones y posiciones existentes; la ficha aclara ese significado.

Ficha, variantes textuales y catálogo comparten `main_leaf`. Solo separa tipos
de memoria cuando hay dos hojas; la mano continúa excluida. Un catálogo de
v1.47 sin ese campo conserva su marca en la primera agrupación compatible;
si ahora se divide en dos principales distintas, la otra recibe una marca
nueva. Una vez escrito el catálogo nuevo, las comparaciones son estrictas.
La ficha y la tabla de memoria muestran la principal y el contrato la conserva.

`openings._con_manilla` usa las L de `manillas`: puertas por ambas caras de
las hojas elegidas, ventanas por dentro y correderas con un solo herraje.
Las fijas y los vanos no lo tienen. La altura automática
es 1,05 m desde el suelo en puertas y el centro de la hoja en ventanas; una
altura explícita fuera de la hoja se rechaza. Se admite `handle_height` y
`handle_material` en ficha y texto. En hojas curvas el herraje conserva su L rígida en la tangente local; el
marco y las hojas mantienen el facetado compartido de `curved_carpentry`.

La manilla es una parte `handle` del mismo IfcDoor/IfcWindow; no se crea otro
elemento BIM. La vista previa y la memoria proyectan esa misma pieza. La
igualdad de tipos usa su altura efectiva y material: automática y explícita
iguales no separan tipos. En el IGZ viaja tanto la geometría pintada como la
descripción de la pieza. La exportación IFC depende del escritor del anfitrión;
el informe de entrega distingue las comprobaciones geométricas de las
limitaciones de asociación de materiales de ese escritor.

En planta la L procede del eje de la pieza. No se usa un dibujo distinto
para suplir una pieza ausente del sólido. El recorrido real de R29
amplía el ayudante QTest de R27 para teclear controles numéricos y materiales
editables; no modifica la interacción del producto ni al anfitrión.

### D1: designación de elementos que atraviesan niveles

`level_layers.target_available` comprueba el tramo vertical y el estado nativo
de la categoría en la planta activa. Si todavía no existe esa capa, consulta
el estado que heredaría al crearla; comparte `_estado_capa_nueva` con
`RouteLevels`. Consultar no crea capas ni modifica el dibujo. Una categoría
ya existente conserva sus estados propios.

Los estados mixtos se resuelven igual que en la creación: solo un apagado,
una inutilización o un bloqueo comunes imponen ese estado a la categoría
nueva. Sin capas de la planta, se heredan los de la categoría base si existe.
`test_d1_designacion_niveles.py` comprueba pilares y particiones que nacen
más abajo, los límites verticales y las restricciones nativas de capa.

### D1: ancho visible al convertir una referencia de puerta

La ficha obtiene el ancho de una puerta plana de `openings.door_width`,
el mismo cálculo de hojas y cerco que usa `normalizar_carpinteria`.
`reference_changed` consulta el modo anterior a la señal: el selector ya
contiene el modo nuevo cuando se ejecuta. Para una carpintería curva o una
ventana utiliza el campo de ancho. La conversión sigue delegada en
`span_of` y `measure_of`, sin duplicar geometría.

La conversión también utiliza la cara seleccionada en la ficha de edición;
cuando no hay control de posición, conserva la cara del registro.
`test_d1_cara_carpinteria.py` cambia ambas caras sobre arcos de los dos
sentidos y verifica la medida sobre el radio de la referencia elegida.

### Cotas: constructor público de la orden nativa

`cotas.dimension_commands` usa `core.actions.AddDimensionCommand(factory)`,
el constructor público documentado de la orden de IngeCAD 0.8.0. La
fábrica entrega la cota de ezdxf con sus anulaciones antes del renderizado.
No se lee ni se sustituye `_factory` ni otro atributo interno del anfitrión.
La distancia firmada se obtiene proyectando el punto de posición sobre la
normal del segmento; no se redondean sus puntos.

La orden nativa conserva la capa, el bloque gráfico y Deshacer/Rehacer;
solo se crea un bloque de cota por ejecución y no se cambia el estilo
compartido. `test_cotas_api_publica.py` prueba la misma operación con una
orden que solo expone el contrato público, en dos orientaciones y con las
dos precisiones. No hace falta proponer ni modificar una API de IngeCAD
para este caso.

### D1: ficha propia de forjado por doble clic

`arq_properties.editar_propiedades` concentra la elección de ficha y la
misma transacción que usa PROPIEDADESARQ. El doble clic sobre un forjado
reutiliza esta función: lee el modelo completo con `slabs.read`, conserva
contorno, huecos e identidad y aplica `slab_tools.edit_change`. Cancelar
no crea una orden de dibujo. El ensayo abre la ficha real y comprueba su
edición y Deshacer/Rehacer, sin duplicar validadores ni regeneradores.

El doble clic distingue también los armarios de las otras carpinterías.
Abre `cabinets.form` con el modelo completo mediante la misma función, sin
convertirlo en una puerta ni iniciar CARPINTERIA. Las pruebas cubren cuerpo
y símbolo, modos adosado y nicho, cancelación, conservación de todos los
campos existentes y Deshacer/Rehacer. La ficha podrá incorporar «Frente en
partición» sin añadir otro recorrido de edición; esa función la integra
Claude y no se implementa en este cambio.

### D1: desfase real del pilar vinculado a ejes

Al actualizar sin un gesto previo de ejes, RegenerateGrid obtiene el
desfase del centro reconciliado mediante current_link. Una transformación
nativa del pilar ya no se pierde por leer su desfase antiguo. Al mover
los ejes se conserva el cálculo sobre su estado anterior, para que los
pilares los sigan. El índice de ejes se reutiliza en current_link, sin
recorrer el dibujo por cada pilar. Los ensayos usan las órdenes nativas
y los reactores públicos de IngeCAD 0.8.0, incluidas rejillas giradas.

Para integrar E, el criterio vigente sustituye al preliminar del núcleo:
la geometría determina el exterior, con anulación cara_exterior por muro;
los nuevos tipos de envolvente se ordenan exterior-interior y los tipos
sin campo de orden conservan su significado con aviso. Los materiales
se clasifican por catálogo, sin deducir su tipo del nombre. Véase
docs/REVISION_EXTERNA_D1_2026-11-24.md.

### R29-E: lado exterior geométrico

`geom.spaces.external_walls(..., con_lados=True)` devuelve el lado
izquierdo o derecho de las caras expuestas. Si ambas están expuestas, el
resultado es indeterminado. La llamada sin ese argumento conserva el
conjunto de identificadores. Los componentes interiores aislados no se
confunden con el contorno del edificio.

Las regiones exteriores declaradas se reciben con `exteriores`: incluyen
patios y espacios exteriores cubiertos, con sus islas. Las sondas salen
de las caras reales de los polígonos y usan la normal local del muro,
también en curvas. Un extremo expuesto no decide por sí solo el lado.
Los ensayos comprueban ambas referencias de cara y sentidos de dibujo,
particiones interiores aisladas, patios, porches y muros curvos.

### R29-E: catálogo constructivo y posición del aislamiento

`capas_envolvente.py` separa `clase_constructiva` de las propiedades térmicas
del catálogo. Las clases son aislante, fábrica/hoja, revestimiento,
trasdosado y cámara. Un material sin clasificación impide resolver el
automático. No se infieren clases por nombre, grupo o conductividad.

`aislamiento` distingue exterior, cámara e interior por las hojas a ambos
lados de la capa aislante. Los casos sin una posición única generan aviso.
`colocar` obtiene intervalos físicos de cada capa desde la cara exterior
resuelta, respetando la referencia geométrica del muro. No reinterpreta
un tipo antiguo sin orden.

El núcleo de `recubrimientos_pilar` recibe explícitamente catálogo y lados
resueltos. Solo aplica aislamiento automático interior o de cámara. El
contacto se comprueba en geometría y altura, no por igualdad de nombres de
planta. Los modos manuales conservan su definición. La conexión con las
fichas, la regeneración y las piezas exportadas usa ese mismo núcleo.

### R29-E: orden del tipo y cara exterior del muro

Los tipos nuevos de envolvente se crean con `orden_capas=exterior-interior`;
los de partición, con `cara-dibujada`. Normalizar un tipo guardado sin el
campo no lo añade. Las fichas y -TIPOSMURO permiten revisar el orden y el
CSV lo conserva en una cuarta columna; un CSV sin orden no se reinterpreta.

`cara_exterior` se guarda por muro: auto, izquierda o derecha. La ficha y
las preguntas de texto comparten la validación con creación, edición y
propuestas de cambio. La simetría intercambia las caras explícitas para
conservar la cara física; auto se vuelve a resolver por geometría. Las
referencias, las identidades y Deshacer/Rehacer siguen sus órdenes nativas.

El módulo puro capas_envolvente se copia al construir la extensión porque
la validación de muros también se usa allí. No importa ningún anfitrión.

### R29-E: colocación exportada y revisión de solo lectura

`capas_envolvente.lados_del_modelo` combina las franjas verticales del
mismo resultado geométrico que usa el contrato. Los recintos exteriores
cubiertos o descubiertos aportan sus regiones; no se deducen del nombre.
Si un muro expone caras distintas en distintas franjas, su lado único
queda indeterminado.

`exchange.wall_type_data` conserva orden y anulación, y añade a params el
lado resuelto y los intervalos físicos `capas_colocadas`. Los nombres y
espesores del conjunto material siguen sin alterarse. No coloca capas
con un lado indeterminado ni reinterpreta tipos sin orden. ARQVALIDAR
comparte las mismas reglas y deduplica el aviso del tipo sin regrabarlo.
La situación «exterior descubierto» representa el patio explícito y no
computa superficie útil; no se etiqueta un recinto por su texto libre.

Estos datos conservan la colocación de origen. El escritor IFC del
anfitrión sigue siendo experimental y no se afirma que materialice todos
los intervalos ni las relaciones de material. Los recubrimientos del pilar
ya viajan como sólidos separados; el escritor IFC vigente aún no conserva
su superficie expuesta ni la relación con el pilar. La prueba de cadena
registra esos límites sin presentarlos como una medición IFC certificada.

Leer una fórmula de capas no permite saber si pertenece a un tipo nuevo
o a uno anterior. `parse_type` conserva ese hecho; la acción de crear
un tipo añade su orden, no el analizador de texto. Así, copiar una fórmula
no reinterpreta el tipo y la exportación/importación conserva su estado.

La herramienta MURO copia los controles de colocación desde la ficha y
al retomar un modelo con Crear similar mediante `datos_de_colocacion`. No
copia identidades ni resultados derivados del tramo anterior. La prueba
de ventana detecta la diferencia entre mostrar la selección en la ficha
y conservarla realmente en el nuevo registro.

### Avisos de recubrimiento en la regeneración (R29-E)

`read_model` conserva todos los avisos y permite recoger por separado los que
proceden del recubrimiento. `UNIONESARQ` y `ARQVALIDAR` usan el mismo filtro de
presentación de `recubrimientos_pilar`: fuera del perfil térmico se omiten los
avisos de aislamiento. El interior indeterminado sigue avisándose porque impide
resolver la partición en Planos 2D. No se filtran los problemas de sincronización
CAD ni se cambia el contrato o la geometría según el perfil.

### R29-F: seleccionar objetos y colocar puntos

`entity_picker` solo debe inhibir las referencias mientras se designa un objeto.
En MUROPARALELO, elegir la línea base conserva el cursor libre; elegir el lado,
el cuerpo o el lado de otra paralela reutiliza el rastreo nativo. No se añaden
puntos o líneas auxiliares al dibujo ni se sustituye el controlador de IngeCAD.
La prueba `ventana_otrack_r29.py` pausa el cursor sobre un extremo, pulsa F11,
muestra la guía y observa el punto que recibe la herramienta mediante un clic.
Las fichas se aceptan por su botón real y la prueba reactiva la ventana antes
del atajo, porque el foco puede quedar en la ficha que acaba de cerrarse.

ESTIRAMURO y PIVOTAMURO comparten la distinción: designar el muro mantiene
selección de objetos; con un muro elegido, el nuevo extremo pasa por las
referencias nativas. La geometría y la edición conservan sus órdenes originales.

CARPINTERIA y ARMARIOBIM colocan una jamba o un frente a partir de un punto,
aunque ese mismo clic determine el muro. Usan el punto resuelto por IngeCAD,
como MURO y PILAR; no deben marcar toda su interacción como selección pura.
La búsqueda del muro, los identificadores y las órdenes de creación se conservan.

MOVERCARP conserva la selección libre de la carpintería y admite referencias
nativas después de elegirla. El cambio no sustituye el cálculo del desplazamiento,
la identidad del vano, su muro anfitrión ni la transacción de Deshacer.

La verificación final recorre caras y ejes por separado en once órdenes,
incluida PIVOTAMURO. Inicializa el catálogo de niveles de la semilla antes de
crear sus elementos y espera la preparación asíncrona de las referencias.
Completa cada operación y comprueba un Deshacer/Rehacer exacto, identidades
y referencias a muro y nivel. En X11 captura la pantalla con `QScreen.grabWindow`:
`QWidget.grab` sobre la vista OpenGL no conserva su superposición de guía.
La prueba gráfica exige trazos naranjas y huecos sobre la alineación capturada;
Qt offscreen comprueba el punto y el modelo, sin declarar una captura GL válida.
Los ejes son entidades DXF reales que el motor actual ya indexa: no se añade
un proveedor paralelo. Véase `docs/R29_RASTREO_REFERENCIAS.md`.

### R29-H: diagnóstico de solo lectura

`diagnostico.recoger` reúne versiones, elementos por tipo y nivel, parámetros,
memorias y el resultado de `quality.audit_architecture`. `texto` se comparte
entre el cuadro y `-ARQDIAG`; Copiar utiliza exactamente ese texto. La variante
con guion no construye cuadros ni selectores. No se ejecutan órdenes ni se
escriben valores iniciales para obtener el informe. Los errores de una sección
se muestran sin impedir la lectura de las demás ni dar por limpio el modelo.

`memoria_plano.revision_planos` concentra las comprobaciones que ya hacía
`avisos`; ARQVALIDAR conserva sus mensajes y el diagnóstico conoce el estado de
cada plano. No se copia la regla de vigencia de la memoria en otra función.
Los portadores arquitectónicos se cuentan una vez; símbolos, cotas, rótulos y
otras representaciones derivadas no multiplican el número de elementos.
Un nivel no registrado se identifica como tal y no se asigna a la planta activa.

La extensión de IngeTrazo se busca en su carpeta de complementos del usuario,
según la ubicación de `core.extensions.user_plugins_dir` de IngeTrazo 0.6.3.2.
Se leen sus constantes con AST; nunca se importa su núcleo ni se activa la
extensión. Si no se localiza allí, el informe permite que exista en otra ruta.
La información de la extensión se ofrece a partir de Modelo BIM y los usos
normativos solo en Modelo Térmico, mediante `perfiles.incluye`. No hay un selector
general de normativa guardado: el diagnóstico lo dice y no inventa una norma.
El perfil solo cambia la información ofrecida; el dibujo conserva sus datos.
Pruebas: `test_r29_h_diagnostico.py`, incluida paridad del portapapeles y modelo
sin modificaciones, con casos de catálogo o metadatos que no se puedan leer.

Para las carpinterías, el nivel se obtiene con `level_layers.opening_level`,
como en la memoria y el contrato: depende de su cota efectiva y no solo del
nivel base del muro. Un muro que atraviesa dos plantas puede contener huecos
de ambas. Un anfitrión ausente o con identidad duplicada no se elige al azar.

### R29-I: esquemas de AYUDAARQ

`ayuda_esquemas.py` crea documentos e historiales propios, con entradas
sintéticas pequeñas. Reutiliza las fábricas de muros, pilares, huecos y forjados,
las operaciones geométricas de dibujo, los editores de tramos y unión, el motor
de recintos y las órdenes de cotas, memoria y superficies. No ejecuta los
arranques interactivos de creación: podrían consumir una ficha pendiente de
doble clic o alterar la última distancia del usuario. Los editores que necesitan
una designación reciben una entidad del propio ejemplo. No se pasa el contexto
del dibujo abierto ni se importan pruebas desde el producto.

`ayuda_panel.py` pinta las entidades DXF resultantes y los clics numerados.
El gris discontinuo indica el estado anterior. Las curvas se aplanan solo para
la pantalla; no se sustituyen las curvas del modelo. Las cotas y tablas se
obtienen de sus generadores habituales. Los ejemplos se generan al elegir la
orden y se conservan en la instancia del cuadro, por orden y perfil. Si falla
uno, la ayuda muestra el error y conserva las instrucciones de texto.

La tabla `SECCIONES` sigue siendo el inventario único de órdenes. Las órdenes
con texto compartido tienen hojas separadas en el árbol para poder elegir su
propio resultado. `secciones_visibles` usa `perfiles.disponible`, que consulta
`incluye`, tanto en la ficha como en el texto; `ordenes()` conserva el inventario
completo para comprobar el registro, incluidas las órdenes de otros perfiles.
Las órdenes sin esquema se identifican como tales y no heredan el dibujo anterior.
Pruebas: `test_r29_i_ayuda_esquemas.py` comprueba las 25 operaciones y el aislamiento
del dibujo, las preselecciones y los valores recordados; `test_r29_i_ventana.py`
recorre las 25 órdenes mediante clics en la ventana real de IngeCAD.
El panel respeta el ancho de párrafo, el anclaje y el giro de los textos DXF;
no aumenta artificialmente las letras de una tabla hasta solaparlas. La rueda
amplía alrededor del cursor, el arrastre desplaza y el doble clic encaja. Esto
permite leer las tablas y fichas conservando su disposición real.

### MEMORIACARP: información térmica según el perfil

La leyenda de la ficha dibujada consulta `perfiles.incluye(perfil_activo(), TERMICO)`
para añadir la transmitancia. En Planos 2D y Modelo BIM se conserva la superficie
del hueco y se omite U, incluido el texto «sin datos». No se cambia la fila
calculada ni se retiran propiedades de sus elementos. La prueba de los tres
perfiles es `test_memoria_perfiles_texto.py`; fallaba en Planos 2D y Modelo BIM.

### R29-J: palabras reservadas de referencia a objetos

`tests/opciones_reservadas_r29.py` obtiene los nombres y sus prolongaciones del
`core.osnap` instalado y contrasta cada palabra con `override_from_text`.
No se añade una tabla alternativa al producto ni se cambia el anfitrión.
El inventario lee las listas de opciones de todos los módulos superiores de
Arquitectura y los alias literales de `on_option` y `_set`, incluidos los
módulos de variantes. Comprueba que los módulos de todas las herramientas
registradas entren en ese recorrido. Otra pasada responde las fichas de texto
para revisar también sus listas calculadas, sin abrir dibujos externos.

`test_r29_j_palabras_reservadas.py` prueba la detección inyectando abreviaturas,
nombres ingleses completos, prolongaciones y alias ocultos. Las letras de una
tecla y palabras españolas como Interior, Exterior, Centro y Origen se conservan:
son distintas de INT, EXT, CEN y ORI. Los nombres libres de elementos y materiales
no se convierten en opciones reservadas. La auditoría de esta base no exige
renombrar ninguna opción anunciada ni alias literal. C-17 no se comunica.

### R29-K: propuesta del detector de líneas

`vendor/walldetect.py` conserva el detector original y nuestras mejoras locales,
con el cuerpo limpio idéntico al de la propuesta contra cad2ingetrazo `b5f7989`.
Se mantienen GPL-3.0-or-later y la atribución original. Este módulo de terceros
conserva el inglés para que su autor pueda revisarlo; la cabecera del plugin
explica su procedencia. La propuesta no implica aprobación del autor ni envío.

La limpieza separa las instrucciones encadenadas y limita el código a 100 columnas,
sin modificar sus operaciones. La comparación del AST, omitiendo únicamente las
cadenas de documentación, verifica que coincide con la copia local anterior.
Los adaptadores opcionales `gap_reader` y `gap_adjust` mantienen sus contratos;
las llamadas posicionales existentes no cambian. La geometría ajustada de las
jambas se conserva también en los intervalos sólidos usados para separar huecos.

`tests/walldetect_drafting_cases.py` es la misma batería autónoma de la propuesta.
Su nombre evita una segunda colección en la batería general; se ejecuta por
`test_r29_k_walldetect.py` en otro proceso y sin rutas de los anfitriones.
Las pruebas comparativas sobre el original detectan ocho mejoras; los otros
cuatro casos verifican las llamadas existentes, la reserva por ancho y que no
se alteren las listas de entrada. Las figuras usan solo sus líneas sintéticas.

### R31: copias nativas y Rehacer

El punto de enganche es `PluginSpec.reactors`, público en IngeCAD 0.8.0:
`before(document)` toma el estado y `react(document, state)` devuelve la
regeneración que History incorpora al mismo paso de Deshacer. Los avisos
`on_copy` y `on_paste` corresponden al portapapeles; no son notificaciones de
COPIA, SIMETRÍA o MATRIZ. No hace falta añadir una API al anfitrión.

Las primeras copias ya se regularizaban. El fallo aparece al rehacer: las
órdenes nativas destruyen sus copias al deshacer y las crean de nuevo con
otros manejadores. El diario anterior retenía ejes o caras destruidos.
`SyncCommand` solo reemplaza ese diario cuando detecta referencias destruidas.
Conserva las identidades BIM por la huella exacta de entrada y usa colas para
huellas repetidas, sin redondear geometría. Los manejadores CAD pueden cambiar;
las identidades BIM de las copias y las de los originales se mantienen.
Los dibujos generados del diario sustituido se eliminan solo si están sueltos.

La regeneración recibe esas identidades antes de escribir los registros y
derivar caras y vínculos. No se modifica la capa de categoría/nivel para
ocultar el eje, que sigue invisible en su capa. No se agrupa en cada redibujado:
el reactor solo actúa cuando cambia un portador arquitectónico.
Pruebas: `test_r31_copias_grupos.py`, con ciclos, categorías, niveles, cantidades,
simetría curva y comprobación de que las caras obsoletas no se acumulan.

BORRA guarda referencias a los objetos de grupo para restituir sus miembros al
deshacer. La regeneración vacía y reutiliza esos objetos, en vez de destruirlos:
restaurar solo el nombre o el manejador no conserva la referencia que espera la
orden nativa. Los grupos sin miembros se separan del diccionario `ACAD_GROUP`
mediante la API pública de ezdxf; el diario los conserva y los vuelve a enlazar
antes de que BORRA restaure sus miembros. Así no quedan grupos vacíos ofrecidos
en el dibujo ni se pierde el eje al deshacer un borrado por su cara.
`test_r31_borrado_grupos.py` lo comprueba con muros rectos y curvos, guardado,
recarga, auditoría DXF y tres ciclos de Deshacer/Rehacer.

### R34: subestructura desde los paños de cubierta

`cubiertas_estructura.py` despieza la solución única con las incidencias y los
ejes (s,d) de R33. La receta persiste en la cubierta; `resolver` asigna las
identidades y la lectura no las inventa. Cada barra se identifica por referencias
fuente y estación, sin proximidad ni redondeo. Las incidencias son conjuntos:
su canonicalización mantiene los UUID al remapear copias y al Rehacer. La
referencia lateral de vértices conserva la imagen de la retícula en simetrías.

`geom/barras.py` adapta la convención de marco perpendicular y el cierre de
OpenTrace BIM, `OpenTrace_BIM/beam_model.py`, blob
`64fecde211b4b4ce18136d0915b34e1b0546293f`, GPL-3.0-or-later. Se conserva el
crédito del README a Leandro Lopes; el módulo original no identifica otro
titular. MyHouse se estudió sin copiar código. Procedencia y decisión completa
en `docs/ESTRUCTURA_CUBIERTA_R34.md` y en el manifiesto de entrega.

`cubiertas_estructura_cad.py` comparte la definición entre ejes, contrato,
cuadro y CSV. Las secciones son normales al eje y se colocan enteras bajo el
intradós. Las cantidades son brutas por pieza, sin descontar encuentros.
El cuadro y CSV incluyen las longitudes de aristas de R33, distinguiendo
aristas de barras para no sumarlas como piezas. Los perfiles regulan campos
ofrecidos; los datos ocultos y el contrato se conservan. Las variantes gráfica
y textual comparten campos, normalización y transacción de cubierta.

Las pruebas `test_r34_estructura_*` cubren geometría analítica, sólido, UUID,
copias nativas, historial, DXF, cuadro, CSV y perfiles. Los controles públicos
pueden ejecutarse sobre la base sin importar módulos nuevos: fallan por las
órdenes e identidades ausentes, no por errores de preparación. Los recorridos
`ventana_estructura_r34.py` y `ventana_estructura_3d_r34.py` usan modelos propios
generados por `scripts/generar_estructura_r34.py`, sin planos privados.

### R35: pluviales desde la solución de cubierta

`pluviales_hs5.py` transcribe las tablas oficiales 4.6, 4.7 y 4.8 del DB-HS 5.
Los preajustes A–E del encargo no se confunden con las zonas del apéndice B.
La procedencia del documento, las unidades y los límites están en
`docs/PLUVIALES_R35.md`. No se porta el código aportado cuya versión 13 fue
retirada por el propietario. No hay dependencias de producto nuevas.

`geom/tributarias.py` recorta las características de máxima pendiente y resta
las sombras de salidas previas en paños no convexos. Los quiebros transmiten
el área; las limahoyas tienen recogida propia sin duplicarla en el alero.
`cubiertas_pluviales.py` dimensiona cada subdivisión por su área real, conserva
UUID por referencias y estaciones, y sella la receta solo al resolver la fuente.
La unión geométrica de nudos no se usa para emparejar identidades por proximidad.

`cubiertas_pluviales_cad.py` comparte piezas y cantidades entre planta, cuadro,
CSV y contrato. Los rótulos C1… son presentación; el CSV conserva referencias
semánticas. `geom/pluviales.py` genera pared material, no un cilindro macizo.
Las variantes gráfica y de texto comparten campos, normalización y transacción;
los perfiles solo regulan lo ofrecido y conservan los datos ocultos.

Las pruebas R35 incluyen tablas completas, áreas analíticas, U, quiebros,
patio, limahoya cerrada, persistencia, perfiles y operaciones nativas. La cadena
IGZ/IFC verifica conservación de datos en IGZ y registra la omisión de propiedades
de proxies del escritor actual; no se identifica validación EXPRESS con
conservación de información. El caso se entrega para Claude, sin comunicaciones.

### R43: cierre de producto

El alcance de la comprobación previa procede de `estructura_calculo.ALCANCE`.
La consola, la ficha, el cuadro derivado y las filas de comprobación del CSV
usan ese mismo texto: los estados por grupo no certifican el DB-SE completo.
No se amplía el cálculo resistente ni se alteran sus resultados.

El aviso de recintos duplicados compara contornos y cotas directamente con
`geom.soldadura.TOLERANCIA`, por coordenada. No redondea claves ni encadena
coincidencias entre representantes. Admite cambiar el primer vértice y el
sentido del recorrido; no altera el contorno ni el motor de encuentros.

El arnés extendido R43 reutiliza `aceptacion_planos2d.comprobar_deshacer`: no
reduce la comparación al contrato. Comprueba generación, edición, cuadro y
retirada de subestructura y pluviales, la configuración y asignación resistente,
y la edición de cubierta con ambos derivados presentes. Se fuerza Modelo BIM;
FORJADO y creación de CUBIERTAARQ conservan sus recorridos existentes de R40.

`scripts/comprobar_paquete.py` valida el manifiesto de las copias generadas
y carga el plugin y la extensión en procesos aislados, desde el ZIP extraído,
con cada anfitrión separado. La CI construye el ZIP con `empaquetar.py`, fija
las dos versiones objetivo y ejecuta explícitamente las dos cadenas IFC,
rechazando omisiones. No instala importadores de formatos ajenos a la prueba.
El paquete conserva `.coveragerc` y el flujo para poder repetir las pruebas.
La configuración de cobertura se recupera de las fuentes entregadas antes
de R43; el flujo CI se propone para revisión porque no venía en el ZIP .39.

### R44 — creación y recursos transitorios

`respaldo_creacion.py` conserva, solo mientras se ejecuta una orden, la pertenencia
al espacio modelo, capas, grupos y recursos existentes. Si una fábrica falla
antes de devolver su entidad, limpia también lo que no alcanzó a registrar en
su diario. No sustituye los diarios de edición ni guarda otro modelo.
Las secuencias de creación usan `SafeArchitecturalCommand`, también en las
fábricas diferidas, para deshacer los miembros ya aplicados antes de limpiar
los recursos. Solo se emplean operaciones públicas del documento y del historial.

El reactor compara los marcos brutos anterior y posterior de la misma orden
(`frame.marco_relativo`). La coincidencia de dos vértices no permite decidir
si hubo reflexión: una simetría sobre el propio eje cambia las caras, la
curvatura y la carpintería aunque no mueva esos extremos. Los marcos de la
operación son transitorios y no constituyen otra fuente de geometría.

Al deshacer una reflexión con normal local restaurada a +Z se repone también
el marco XDATA anterior: el núcleo recupera los vértices de esa entidad sin
invertir su XDATA. Para las transformaciones que sí se deshacen mediante la
matriz inversa se conserva el marco posterior hasta esa inversión. Las pruebas
comparan las identidades y XDATA exactamente; admiten 1e-9 m en coordenadas
calculadas por la transformación nativa, sin redondearlas ni generar claves.

### R45 — contrato de entrada por ejes

`plantagen_lectura.py` valida el JSON y normaliza las magnitudes a metros antes
 de tocar el documento. Los avisos identifican el registro omitido. `center_s`
es el centro del hueco: su inicio se obtiene restando la mitad del ancho.

`plantagen_modelo.py` conserva la procedencia y prepara las fases sobre las
órdenes existentes. `ElementoConOrigen` escribe los metadatos con `_xdata`, sin
sustituir la fábrica del anfitrión. La identidad `PG-` depende del id de origen,
no de coordenadas. Solo se sustituyen entidades con `origen="plantagen"`;
un prefijo parecido en un elemento manual no autoriza a borrarlo.

`importar_plantagen.py` agrupa catálogo, sustitución y creación con
`SafeArchitecturalCommand` y `apply_architectural_change`. Se conservan los
niveles existentes y su activo; las cotas del contrato son las cotas reales de
los elementos. No se convierte el dibujo de unidades ni se desplaza otro nivel.

`plantagen_elementos.py` prepara separaciones virtuales, huecos y recintos con
`particiones_virtuales.create`, `create_opening`, `space_at` y `create_space`.
La geometría por bandas se calcula una vez para preparar los recintos; las caras
finales se regeneran por el flujo arquitectónico normal. Las superficies del
JSON son informativas: las áreas y los volúmenes proceden del recinto calculado.

El booleano `cara_exterior` del contrato no identifica izquierda/derecha. Se
conserva como `exterior_origen`; el lado de la envolvente se resuelve por geometría.
La convención confirmada para `mano` y `sentido_apertura` está documentada en
`docs/IMPORTAR_PLANTAGEN.md`: izquierda/derecha se refieren siempre al eje
dirigido, para fachadas y particiones. Dentro corresponde a `side=+1` y fuera a
`side=-1`; mano izquierda a `hinge=0` y derecha a `hinge=1`. El productor aporta
esos valores respecto a su propio eje y el importador los aplica literalmente.

## R47 — Huecos DB-HE 1 en el perfil térmico

`he_huecos.py` valida prestaciones declaradas y devuelve resultados separados
para Uh, aire y objetivo solar. Las tablas y el contraste de fuentes oficiales
están documentados en [R47_HUECOS_DBHE.md](R47_HUECOS_DBHE.md). Una zona
desconocida no se convierte en C. No se certifica el qsol,jul del edificio
mediante un límite g por hueco.

`he_envolvente.py` adapta el modelo leído por `exchange.read_model`, los lados
exteriores de `capas_envolvente` y los vidrios de `openings.carpentry_parts`.
La medición del retranqueo no toma el lado de apertura como exterior físico.
También compone el CSV de muros, cubiertas y huecos, con `escritura.abrir_atomico`.

`he_fichas.py` define controles y preguntas comunes dentro de las fichas
existentes; no introduce otra ventana. Los campos opcionales conservan `None`
cuando faltan datos y admiten `sin_fijar` por texto. `openings.V3_KEYS` incluye
las prestaciones; `architectural_v10.edit_opening` permite retirarlas sin
confundir `None` con «conservar el valor anterior».

Los perfiles solo cambian lo que se ofrece: Planos 2D no muestra estos controles
y mantiene los datos del registro y de `ARQUITECTURA_PARAMETROS`. La zona,
severidad y objetivo se configuran por los mecanismos ya existentes, con
Deshacer/Rehacer y persistencia DXF. `PUBLICADOS` no cambia.

`bundle_roundtrip.py` incorpora `he_huecos.py`, `higrotermia.py` y
`biblioteca_termica.py`, para que la validación y el cálculo compartidos tengan
sus dependencias completas. Ninguno importa el anfitrión al cargarse.
`tests/test_r47_*` comprueba las tablas, el rechazo de datos desconocidos,
los perfiles, la persistencia, las dos interfaces y el CSV.
`tests/ventana_huecos_r47.py` documenta el recorrido nativo con datos sintéticos.


### Biblioteca paramétrica R49 (propuesta sobre v1.48.47)

- `muebles_catalogo.py` conserva los identificadores previos y valida medidas,
  alto, clasificación, condición solo 2D y cuatro esquinas de suelo. `muebles_tipos.py`
  contiene ampliaciones genéricas, sin marcas ni datos compartidos mutables.
- `muebles_trazos.py` rehace tanto las piezas previas como las nuevas con un
  trazador común. `simbolo` y `contorno` usan el mismo anclaje; no desplazar solo
  la vista previa o solo el INSERT. Las huellas en L conservan su entrante.
- `muebles_miniaturas.py` dibuja el símbolo y un aspa de interfaz; la marca nunca
  pertenece a la definición CAD. La galería no usa imágenes de terceros.
- La cantidad de módulos/sillas se fija en la inserción para que ESCALA conserve
  exactamente lo que transforma IngeCAD. No regenerar por redondeo ni por índice.
- `muebles_auto.py` planifica sin mutar y agrupa las creaciones en
  `SafeArchitecturalCommand`; reserva cajas conservadoras de barridos y respeta
  contornos, islas y otros muebles. Las omisiones se informan, no se disimulan.
- Las 14 ayudas con alto cero son solo 2D. La biblioteca física genera sólidos desde `muebles_piezas` y `muebles_modelo`,
  cuya unión por bandas evita duplicar volúmenes. Las vistas consumen el contrato.
  En el anfitrión vigente se usan proxies explícitos con la intención IFC conservada. No dar por
  implementado el soporte de IngeTrazo por aparecer una etiqueta de clase.
- Fusión de puertas: conservar el símbolo v1.48.47 y añadir los tapajuntas y las
  manillas desde `openings.carpentry_parts`. La interior no se copia del v9.1
  incorrecto. Probar las dos manos, lados y giros, incluida la identidad del dibujo base.

- `muebles_frentes.py` define los paneles y tiradores frontales en medidas reales.
  Planta, modelo y vistas comparten sus perfiles. `detalle_escala` registra la
  transformación CAD del detalle; editar medidas no equivale a estirar herrajes.
- La cota del INSERT es el suelo de su `level_id`; `base` es la base del cuerpo
  y `level_offset` su montaje. La reconciliación y los comandos de regeneración
  restauran el suelo sin romper el marco anterior que necesita el Deshacer nativo.
  NIVELASIGNAR y el cambio de elevación conservan el montaje. No añadir capas
  ni estados de planta paralelos a `levels` y `level_layers`.

- Las miniaturas axonométricas rellenan las caras, pero sus aristas visibles
  se calculan con `geom.vistas`: ordenar por profundidad media puede tapar un
  tirador delantero con un panel más alto. Los modelos en L se comprueban
  contra la huella cóncava, no solo contra su rectángulo envolvente.

### R53 parcial 01: pendiente, ficha y representación de cubierta

`pendientes.py` distingue el texto humano del valor canónico m/m. El texto sin
sufijo es siempre porcentaje; Intro no vuelve a interpretar el valor almacenado.
`cubiertas_esquema.py` dibuja una figura propia, con una sección analítica de los
planos y anillos de la solución. No importa un motor del LISP ni crea otra fuente.

`cubiertas_ficha` conserva la validación común para ficha y línea, organiza los
controles por pestañas y consulta el mismo modelo para la figura. CUBEDIT reutiliza
esa ficha y la transacción existente; CUBCSV reutiliza el cuadro calculado y su
escritura atómica. Sus variantes de línea no abren diálogos ni selectores.

`cubiertas_representacion` y `cubiertas_representacion_cad` son la base de Claude.
Se amplían, sin duplicarlas: los derivados se sustituyen al regenerar y sus cotas
suman nivel y desfase. Los perfiles filtran la oferta del trazado de pluviales,
nunca sus datos físicos. La mano y el lado de las manillas y las caras efectivas
de tapajuntas pertenecen al motor común; la memoria consume esa definición.

Alcance real, reservas y flujo en [R53](r53/INFORME_R53_PARCIAL_01.md) y
[uso de cubierta](r53/USO_CUBIERTA.md). El parcial no cierra A002, A005, B2, B6
ni B7; la tabla de alcance distingue lo ya verificado de la continuación.


### R53 parcial 02: alturas reales, figura de niveles y ampliación del frente

`altura_ficha.py` comparte los controles y campos de línea de muros y pilares;
`wall_constraints.resolve` sigue siendo el único cálculo de altura. La referencia
`slab_underside` exige el UUID de un forjado real del nivel superior; no se busca
por nombre ni se supone un espesor. `niveles_esquema.py` dibuja datos del mismo
resolvedor sin crear entidades. La propuesta de espesor es efímera hasta Aceptar;
`levels.apply` incluye el forjado, los niveles y la regeneración en un Deshacer.

El frente mantiene el copyright (C) 2026 Pesi (pesi3d.de), la procedencia y GPL
«o posterior» de R30. Esta ampliación (algoritmo 1.3+arq.3) conecta frentes de
anillos distintos, resuelve su extinción total simultánea y calcula nodos iniciales
para cotas por lado. No perturba vértices ni redondea identidades. El recorte de
faldones a un dominio convexo reutiliza la geometría existente. La validación
posterior de dominio, solapes y cotas sigue siendo obligatoria. Los patios con
arranques distintos y los contornos cóncavos con desniveles se rechazan por ahora.
Las mejoras se entregan a Claude para revisar su eventual ofrecimiento a los
autores; no se envía ninguna comunicación externa.

Las pruebas nuevas están en `test_r53p02_*.py`, con referencias analíticas. El
comprobador B0 conserva los controles físicos y elimina únicamente su antigua
prohibición de modo automático con arranques distintos. El manual de este parcial
explica la base 1.48.59, su requisito previo y lo que se reserva al parcial 03.

### R53 parcial 03: referencia de rejilla y exportación con unidades coherentes

`rejilla_trazo.py` conserva la referencia lógica y el trazo nativo del mismo eje.
No crea una línea invisible alternativa. `grids.endpoints` es la lectura única
para cruces, pilares, cotas, contrato y reactor; el testigo permite reconstruir
la referencia después de una transformación nativa. El diario conserva puntos
y XDATA exactos al deshacer. No se sustituye ninguna fábrica interna del anfitrión.

`unidades_exportacion.py` convierte una copia profunda, no el original. Su registro
explícito de campos dimensionales distingue longitudes, coordenadas, áreas,
volúmenes y datos adimensionales; al añadir un campo físico hay que declararlo y
probar su conversión. Los DN en mm y las tolerancias SI no son coordenadas del
modelo. Las cantidades se recalculan con exchange, no con otro medidor. El GUID
documental de la copia evita retornos en metros al dibujo original en mm; los UUID
BIM y de los niveles se mantienen, incluso con catálogo inicialmente implícito.
La ficha exige casilla marcada; la variante de línea usa la misma función y un
campo lógico con No predeterminado. No introduce atajos con modificadores.

`pluviales_hs5.CapacidadFueraDeTabla` tipa únicamente el exceso de capacidad.
`cubiertas_pluviales.descriptores` no convierte cualquier ValueError en pendiente.
No hay DN o sección de sustitución ni red parcial que parezca resuelta. El estado
se deriva de nuevo en cada resolución y se persiste en la fuente; las referencias
de la última solución válida se retienen sin dibujar sus piezas mientras el estado
sea pendiente. Ficha, cuadro, CSV y contrato consumen ese mismo cálculo.

Uso y límites en [R53_PARCIAL_03.md](R53_PARCIAL_03.md). Las pruebas están en
`test_r53p03_*.py`, incluyendo transformación y persistencia de rejilla, edición
por lado con pilares, copia completa en mm, errores de entrada y red pendiente.

### Segunda auditoría: propuesta de reparto de pluviales

`pluviales_hs5.proponer_reparto` usa las capacidades de las tablas existentes.
`cubiertas_reparto` divide las tributarias del mismo motor, sin suponer captación
uniforme a lo largo del alero. La aceptación corresponde a una huella de los datos
de la propuesta; no es un permiso permanente para agregar recogidas. Ficha y texto
llaman al mismo configurador y a la transacción existente de cubierta. El módulo
viaja en el paquete compartido y no depende del anfitrión al importarse.
Uso y límites en [AUDITORIA2_PLUVIALES.md](AUDITORIA2_PLUVIALES.md).

### Segunda auditoría: ayuda de partición virtual en la extensión

`arquitectura_bim` amplía la lectura de `virtual_partitions`, sin cambiar el
contrato que escribe `exchange`. `_crear_ayudas_virtuales` concentra su
representación como grupo abierto, sin etiqueta IFC. La identidad y el registro
original quedan en `group.ext`; la definición del modelo conserva la lista.
La edición nativa de la ayuda no recalcula recintos ni implica un retorno.
Véase [AUDITORIA2_PARTICIONES.md](AUDITORIA2_PARTICIONES.md).

### Auditoría 3, Parte 1: definición íntegra al editar y convertir

`wall_tools._props` copia los datos admitidos por `create_wall`, incluyendo
composición y restricciones; las listas se copian profundamente. La división
mantiene identidad del primer tramo y el reanclaje existente de huecos.
`CreacionTexto` sustituye su estado por el normalizado para respetar las claves
que el normalizador elimina. `PilarTool` consume restricciones y recubrimiento
del preset, conservando la creación de otra entidad con posición nueva.
`conversion_plan.Plan.curved_roles` sigue las curvas también a través de
`conversion_ranges`; la creación nunca sustituye su clasificación por un muro
genérico. Véase [AUDITORIA3_PARTE1.md](AUDITORIA3_PARTE1.md).

### Auditoría 3, Parte 2: edición de armarios y selección de cubiertas

`CarpinteriaTool` rechaza armarios antes de sustituir su modelo; `edit_opening`
conserva esa defensa para llamadas genéricas. La edición explícita de un armario
sigue usando la misma API. `cabinets.aplicar_tabla` reutiliza `ajustar_frente`
para resolver el maletero antes de modificar el dibujo; `opening_change` distingue
la altura total resuelta de la altura de puertas que debe poder restaurarse,
mediante el argumento explícito `altura_resuelta` que solo pasa la tabla. No se
deduce ese estado de la mera presencia de `maletero` o `altura_puertas`: también
existen al editar por texto y allí debe respetarse la altura introducida.
La ficha y el reactor conservan su resolvedor existente, sin otro cálculo de techo.

`CubiertaTool` trabaja con la fuente que devuelve `resolve_arch_entity`, no con
la arista derivada, y deduplica por handle. `CubCsvTool` controla el rechazo de
la fuente antes de pedir destino. `PropiedadesTexto` remite las cubiertas a
-CUBEDIT y no las trata como carpinterías. Véase [AUDITORIA3_PARTE2.md](AUDITORIA3_PARTE2.md).

### Auditoría 3, Parte 3: clasificación dimensional y copia en metros

`unidades_exportacion` conserva una sola lista de longitudes, puntos, áreas y
volúmenes. `magnitudes_modelo` la reutiliza y añade excepciones explícitas por
esquema y unidades físicas propias, sin adivinar por el tamaño del valor.
`escalar_datos` consulta esas excepciones y convierte `section_scale` únicamente
cuando existe `catalogue_code`; no altera la ficha nominal del catálogo.
Los módulos son puros y no importan el anfitrión al cargarse.

`campos_sin_clasificar` detecta valores numéricos no declarados en modelos,
configuraciones y catálogo; los booleanos no son magnitudes. Una clave nueva
requiere declaración y prueba. Las unidades propias y los límites del escenario
mm se explican en [AUDITORIA3_PARTE3.md](AUDITORIA3_PARTE3.md).

### Errores de las preguntas por texto

Desde Auditoría 3, parte 4, una entrada corregible se señala mediante
`linea_campos.ErrorValidacionCampo(mensaje, clave=None)`. El cuestionario
repite el campo actual o el indicado por `clave`. Un error operativo de archivo,
dominio o ejecución se informa una vez y cierra la orden; no debe reabrir el
cuestionario con un modelo obsoleto. Las mutaciones conservan las transacciones
arquitectónicas existentes y no deshacen operaciones previas al fallo.

### Guardado de contratos y catálogos

Use `escritura.abrir_atomico(ruta, modo_json=True)` para JSON (UTF-8 sin BOM,
LF). Los CSV mantienen el modo predeterminado. No construya nombres `.tmp`
ad hoc: cada operación reserva su temporal y solo sustituye al cerrar con éxito.
El módulo también forma parte de arq_shared y no importa IngeCAD.

Un catálogo de niveles inválido es un problema de documento (`scope=document`),
no un motivo para omitir el primer handle. La auditoría conserva los datos y
suspende comprobaciones que requieren elevaciones fiables. La exportación exige
restaurar un catálogo válido; no persiste un catálogo de sustitución.

### Mobiliario: marcos y capacidades

En sillas, el perfil ordenado conserva frente, lateral y fondo. Construya
respaldos y soportes en ese marco; una caja X/Y pierde su orientación. El diseño
físico usa metros antes de normalizarlo para la planta; la escala CAD posterior
sigue siendo una transformación del objeto completo.

Use ANCLAJE_PREDETERMINADO para el valor omitido y limites_modulos para habilitar
y validar el control de módulos. No mantenga listas divergentes en ficha y
línea. Los tipos con frente se derivan de su registro, no de otra lista de UI.

### Auditoría 3, Parte 7: esquema y límites de módulos

`esquemas_modelo` declara campos, variantes, argumentos de clonado y magnitudes;
no importa anfitriones. `limpiar` copia y conserva campos desconocidos. No usarlo
para deducir una geometría, cambiar una planta o purgar datos según el perfil.
`faltantes` audita presencia; los motores siguen validando las magnitudes.
El módulo viaja en arq_shared porque lo usa la carpintería compartida.

`legacy_tools` contiene las clases antiguas y `legacy_support` sus operaciones
geométricas y capas. El registro mantiene alias a las mismas clases. Las órdenes
vigentes de muro comparten `wall_operaciones`, sin duplicar transacciones.
Use `propiedades_clonado_muro` para copiar definición; nunca copie identidad o
geometría nueva desde una lista local de cada orden.

Los datos inválidos recuperables se capturan con tipos concretos y se registran
en `incidencias_ejecucion`; ARQDIAG los muestra. El diario es acotado y de sesión,
sin persistencia en el modelo. Un defecto de programación no se convierte en un
resultado vacío. Los detalles de cobertura están en [Parte 7](AUDITORIA3_PARTE7.md).

## Cierre de la auditoría 3: cálculo de recintos compartido

`recintos_modelo.crear_elemento` concentra propiedades y cantidades del recinto;
`superficies_calculo` y `geom.regiones` no importan el anfitrión al cargarse.
`recintos_virtuales.recalcular` prepara una copia validada con los motores del
editor. `_arq_virtuales` deriva mallas mediante `on_document_changed`, sin añadir
órdenes al historial nativo ni sustituir métodos internos. Los módulos nuevos
son código del proyecto bajo GPL-3.0-or-later; no añaden bibliotecas externas.
Detalle de invariantes y límites en `docs/AUDITORIA3_CIERRE.md`.

### Usabilidad, mejora 4: biblioteca y alzado por cara

`muebles_preferencias` guarda solo identificadores de tipos conocidos en un
QSettings propio (`IngeCAD/Arquitectura`). La lectura normaliza preferencias
locales mal formadas; nunca reescribe fuentes BIM. La galería filtra sus mismos
items y miniaturas. La colocación continua es estado de herramienta; pasa de la
ficha por una propiedad Qt, sin entrar en el contrato. Cada inserción usa
`muebles.insertar`, conserva un UUID propio y registra su Undo independiente.

`vistas_cara` valida una LINE `junction_edge` de un único muro y sus offsets
reales. Guarda muro/cara lo-hi/planta/distancia; sigue la normal izquierda del
eje dirigido. Resuelve altura con `wall_constraints`, recorta por las cotas
reales de planta y rechaza propietario ausente, curva, testa o ambigüedad.
`vistas_arq.calcular` sirve a previsualización y dibujo definitivo desde el
mismo contrato y proyector. No hay contratos nuevos ni cálculos del modelo en
cada movimiento de ratón. `geom.vistas.Camara` añade recortes opcionales cercano
y verticales; sus valores por defecto conservan las vistas libres existentes.
`vistas_estado` resuelve la guía actual para detectar obsolescencia y la huella
incluye sus campos solo cuando existen. `vistas_huella` sigue siendo puro y no
importa IngeCAD al viajar a IngeTrazo. Actualizar reutiliza la transacción y
conserva notas independientes; no se sustituye `_factory` ni otra API interna.
Véase [USABILIDAD_ETAPA4](USABILIDAD_ETAPA4.md).

### Perspectiva central — v1.48.87-dev

`geom/perspectiva.py` recibe las caras originales del contrato. La cámara forma
una base derecha/arriba/frente desde observador y objetivo; admite inclinación.
Recorta cada anillo contra el volumen de visión antes de dividir por profundidad.
Proyecta a `x = ancho/2 + focal*s/t`, `y = alto/2 + focal*z/t`,
`profundidad = -focal/t`. La profundidad recíproca es monótona y mantiene planos;
la permutación a XYZ conserva la orientación de las caras. Así se reutiliza el
mismo eliminador de líneas ocultas `geom.vistas`, sin muestrear aristas ni
cambiar la malla física. Se mantienen los huecos y las partes de material.
El módulo puro se incluye automáticamente en las copias literales para la
extensión; no importa IngeCAD ni Qt.

`perspectiva_modelo` resuelve alturas sobre el nivel con identidad persistente.
La definición canónica conserva observador XY (`lado`), objetivo XY y ajustes;
p/q son extremos derivados del plano de imagen, compatibles con el esquema de
vistas. El objetivo explícito evita deriva numérica por promediar repetidamente
los extremos derivados. La base del nivel se resuelve en cada lectura; falta,
null, booleano, campo no finito y doble definición con guía de cara se rechazan.
Los nuevos campos dimensionales figuran en `esquemas_modelo`; ángulo no se escala.

`perspectiva_tools` ofrece la misma clase a ambas órdenes y solo prepara la
proyección al aceptar puntos o ajustes. El ratón desplaza segmentos ya
calculados por `Tool.preview_segments`; `Tool.overlay` dibuja el encuadre en
planta, sin añadir entidades. `vistas_arq` conserva la transacción, grupos,
identidades y limpieza de fallos; la perspectiva añade marco y título sin
cotas métricas. `vistas_estado` selecciona dependencias con ese mismo volumen
y `vistas_huella` incluye la configuración solo cuando existe. Las vistas
ortogonales y su huella conservan el comportamiento anterior.

La ficha muestra ajustes en lectura y reutiliza Actualizar. No duplica la
validación del motor. El cambio de cámara se hace creando otra perspectiva;
no se introduce edición asociativa de objetos desde sus líneas proyectadas.
Véase [USABILIDAD_PERSPECTIVA](USABILIDAD_PERSPECTIVA.md).


### Cotas de selección y carpetas instalables (v1.48.88)

`cotas_seleccion_modelo` lee los paramentos actuales mediante `opening_tools.analyse`
y `openings.free_span`, y las jambas mediante `temp_dims.references`. Dibuja la
cara designada; limita la edición a la intersección útil de ambas caras. No crea
otra geometría ni redondea para comparar. Reutiliza `paleta_arq.preparar_cambio`,
`arq_properties` y las validaciones de creación/edición, con regeneración en una
sola transacción. La firma de edición invalida referencias antiguas.

`cotas_seleccion` integra controles Qt hijos del viewport público de IngeCAD
0.8 y los hooks de selección, documento y regeneración de PluginSpec. No
sustituye métodos ni lee atributos privados del anfitrión. La caché es local a
la selección y se invalida con revisión, selección y capas; mover la vista solo
reproyecta. Un temporizador propiedad de Qt también oculta los controles durante
otras herramientas y al desactivar el plugin. Enter se consume en el editor,
para que no repita la última orden del CAD. La vista es temporal, no persistente.

La morfología se contrastó con `_draw_length_label` y `_draw_dimensions` de
IngeTrazo 0.6.4.2 (commit `65e2ed8`): tipografía destacada, halo claro, líneas
finas y resaltado cálido al escribir. Es una implementación propia de la
presentación Qt; no modifica IngeTrazo ni sus cálculos.

El instalable publica solo `arquitectura_ingecad/` y `arquitectura_ingetrazo/`.
La fuente conserva `arquitectura_ingecad/` e `arquitectura_ingetrazo/`, una copia por programa.
IngeCAD exige que `PluginSpec.id` coincida con la carpeta: el empaquetador genera
una entrada de registro con id `arquitectura_ingecad` y guarda la entrada original
literal en `_plugin.py`. El resto del código se copia sin transformar. El módulo
`identidad_plugin` obtiene el nombre del paquete para su barra y controles.
El verificador carga esas carpetas aisladas con ambos anfitriones; el manifiesto
comprueba por SHA-256 las 58 copias compartidas. Las pruebas se ejecutan desde
el ZIP de fuentes, no desde el instalable.


### Cotas de muros rectos (v1.48.89)

`cotas_muro_modelo` amplía el mismo controlador de selección, sin otra paleta ni
otro motor de edición. Reutiliza `paleta_arq.preparar_cambio`, `reshape_wall`,
la validación de huecos y `ArchitecturalRegeneration`. El extremo inicial se
conserva. Los vecinos coincidentes y sus huecos siguen la operación de agarres.

La longitud usa a/b, que son la línea de referencia dirigida. El espesor usa
caras reales de contornos de propietario inequívoco: se intersectan sus tramos
longitudinales, ya recortados por vanos, y se elige un tramo común. Si no existe,
no se crea un testigo ficticio. Los tipos con capas solo informan el espesor.
No se deduce una medida de una caja XY ni se cambia la referencia del muro.

Antes de aplicar se comparan los contactos entre muros por bandas de altura
con solape físico, no por el nombre del nivel:
`geom.junctions.solve` informa nodos, T a eje/cara y solapes de cruces. Se rechaza
perder un contacto con un muro afectado, sin mover ramales por inferencia. Este
control es propio de la edición directa por cota; las operaciones explícitas de
reorganización del dibujo conservan su flujo. El análisis solo ocurre al medir
el modelo y al aceptar, nunca al mover el ratón o hacer zoom. No se cambia el
motor de encuentros compartido ni se añade código del anfitrión al paquete 3D.
Un muro pasante conserva también sus contactos en plantas superiores. Los
conjuntos de muros activos idénticos se resuelven una sola vez por propuesta.

Los controles generales despachan la familia medida y vuelven a seleccionar sus
contornos nuevos, manteniendo el propietario. Cambio de selección/revisión,
capas, documento o herramienta invalida el editor existente, como en carpintería.
Véase [USABILIDAD_COTAS_MUROS](USABILIDAD_COTAS_MUROS.md).

### Mobiliario por cara y estado de herrajes (v1.48.90)

`vistas_cara.cara_recta` lee la misma cara física para alzados y mobiliario.
`muebles_pared.designar` conserva documento/revisión y obstáculos por franjas
reales de altura de `geom.bands`; `colocar` valida la huella y devuelve la única
transformación que usan preview e inserción. No escribe en el dibujo ni guarda
una restricción: `muebles.insertar` sigue siendo la transacción nativa. Una
inserción propia renueva la guía; otras revisiones requieren designarla de nuevo.
Se permiten referencias bloqueadas, nunca destinos bloqueados. Los vanos solo
delimitan el tramo de la cara elegida; otros muros se comprueban conservadoramente.

La ficha guarda el modo de colocación en propiedades Qt transitorias, no en el
registro BIM. La variante textual no abre diálogos. El símbolo local se conserva
entre movimientos y cambia solo al editar sus parámetros.

`manillas.piezas` conserva `axis` como proyección XY y añade `axis3` para la L real;
las cajas de los brazos no se solapan. Ventana con ángulo cero: palanca vertical;
abierta: palanca longitudinal en el sólido de referencia cerrado y proyección
girada con la hoja. `manillas.tiradores` genera barras de armarios, sin palancas.
`cabinets` traslada cajas y ambos ejes; la carpintería curva lleva la pieza rígida
a la tangente y conserva las secciones de cada cuerpo. El campo interno `role`
`handle` se mantiene para los dos herrajes, con nombre Tirador y hardware_kind
cuando corresponde. Los perfiles no alteran estas geometrías. Memoria v6 y su
igualdad de tipos recogen el estado de la manilla de ventana.

La unión de cajas de herrajes se calcula en coordenadas propias con
`manillas.solido` y se transforma después al muro. Así no se comparan planos
casi coplanares ya rotados en coordenadas UTM. La sección de un herraje
horizontal procede de su frontera unida, sin esquinas internas de cajas.
La altura de accionamiento en memoria se lee del pivote `axis3`, tras validar
la caja, en lugar de tomar el centro de la envolvente de la L vertical.

### Forjados del IVE contrastados con HULC (v1.49.15)

- `catalogo_constructivo` (sin Qt): `equivalente(material, termica)` →
  (nombre del Ministerio, vía «nombre»/«notación»/«tabla», motivo), con
  `_NOTACION`, `_ENTREVIGADOS` y `EQUIVALENCIAS` (escritas, con motivo; no
  se deducen). `interpolacion` da un canto intermedio interpolando la
  resistencia entre los vecinos de la misma serie; no extrapola.
- `contrastar` añade `via`, `motivo` e `interpolado` a cada capa y
  `u_forjado` (las tres `CONDICIONES_FORJADO` del IVE, con la declarada).
  `_resistencia`: Ministerio, interpolación o λ del catálogo, por ese orden.
- `tipo_de_forjado(sol, termica, nombre)` → (tipología de la familia
  «forjado» de `tipologias`, {material que falta: datos o None});
  `material_termico` construye los datos desde la capa del catálogo.
- Orden: `CATALOGOEC tipo FJ…` y `CATALOGOEC forjados [biblioteca]`
  (`_crear_forjados`: `slab_types` con `SetArchitecturalDefaults`, un
  Deshacer, o `tipologias.combinar(..., sustituir=True)`); `_anadir_materiales`
  guarda en la biblioteca térmica solo los que no existen.
- `biblioteca_termica.complementar(bib, ruta)` y `BIBLIOTECAHE complementar`:
  materiales de otro .bdc (CALENER-GT) que falten; prevalece el principal;
  origen en `bib["complementos"]`.
- `tests/test_v14915_forjados_ive` (sintéticos; con `ARQ_CEC_PRUEBA` y
  `ARQ_BDC_PRUEBA`, los ficheros reales reproducen la U declarada).

### Utilidades: FORMATO y SOLAR (v1.49.14)

- El submenú «Parcela y terreno» pasa a «Utilidades» (`__init__._spec_kwargs`),
  con `FORMATO` y `SOLAR` (alias `FP` y `SL`, los nombres de las rutinas LISP
  del usuario que traducen).
- `hojas` (sin Qt): `FORMATOS` (mm), `normalizar`, `papel` (ancho y alto ya
  orientados), `a_dibujo` (mm de papel → m a 1:E), `hoja(datos, punto, giro)`
  con contorno, recuadro UNE-EN ISO 5457 (20/10 mm) y rótulo, `giro_hacia` y
  `resumen`.
- `triangulacion` (sin Qt): `validar` (desigualdad triangular),
  `superficie` (Herón en la forma estable de Kahan), `angulos`,
  `tercer_vertice` (en el plano, sin el SCP de tres puntos de la rutina
  original), `triangulo` (con aviso por debajo de `ANGULO_MINIMO` = 20°),
  `control` (5 cm o 1 %), `giro_legible`, `rotulo_lado` y `baricentro`.
- `utilidades_tools`: `FormatoTool` (ficha `formulario_hoja`, opciones de
  línea, vista previa, giro, varias hojas; opciones recordadas en
  `documento._arq_opciones_hoja`) y `SolarTool` (fases `base`, `origen`,
  `largo`, `direccion`, `l1`, `l2`, `lado`, `control`, `medida`, `total`;
  `entity_picker` solo en `base`; `Deshacer` con `ctx.undo_last`).
  `orden_hoja`, `orden_triangulo` y `orden_total` devuelven
  `SafeArchitecturalCommand` con `parcelario_tools.AsegurarCapa` (que acepta
  ahora un color) y `Entidades`.
- `tests/test_v14912_fases`: el `Status` llega a `IfcWindow`, `IfcSlab` e
  `IfcStair`.

### Menús, niveles, mobiliario, parcela y terreno (v1.49.13)

- Menú (`__init__._spec_kwargs`): submenús «Forjados y cubiertas»,
  «Carpinterías y armarios» y «Parcela y terreno». `PUERTAARQ`, `VENTANAARQ`
  y `HUECOARQ` (subclases de `opening_tools.CarpinteriaTool` con `kind`)
  siguen registradas, fuera del menú y de la barra.
- `bim_dialogs.carpentry_form` añade, solo al crear, el tipo
  `bim_dialogs.ARMARIO` («cabinet»): elegirlo cierra la ficha y `leer()`
  devuelve `{"type": ARMARIO}`. `CarpinteriaTool._sheet` y la opción
  `AR`/`armario` llaman a `_armario`, que arranca `ARMARIOBIM` con
  `ctx.services.start_tool` (o termina avisando si el anfitrión no lo
  ofrece).
- Niveles: clave opcional `slab_thickness` por nivel (positiva y finita;
  `levels.validate`). `levels.form` edita el espesor del forjado real
  elegido o, sin él, el genérico (`genericos`); `niveles_esquema.datos_esquema`
  usa `_generico` cuando falta el forjado real (`generico: True`).
  `SlabTool.start` lo toma de la planta activa y `-NIVELES`
  (`linea_configuracion`) lo pide como `forjado`.
- Mobiliario: `muebles_trazos.camas` (`_colcha`, cuna con piecero,
  litera con escalera), `asientos` (cojines simétricos, silla sin brazos),
  `mesas` y el tablero de consola, banco, escritorio y tocador.
  `muebles_piezas.construir` usa el piecero de la cuna. La instantánea R51
  lista los tipos corregidos en `CORREGIDOS_V14913`.
- `parcelario` (sin Qt): `limpiar`, `superficie`, `perimetro`, `lados`,
  `autointersecciones`, `solape` (`polygon.overlap_area`), `holguras`,
  `validar` (niveles error/aviso/correcto con los vértices señalados),
  `leer_gml`/`escribir_gml` (INSPIRE CP 4.0, anillo antihorario,
  coordenadas con `repr`). Sin `round()`: coincidencia con `TOLERANCIA`.
- `parcelario_tools`: `ParcelaTool` (`VERTPOLY`, `VERTICES`; selección),
  `anillo_de`, `datos_de` (XDATA `ARQPARCELA`), `AsegurarCapa`,
  `GuardarParcela`, `Entidades`, `fabricas_cuadro` y `orden`
  (`SafeArchitecturalCommand`). `parcelario_ficha.formulario` es la ficha.
- `curvas_nivel` (sin Qt): `cotas_automaticas`, `limites`, `perspectiva`
  (axonométrica, o cónica con `geom.perspectiva.Camara` y su nuevo
  `imagen` para el punto de corte con el plano cercano) y `medidas`.
  `curvas_tools`: `CurvasNivelTool` (`CURVAS3D`), `curva_de`,
  `ElevarCurvas`, `orden` y la ficha `formulario`.
- Las variantes punto a punto de `legacy_tools` pasan a `-VERTPOLY`,
  `-VERTICES` y `-CURVAS3D`.

### Fases de reforma (v1.49.12)

- `fases` (sin Qt): la clave `fase` del registro (`existente`, `demoler`,
  `nuevo`; común a todos los esquemas en `esquemas_modelo.COMUNES` y
  comprobada en `validacion_fuentes.problemas`). `fase(registro,
  estricta=…)`, `fase_efectiva` (la carpintería sin fase sigue a su muro),
  `fase_comun` (prioridad existente > nuevo > demoler en un tramo
  compartido), `capa`/`capa_propia` (capa de fase conservando el sufijo de
  nivel), `capas_por_estado`/`vista_actual` (vistas sobre el estado nativo
  de las capas), `aplicar_al_contrato` (`status` EXISTING/DEMOLISH/NEW en
  los elementos y en los huecos del muro) y `coexisten`.
- Representación: `wall_network._new_lines` pone cada contorno en la capa
  de la fase común de sus muros y `_new_symbols` cada símbolo en la de su
  carpintería (`_capa_de_fase` crea la capa con color, tipo de línea y
  descripción en el diario reversible de capas de contorno).
  `level_layers.RouteLevels` usa `_prefijo_fase` para que, con capas por
  nivel, la fase pase a `ARQ-FASE-…@P00`; los portadores invisibles de muro
  y carpintería no cambian de capa.
- `fases_tools`: `FASEARQ` (`fuentes`, `ordenes`: `EditArchitecturalCommand`
  y `CapaPropia` para la entidad propia de pilar, forjado, cubierta,
  escalera y mueble; todo con `ArchitecturalRegeneration` en un
  `SafeArchitecturalCommand`) y `VISTAFASESARQ` (`LayerPropertyCommand`
  `on` en un `CompositeCommand`).
- Exportación: `exchange.build` llama a `aplicar_al_contrato`; la extensión
  copia `status` a `group.ifc["status"]`, que el escritor de IngeTrazo
  (`element_status`) lleva al `Status` del `Pset_*Common`.
  `interferencias.detectar` salta los pares que no `coexisten` y
  `scripts/validar_ifc.py` comprueba el `Status` frente al contrato
  (`con_fase` en el informe).

### Interferencias y validación del IFC (v1.49.11)

- `interferencias` (sin Qt): `piezas_del_modelo(contrato)` toma del contrato
  de `exchange.build` las piezas comparables por categoría (`pilar`, `muro`,
  `escalera`, `forjado`, `mueble`, `hueco`): huella en planta en piezas
  convexas (`footprint`, o `_envolvente` de las caras en puertas y ventanas,
  que no la llevan) y cotas de sus caras. Los huecos sin carpintería usan las
  caras inferiores de su vacío. `detectar(contrato)` compara los pares de
  `PARES` con caja previa, solape de cotas > `TOLERANCIA` y
  `polygon.overlap_area` > `AREA_MINIMA` (1 mm²); el texto usa coma decimal.
- `quality.audit_architecture` llama a `detectar(build(dibujo,
  problems=…))` si el catálogo de niveles es válido; cada choque es una
  incidencia localizable con los dos handles e ids. El recuento va en
  `interferencias`. Un modelo que no se puede construir se informa
  (`ERRORES_ORDEN`) y la auditoría sigue.
- `scripts/validar_ifc.py`: `generar_ifc(arqbim, ifc)` (escena, IGZ,
  relectura y `save_ifc` de IngeTrazo; guarda la correspondencia
  GlobalId del contrato → GlobalId de IngeTrazo, que usa `stable_guid` del
  grupo, en `<ifc>.correspondencia.json`) y `validar(ifc, contrato,
  correspondencia, tolerancia_float32)`, que devuelve el informe con
  `errores` y `avisos`. La tolerancia frente al contrato es la del float32
  de la extensión más el redondeo STEP, como en la verificación de r35.

### Escaleras BIM y excepciones (v1.49.10)

- `escaleras` (sin Qt): datos (`POR_DEFECTO`, `normalizar`, claves en
  inglés como el resto del XDATA: `stair_type` recta/l/u, `width`, `rise`,
  `risers`, `going`, `use`, `public`, `lift`, `waist`, `gap`, `landing`,
  `position`, `rotation`, `mirrored`), `tramos` (la meseta parte la subida
  por la mitad), `disposicion` (tramos, huellas con su cota, contrahuellas,
  ejes y mesetas en el marco local: origen en el centro del primer peldaño,
  +x hacia arriba, giro a la izquierda), `a_planta` (simetría, giro y
  posición, igual que el INSERT), `simbolo`/`nombre_bloque` (trazos del
  bloque y nombre por SHA-256, como el mobiliario), `celdas` (prismas para
  `solids.boundary`), `comprobaciones`/`estado` (DB-SUA 1, 4.1 y 4.2) y
  `elementos` (IfcStair del contrato, con `enums.PredefinedType` de
  `TIPO_IFC`). La contrahuella es `rise / risers`, sin redondeo.
- `escalera_tools`: `EscaleraTool` (ESCALERAARQ; opciones con `ask_text` y
  `ask_choice`; últimas medidas en `documento._arq_opciones_escalera`) y
  `CrearEscalera`, que crea el bloque si falta y lo retira al deshacer si
  nadie lo usa. `insertar` agrupa capa, bloque, referencia y `RouteLevels`
  en un `SafeArchitecturalCommand`.
- `kind = "stair"` está en `frame.KINDS` (DESPLAZA, GIRA y SIMETRÍA se
  reconcilian como en el mobiliario), `levels.KINDS`, `integrity.KINDS`,
  `esquemas_modelo.ESQUEMAS` (fuera de `TIPOS_EDITABLES`) y
  `validacion_fuentes`. `exchange.build` añade `escaleras.elementos`; la
  extensión admite `IfcStair` y la lleva a `ARQ-ESCALERAS`.
- `cumplimiento.escaleras(dibujo)`: fila `sua1_escaleras`.
- `cumplimiento.rampas(dibujo)`: fila `sua1_rampas`.
- Excepciones: ninguna `except Exception` ni `except:` en las fuentes
  (`tests/test_v14910_excepciones.py` lo comprueba con el AST). En la
  frontera de una orden se captura `incidencias_ejecucion.ERRORES_ORDEN`
  (`ERRORES_DATOS` + `RuntimeError`, `OSError`, `ImportError`); al leer
  datos, `ERRORES_DATOS`. Deshacer y volver a lanzar se hace con
  `try/finally` y un indicador `completado`, de modo que también un
  `KeyboardInterrupt` restaura el estado. La extensión usa su tupla
  `ERRORES_ACCION`, y `vendor/walldetect.py` la suya, porque se ejecuta
  sola.

### Informe del CTE, POLYLINE en LINEASAMURO (v1.49.09)

- `informe_cte` (sin Qt): `cabecera(valores, dibujo, version, fecha)`,
  `texto_html` (autocontenido, escapado con `html.escape`, agrupado por
  `DOCUMENTOS`, lo «NO COMPROBADO» aparte y `AVISO`), `filas_csv`/
  `texto_csv` (separador «;», una fila por detalle) y `guardar(ruta, …)`, que
  elige el formato por la extensión (`formato`) y escribe con
  `escritura.abrir_atomico` (HTML en utf-8 con LF; CSV en utf-8-sig).
  `exportar(documento, ruta, version)` evalúa y guarda. No calcula: solo
  transcribe `cumplimiento.evaluar`.
- `cumplimiento_tools`: botón «Exportar informe…» (`QFileDialog`, `FILTROS`,
  `ruta_sugerida` junto al dibujo) y opción `Informe` en el texto
  (`_pide_ruta`; `ruta_escrita` resuelve las relativas junto al dibujo).
- `convert_tools.polyline_vertices(e)` → `([(x, y, bulge)], cerrada)` de
  LWPOLYLINE y de POLYLINE 2D (sin los vértices de control de un
  ajuste por spline), o None. La usan `_pieces`, `_closed_outline` y
  `conversion_plan.scale_check`; `LINE_TYPES` incluye POLYLINE. En
  `conversion_plan.analyse`, la POLYLINE se copia al dibujo de trabajo como
  LWPOLYLINE equivalente y la 3D da «revisión manual»; `fingerprint` incluye
  los vértices. La entidad de origen (para ocultar o borrar) sigue siendo
  la POLYLINE.
- `convert_tools.unit_hint`: si la vía directa no encuentra muros, repite
  la detección con los espesores en `OTHER_UNITS` (cm, mm, dm) y, si
  aparecen, propone el factor de ESCALA. Solo lee.
- Retiradas `SuperficieTool`, `CamaraTool` y `legacy_support._poly_area`.

### Capas de nivel legibles y carpetas renombradas (v1.49.08)

- `levels.completar_codigos`: cada nivel sin `codigo` recibe P00 si es el
  nivel de referencia (`nivel_de_referencia`, cota más próxima a 0), Pnn
  hacia arriba y Snn hacia abajo, saltando los usados. `validate` exige
  códigos únicos con `PATRON_CODIGO` y completa los que faltan; el
  formulario NIVELES los conserva.
- `level_layers.suffix` devuelve `'@' + codigo`; `sufijo_anterior` es la
  clave antigua (sha256[:12]). `capa_de_nivel` busca la capa de destino;
  `RouteLevels` renombra la capa antigua heredando atributos y estado, y
  retira la vacía (`retiradas`), todo dentro del mismo paso de deshacer.
- Carpetas: `arquitectura/` → `arquitectura_ingecad/` (PluginSpec
  `id="arquitectura_ingecad"`, módulo anfitrión
  `ingecad_plugin_arquitectura_ingecad`) e `ingetrazo_ext/` →
  `arquitectura_ingetrazo/`. `scripts/empaquetar.py` copia ambas carpetas
  tal cual; `arquitectura_ingetrazo/arq_shared` se genera y no se versiona.
  En esa versión no cambiaban la APPID, las rutas de datos de usuario ni el
  nombre del reactor. `DATA_KEY` pasó después a `"arquitectura_ingecad"`
  (1.49.60).

### Continuación del dato BIM y órdenes retiradas (v1.49.07)

- `architectural._xdata`: el JSON va en fragmentos de 200 caracteres
  (grupo 1000). Caben `MAX_XDATA // 200` en el XDATA; el resto va a un
  XRECORD `ARQINGECAD` del diccionario de extensión de la entidad (grupo 1),
  y el XDATA añade `(1071, total de fragmentos)`. `metadata` une ambos y
  devuelve None (dato ilegible) si el total no cuadra. Al encoger, el XRECORD
  se retira y, si el diccionario queda vacío, también el diccionario.
  ezdxf copia el diccionario con `entity.copy()` (las copias nativas de
  IngeCAD lo conservan) y no lo añade al dibujo hasta que la copia se añade.
- `tests/aceptacion_planos2d.estado` compara el contenido del diccionario de
  extensión, no su manejador interno (cambia al deshacer y rehacer).
- Retirados `migration.py` (ARQMIGRAR), `wall_categories.migrate_steps` y
  las herramientas heredadas `PuertaTool`, `VentanaTool`, `EscaleraTool` y
  `TramaTool` de `legacy_tools`.

### Contextos reales de IngeCAD (v1.49.06)

- El `ToolContext` de IngeCAD no tiene `selection` ni `document`: la
  selección se lee con `ctx.services.selected_entities()` y se pide con
  `services.request_selection()` (llama a `selection_prompt` y luego a
  `on_selection` de la herramienta). `tipologias_tools.seleccion_actual` y
  `_con_seleccion` lo encapsulan; el documento, siempre con
  `compat.document_of`.
- `quality._avisos_capas`: el diagnóstico de `diagnostico_lados` solo es
  incidencia en muros con `layers` («cara exterior indeterminada (motivo)»).
- `tests/test_v14906_sesion_real` recorre TIPOLOGIAS y CUMPLIMIENTOCTE con
  Document, History y ToolContext reales y un controlador con selección.

### Panel de cumplimiento del CTE (v1.49.05)

- `cumplimiento` (sin Qt): `evaluar(documento)` → lista de filas
  `{clave, documento, exigencia, articulo, estado, semaforo, valor, limite,
  detalle, alcance, ayuda}`; cada detalle `{texto, estado, handles}`. No
  calcula: resume `he_envolvente.filas`, `he_global.calcular`,
  `higrotermia.comprobar` (condensaciones por composición), las defensas
  (`ALTURA_BARRERA`) y `cubiertas_pluviales.medir`. `NO_COMPROBADAS` declara
  lo que falta. `peor`, `resumen` (sin las ayudas), `localizables` y
  `lineas_texto`. Si el modelo no se puede leer, el bloque HE queda en una
  fila PENDIENTE con el motivo.
- `cumplimiento_tools`: `panel(ctx)` es un `QDialog` no modal reutilizado
  (`_PANEL`), con `QTreeWidget` y salto con `integrity.highlight`;
  `CumplimientoTool`/`CumplimientoTexto` (texto numerado como ARQVALIDAR).

### Tipologías (v1.49.04)

- `tipologias` (sin Qt): `FAMILIAS` (muro, hueco, pilar, forjado, cubierta →
  clave de parámetros y `kind`); `normalizar`/`validar_familia`; el elemento
  guarda `tipologia` (id) y se reconoce también por `type_name`
  (`tipologia_de`). `estado` da vinculado, modificado (con `diferencias`),
  huérfano o sin; `recuento` lo agrega.
- `cambio_elemento` devuelve la orden de edición nativa de cada familia
  (`edit_wall`, `edit_opening`, `EditColumnCommand`, `EditSlab` con la cara
  superior fija, `cubiertas_cad.editar` vía `modelo_cubierta`).
  `cambios_propagar` juzga con la definición ANTERIOR de la tipología.
- Biblioteca de usuario: `ruta_biblioteca`, `leer_biblioteca`,
  `escribir_biblioteca` (atómica, `FORMATO="arquitectura-tipologias"`) y
  `combinar` (por nombre; al sustituir conserva el id del destino).
- `tipologias_tools`: `transaccion(valores, dibujo, familias, …)` → parámetros
  nuevos, órdenes y avisos; `aplicar` lo ejecuta en un Deshacer
  (`SetArchitecturalDefaults` + órdenes en `apply_architectural_change`).
  `campos_familia`/`planos_de`/`tipo_de` son compartidos por la ficha y por
  `-TIPOLOGIAS`.
- `tipologia` es campo común en `esquemas_modelo.COMUNES`, viaja en
  `openings.V3_KEYS`, `edit_wall(tipologia=…)` y `EditColumnCommand`.
  `normalise_type` conserva `id` y `descripcion` (y lo deriva del nombre la
  primera vez); `nuevo_tipo` da un id que no colisiona.

### K, qsol,jul y puentes térmicos (v1.49.03)

- `puentes_termicos` (sin Qt): `ATLAS` con los Ψi del DA DB-HE/3 por familia y
  grupo; `psi(familia, grupo, u_muro, columna)` interpola y devuelve si tomó
  el extremo; `desfavorable` da el grupo supuesto.
- `he_global` (sin Qt): `K_LIM`, `QSOL_LIM`, `HSOL_PENINSULA`/`HSOL_CANARIAS`,
  `k_lim`, `hsol_jul`, `config`/`validar_config` de `general['he_global']` y
  `calcular(medicion, general, uso)`, que suma partidas y lista pendientes.
- `he_global_modelo.medir(dibujo)`: recintos interiores (`space_envelope`),
  tramos de contorno atravesados hacia fuera (`_atravesar`) para distinguir
  partición, fachada, sótano y medianera; suelos y techos por solape con los
  recintos y sólidos de los niveles contiguos; encuentros con su longitud.
- `he_global_tools`: `HeGlobalTool` (HEGLOBAL) y `HeGlobalTexto` (-HEGLOBAL),
  `informe`, `campos`/`formulario`/`aplicar` compartidos por ficha y texto.
- `he_huecos.factores_solares`: g con protección activada, Fsh y FF; `_solar` lo
  reutiliza. `he_envolvente.preparar` devuelve también los pilares.

### Datos de partida y cara exterior (v1.49.02)

- `zonas_climaticas` (sin Qt): `TABLA` de la tabla B.1 del Anejo B del DB-HE,
  por provincia, con tramos de altitud. `provincia(texto)` admite tildes y
  nombres cooficiales; `zona(provincia, altitud)` devuelve la zona («C4»);
  `separar`/`unir` la convierten al par `(zona_cte, severidad_verano)`.
- `datos_partida` (sin Qt): `general['emplazamiento']` con `origen_zona`
  `"tabla"` o `"manual"`. `aplicar` fija emplazamiento, zona, norte y usos;
  `validar` rechaza una zona «de la tabla» que no coincide; `marcar_manual` la
  degrada a manual cuando otra orden la cambia; `pendientes` lista lo que falta.
- `bim_dialogs.proyecto_form`/`proyecto_dialog` y `proyecto_arq` (PROYECTOARQ,
  `resumen`); `linea_configuracion` para `-PROYECTOARQ`. `_grupos_usos` comparte
  los controles de usos con USOSARQ.
- `capas_envolvente.diagnostico_lados(resultado, recintos, registros)` devuelve
  por muro `lado`, `metodo` (`explicita`, `geometria`, `recintos` o `None`) y
  `motivo`. Los recintos se prueban a `SONDA_RECINTO` de cada cara en
  `ESTACIONES` del eje, por franjas de altura. `lados_para_capas` es la única
  entrada para colocar capas (`exchange.build`) y orientar el HE
  (`he_envolvente.preparar`); `lados_del_modelo` sigue decidiendo `IsExternal`.
- `quality._avisos_capas` avisa de los muros sin resolver; `cara_exterior`
  (`diagnosticar`, `recuento`, `cambios_fijar`, `CaraExteriorTool`) los lista y
  los fija con `edit_wall` en un solo `apply`.

### Consolidación y fichas de forjado/cubierta (v1.49.01)

El plan `auditoria/PLAN_CONSOLIDACION.md` recoge los hallazgos de las tareas 1 a 6
y su estado real. Piezas nuevas o cambiadas:

- `unidades_exportacion.exigir_metros(dibujo, orden)`: única puerta de unidades
  de cubiertas, pluviales, estructura y HE. `cubiertas.nivel` es la única
  resolución del nivel de una cubierta; `cubiertas_cad.nivel` lo reexporta.
- `geom/soldadura.es_estanco` y `exchange.comprobar_estanqueidad`: `write()` no
  escribe sólidos abiertos. `geom/solids` trabaja en un origen local a partir de
  `LEJOS_DEL_ORIGEN` (coordenadas UTM). `geom/polygon.Claves` y `mismo_punto`
  sustituyen a `round()` como identidad de vértices.
- `architectural.marco_guardado`/`restaurar_marco`: las ediciones de muro y de
  forjado devuelven el marco al deshacer.
- `bim_dialogs.parallel_walls_form`/`parallel_walls_dialog` y
  `validar_muros_paralelos` (sin Qt). `wall_tools.parallel_wall_lines` calcula
  las N líneas de referencia sin Qt; MUROPARALELO extiende cada una a las caras
  vecinas y crea todos los muros en un solo `apply`.
- `manillas.piezas`: con `ambas=False` la manilla va a la cara del lado `lado`
  (hacia la que abre la hoja). `openings.plan_symbol` dibuja la hoja de ventana
  abierta como rectángulo de `min(0,045, 0,8·banda)`. `opening_tools._side_at`
  fija el lado interior de una ventana cuando el muro declara `cara_exterior`.
- `parameters_arq.DEFAULTS['slab']` y `['roof']`, `MODOS_CUBIERTA`,
  `parametros_forjado` y `parametros_cubierta` (argumentos de
  `cubiertas.crear_fuente`). `configuracion_ficha` y `linea_configuracion`
  leen los campos nuevos; `slab_tools.form(..., inicial=)` los muestra.
- `memoria_dibujo` toma `definicion['handle_height']` (o
  `memoria_carpinteria._altura_manillas`) para la tarjeta.


### Integración 1.49.17

`cotas._en_uso` comprueba `dxf.is_supported` antes de consultar un atributo:
las polilíneas no admiten `dimstyle`, pero no deben impedir Deshacer un estilo.
La búsqueda conserva estilos realmente usados en modelo, bloques y papel.
`esquemas_modelo.LONGITUDES` incluye el espesor y el vuelo de cubiertas planas;
`unidades_exportacion.escalar_datos` convierte una copia sin alterar el origen.
`level_layers.suffix` mantiene el sufijo existente para un identificador ajeno
al catálogo, sin crear un nivel ni asignarle un código de otro nivel.
Las pruebas nuevas documentan los fallos de la base y su corrección.

### v1.49.18: modos, escaleras y anfitrión vigente

`perfiles` conserva los códigos internos y ofrece NORMATIVA como alias de
TERMICO. QSettings guarda la preferencia de aplicación; la sesión fija el modo
al cargar, para no mezclar menús estáticos de un perfil con controles de otro.
La variable ARQ_PERFIL solo fuerza el entorno de pruebas. PARAMETROSARQ separa
su clave transitoria `_modo_funcionamiento` antes de guardar parámetros del DXF;
un cambio solo de modo no ejecuta una orden sobre el dibujo.

`escaleras_ficha` reutiliza normalizar, simbolo y comprobaciones. El formulario
no escribe el modelo. El bloque/INSERT lo crea la misma inserción que usa
-ESCALERAARQ; esta última reutiliza PreguntasTexto en todas sus opciones.
`escaleras_edicion` conserva el INSERT, id, marco y atributos originales; al
rehacer recupera el recurso de geometría, sin borrar bloques compartidos.
El presupuesto MAX_CONTRAHUELLAS es computacional, no una regla normativa.

`clases_mobiliario` es puro y viaja en el bundle. Se comparte entre exportación
y validación del contrato. Una clase concreta debe participar también en el
filtro de vistas y en las categorías de interferencias; etiquetar únicamente
el IFC perdería esos comportamientos. Las clases abstractas siguen siendo proxy.
El cargador de la extensión obtiene la tabla por ruta propia y de forma diferida,
sin depender de sys.path ni impedir diagnosticar una instalación incompleta.

La futura fusión normativa no duplica el modelo: ver INTEGRACION_NORMATIVA.md.
Los resultados nativos de recubrimientos que aún difieren no se reescriben para
hacerlos coincidir; se mantienen su comparación y el caso mínimo de auditoría.


### Vistas, fase 4 (v1.49.22)

`vistas_recinto` lee el IfcSpace del mismo contrato, sin recalcular áreas desde
una caja. `tramos` mantiene muro/lado/parte cuando hay propietario inequívoco;
los bordes libres conservan extremos y no se buscan por cercanía. Se rechazan
curvas, fuentes duplicadas y cambios de topología antes de escribir.
La selección de sólidos usa caras reales en planta; el perfil de aire contra
la pared recorta la imagen bajo techos inclinados. Su contorno es una referencia
del recinto, no un sólido adicional. El modelo no cambia por cambiar la vista.

`vistas_recinto_ficha` y su variante textual llaman a la misma preparación.
La previsualización se prepara al confirmar los parámetros, no por píxel.
`vistas_gestor` reutiliza fichas y Actualizar; RetirarVista conserva las entidades
y grupos completos para el historial. Solo se usan controles y selección públicos.
Los datos de recinto se incluyen en la huella y `guia_recinto` en el esquema.


### Vistas, fase 5 (v1.49.23)

`vistas_trazado` comprueba la forma esperada de cada pieza generada de papel y
el inventario de sus manejadores. Las coordenadas relativas al ancla permiten
mover el conjunto sin invalidarlo. La comparación usa TOLERANCIA, sin round().
Las marcas/guías y notas independientes no pertenecen a esa comprobación.
El índice compartido de contexto evita recorrer todo el dibujo por cada vista.
Un align_point que IngeCAD añade a TEXT sin justificar no tiene efecto gráfico
ni invalida el trazo; sí se comprueba cuando la justificación lo utiliza.

La representación 7 se reconstruye con Actualizar; no se añade una migración.
ARQVALIDAR, gestor y edición desde vistas consumen el mismo estado. El contrato
físico no lleva estas representaciones ni cambia por la comprobación.

El libro actual es docs/MANUAL.md. Su historial anterior está separado.
`scripts/construir_manuales.py --salida dist` produce Word, PDF, Markdown y un
ZIP con las figuras relativas. Solo la construcción documental requiere
Pandoc, Playwright y Chromium; el plugin no los importa ni los necesita.
El HTML lleva los recursos incrustados y se renderiza como contenido, sin
pedir al navegador acceso a ficheros locales. La impresión de planos se prueba
por PRINT y el selector reales de IngeCAD: no usa este constructor del libro.


### Auditoría contrastada v1.49.24

El informe recibido estudia v1.49.18; la propuesta parte de v1.49.23.
`reactor`, `sync` y `level_layers.locked_snapshot` incluyen escaleras.
`RouteLevels` las asigna a `ARQ-ESCALERAS@nivel`, usando estados de capa nativos. El reactor
conserva las identidades de copia al rehacer mediante el diario existente.
`frame.transform_record` conserva contrahuellas y transforma medidas de escaleras
bajo semejanza en planta y escala Z positiva; no inventa una solución para una
escala no uniforme o una inversión vertical. `integrity` informa esas deformaciones.
El plano del nivel permanece fijo y el desfase del elemento se escala como en
mobiliario; `wall_network` guarda la cota del INSERT para deshacer la reconciliación.

`paleta_arq.validar_conjunto` y las cotas llaman al mismo
`cotas_muro_modelo.conservar_encuentros`, antes de escribir en el dibujo.
La protección actúa al cambiar el trazado; una elección expresa de planta o
altura conserva su ruta de validación y no se confunde con un acortamiento.
`quality` comparte un Soldador entre contornos esperados y dibujados, con
TOLERANCIA. Las claves de recintos son cíclicas e independientes del sentido.
La superficie sigue procediendo del contorno interior; no se cambia su cálculo.
`parcelario` rechaza DTD mediante el parser y valida el identificador de salida.
`manillas.piezas` comprueba ambos límites de la palanca vertical; la validación
habitual de `openings.alturas_manillas` ya lo hacía.
`catalogo_constructivo` construye un índice local por contraste; no lo conserva
entre bibliotecas ni decide automáticamente ante equivalencias ambiguas.

Cada corrección tiene su prueba y commit. El informe de contraste distingue
reproducciones, controles ya existentes y propuestas no aplicadas.


### Auditoría contrastada v1.49.25

`EscaleraTool.on_option` prepara una candidata y calcula sus contrahuellas dentro
del mismo bloque de validación. Solo publica las opciones completas si son válidas.
`utilidades_tools.entrada_solar` usa `PluginSpec.input_filters` (API pública 0.8)
antes de `core.calc.expand_input`, porque una coma decimal en una distancia no
es un separador X,Y. Solo interviene en las medidas escalares de SOLAR; devuelve
None en posiciones, dirección, Escape, Intro, órdenes transparentes y otras herramientas.
La evaluación delega en `core.calc.evaluate`, sin duplicar un intérprete ni usar eval.
El controlador sigue gestionando Espacio/Intro; no se convierte el campo en texto libre.

El panel de cumplimiento mantiene el contexto de su ventana y la identidad del
documento evaluado. No reutiliza manejadores de filas al cambiar de dibujo ni
escribe un informe de otro documento durante un selector. Es gestión de interfaz,
no un cambio de fórmulas CTE. `docs/AUDITORIA_GOOGLE_v1.49.25.md` recoge la revisión.
`integrity.highlight` obtiene los servicios de ToolContext o de PluginContext
mediante sus atributos públicos; ambos seleccionan y encuadran el mismo elemento.
La limitación de cancelación de agarres requiere una API del anfitrión; no se sustituye
su semántica con None, que significa usar el agarre CAD. Véase la propuesta separada.

### Auditoría 4, v1.49.26

Módulos nuevos:

| Módulo | Función |
| --- | --- |
| `geom/origen_local.py` | Origen local para resolver lejos de (0, 0) sin perder precisión. `Result.local` guarda la solución sin trasladar; los consumidores la usan directamente. |
| `clima_mensual.py` | Temperatura y humedad mensuales de las 52 capitales (DA DB-HE/2, tabla C.1) y corrección por altitud. Hasta la v1.49.26, `clima_enero.py`. |
| `conversion_normal.py` | Lleva a normal +Z las entidades de bloques reflejados y trata los giros deformados. |
| `mensajes_cursor.py` | Resume el mensaje del cursor; el motor sigue recibiendo el mensaje íntegro para resolver sus palabras clave. |

Reglas que conviene no romper:

- `polygon.convex_difference` devuelve la pieza entera si el otro polígono no la toca, y `solids._planos_verticales` agrupa caras por su distancia al plano, no por su normal. Ambas cosas evitan astillas en UTM.
- La aceptación del reparto de bajantes (`arq.reparto-pluviales/v2`) no contiene coordenadas: compara magnitudes hidráulicas. Las anteriores se leen, no se escriben.
- `he_global_modelo` parte cada lado de recinto donde cambia lo que hay detrás; no asigne un lado entero a un solo muro.
- `muebles_auto.leer_entidades` se niega ante datos dañados: un obstáculo ilegible no se ignora.
- En la extensión de IngeTrazo, la huella de cada entidad distingue geometría de aspecto. El documento manda en el material; IngeCAD, en la geometría.

Pruebas: `tests/test_auditoria4_*.py`, con los escenarios en `tests/escenario_auditoria4*.py`.

### Limitaciones resueltas, v1.49.27

Módulos nuevos:

| Módulo | Función |
| --- | --- |
| `planta_recintos.py` | Lectura común de los recintos: huecos por lado, barridos de puertas, muebles, escaleras, unidad de uso. La usan todas las comprobaciones; ninguna vuelve a leer el dibujo por su cuenta. |
| `huecos_planta.py` | Escaleras y huecos de forjado que se descuentan de la superficie útil. Compartido con la extensión de IngeTrazo. |
| `superficie_construida.py` | Norma 11.3 del RD 1020/1993 por planta. |
| `geom/circulo.py`, `geom/pasos.py` | Mayor círculo libre; anchuras de paso y recorrido más corto. Python puro, en origen local. |
| `unidades_tools.py` | UNIDADUSO y VENTILACIONARQ. |
| `particiones_he.py`, `ventilacion_hs3.py`, `incendio_si.py`, `accesibilidad_sua9.py`, `habitabilidad.py` | Filas del panel. Cada módulo lleva sus tablas como datos y su función `filas`. |
| `ruido_hr.py` | DB-HR por la opción simplificada (1.49.65; completo en la 1.49.67): tablas 2.1, 3.1, 3.2, 3.3 y 3.4 como datos, con sus valores entre paréntesis, consultas puras (`exigencia_fachada`, `tabiqueria`, `separacion_vertical`, `separacion_horizontal`, `fachada`, `puerta_exigida`, `techo_absorbente`) y `filas` con tabiquería, separaciones verticales y horizontales, puertas, medianerías, fachadas, cubiertas y suelos al exterior y reverberación. |
| `acustica.py` | Datos acústicos de una tipología (`tipo["acustica"]`): campos por familia, `normalizar` y `prestaciones` (masa, RA, RA,tr y mejoras con su origen), que usan `ruido_hr` y el expediente. |
| `ventanas_recinto.py` | Franja delante de cada ventana, para el amueblado. |
| `cotas_asociadas.py` | Datos de cada cota de COTAMUROS y reactor que rehace las cadenas. |

Reglas que conviene no romper:

- `cumplimiento.bloque_recintos` lee el modelo una vez y lo pasa a todos. Una comprobación nueva recibe ese modelo.
- Una norma autonómica es una entrada de `habitabilidad.NORMAS`, con sus provincias y su fuente; no un módulo nuevo ni un caso en el código.
- Lo que el modelo no contiene (resistencia al fuego, ascensores) sale «REVISAR», nunca «CUMPLE».
- Cada cota guarda su línea de trazado **en proporción al tramo que mide**. Así sobrevive a mover, girar, escalar, reflejar y copiar sin actualizar nada. No guarde coordenadas en sus datos.
- `CotasReactor` va detrás de `ArquitecturaReactor`: necesita el contorno ya regenerado.
- `parcelario.piezas` trabaja en origen local; la superficie de una parcela es siempre `superficie_neta`.

Pruebas: `tests/test_v14927_*.py`.

### Fuego y ascensores, v1.49.28

| Módulo | Función |
| --- | --- |
| `fuego.py`, `fuego_tools.py` | Lectura y comparación de la clase (`resistencia_fuego`), `Declaradas` (elemento o tipología), paso a `FireRating` y orden FUEGOARQ. |
| `incendio_zonas.py` | Zonas, `exigencia(a, b, altura)` y filas de muros, puertas, medianeras y estructura. Las tablas del DB-SI son datos del módulo. |
| `ascensores.py`, `ascensor_tools.py` | Datos, símbolo, paradas, accesibilidad y contrato del ascensor; órdenes y ficha. Crear y editar reutilizan las órdenes de la escalera (`modulo`). |

Reglas que conviene no romper:

- La clase de la tipología **no se copia** al elemento: se lee con `Declaradas`. Copiarla daría por retocados los elementos al cambiar el tipo.
- `planta_recintos.contactos` y `superpuestos` se calculan una vez por lectura y los usan el DB-SI y el DB-HE 1. No vuelva a recorrer los muros en cada comprobación.
- El ascensor tiene un solo INSERT, en su primera parada. Los símbolos de las demás (`elevator_symbol`) son derivados: los rehace `RegenerateContoursCommand`.
- Una clase nueva de elemento se añade a todas las listas `KINDS`; busque `'elevator'` para verlas.

Pruebas: `tests/test_v14928_*.py`, con el edificio de `tests/escenario_v14928.py`.

### Radón, fachadas, instalaciones y bomberos, v1.49.29

| Módulo | Función |
| --- | --- |
| `normativa_fuentes.py` | `DOCUMENTOS` (edición y SHA-256 de cada PDF oficial) y `TABLAS` (apartado, página y atributo del código). |
| `radon_municipios.py` | Apéndice B del DB-HS 6. Lo genera `scripts/generar_radon_municipios.py`: no se edita a mano. |
| `radon_hs6.py` | Búsqueda del municipio, cálculo de la barrera y fila del panel. |
| `incendio_fachadas.py` | DB-SI 2, 1: distancias entre huecos, franja EI 60 y reacción al fuego. |
| `incendio_instalaciones.py` | DB-SI 4: `usos` reparte el edificio y `dotacion` aplica la tabla 1.1. |
| `incendio_bomberos.py` | DB-SI 5: entorno declarado y huecos de acceso del modelo. |
| `datos_cte.py`, `datos_cte_tools.py` | Datos declarados (`general.datos_cte`), sus campos y la orden DATOSCTE. |
| `fuego.py` | Además de la resistencia, las euroclases de reacción (`leer_reaccion`, `cumple_reaccion`). |

Reglas que conviene no romper:

- Una tabla nueva de la norma se transcribe del PDF oficial, se anota en `normativa_fuentes.TABLAS` y se coteja con `python scripts/comprobar_fuentes.py CARPETA`. El guion detecta erratas y páginas cambiadas; que cada cifra esté en su fila lo prueban los casos.
- Un dato sin declarar es `""` o `None` y deja la fila «PENDIENTE». No le dé un valor supuesto.
- Un municipio que no está en la lista nunca es «NO APLICA» sin la confirmación del usuario, que guarda municipio y provincia.
- `dotacion` devuelve `None` en lugar de `True` cuando la exigencia depende de algo que el modelo no sabe: la fila sale «REVISAR».
- Un hueco es de fachada si lo dice `planta_recintos.en_fachada`. `al_exterior` también acepta los de tabiques que dan a una zona sin recinto.

Pruebas: `tests/test_v14929_*.py`.

### Suelos, vidrios, aparcamiento y rayo, v1.49.30

| Módulo | Función |
| --- | --- |
| `seguridad_sua.py` | Clases de suelo (`clase_suelo`) y de vidrio (`clase_vidrio`): lectura, exigencia, filas y paso al contrato. |
| `seguridad_sua_tools.py` | Orden CLASESSUA. |
| `aparcamiento_cte.py` | Plazas accesibles (DB-SUA 9, 1.2.3) y recarga (DB-HE 6). |
| `rayo_sua8.py` | Superficie de captura, riesgo y nivel exigido. |
| `seguridad_filas.py` | Reúne las filas anteriores con una sola lectura de unidades y usos. |

Reglas que conviene no romper:

- `fuego.Declaradas(valores, campo, leer)` sirve para cualquier dato del elemento que pueda heredarse de su tipología. No escriba otra búsqueda.
- `architectural_v10.DECLARADOS` son los datos que no dependen de la geometría. Quien rehaga un registro llama a `conservar_declarados`; un campo declarado nuevo se añade ahí y en `CAMPOS_CLONADO_MURO` si lo llevan los muros.
- `incendio_instalaciones.uso_por_unidad` es el único sitio que decide el uso de cada unidad.
- `superficie_de_captura` integra por franjas la unión de los contornos ampliados, en origen local. No sume superficies: se solapan.
- Ng no se deduce de la provincia ni de la zona climática: se declara.

Pruebas: `tests/test_v14930_sua.py`.

### Aguas residuales, v1.49.31

| Módulo | Función |
| --- | --- |
| `saneamiento_hs5.py` | Tablas 4.1, 4.3 a 4.5 y 4.9 a 4.11 del DB-HS 5 y sus búsquedas. Sin modelo. |
| `bajantes.py`, `bajante_tools.py` | Datos, símbolo, rótulo, tubo y contrato de la bajante (`kind` «drain»); órdenes y ficha. |
| `saneamiento_cte.py` | Reparte los cuartos entre las bajantes y da las cuatro filas del panel. |

Reglas que conviene no romper:

- `_sanitarios` lee los muebles del dibujo, no los de `planta_recintos`: aquellos no incluyen los de solo planta, y un aparato sin contar daría un «CUMPLE» falso.
- `MUEBLES` relaciona el catálogo con la tabla 4.1. Un sanitario nuevo en el catálogo se añade ahí.
- `seguro` decide las distancias: el modelo no tiene el trazado del ramal, solo la recta.
- `drain_symbol` y `drain_label` son derivados: los rehace `RegenerateContoursCommand`.
- Los pluviales no son `drain`: se derivan de la cubierta. Una cubierta sin recogidas da el estado «sin-red», nunca «resuelto».

Pruebas: `tests/test_v14931_*.py`, con la torre de `tests/escenario_v14931.py`.

### Iluminación, agua caliente y generación eléctrica, v1.49.32

| Módulo | Función |
| --- | --- |
| `iluminacion_datos.py` | Campo `iluminacion` del recinto. Va también en la extensión de IngeTrazo: sin dependencias. |
| `iluminacion_he3.py` | Tablas 3.1 y 3.2 del DB-HE 3 y las tres filas del panel. |
| `iluminacion_tools.py` | `ILUMINACIONARQ`: datos comunes a varios recintos, ficha y línea de órdenes. |
| `acs_he4.py` | Anejos F y G, contribución de cada sistema y la fila del DB-HE 4. |
| `fotovoltaica_he5.py` | Potencia mínima y la fila del DB-HE 5. |

Reglas que conviene no romper:

- `VEEI` tiene las mismas claves que `cte_usos.LABELS["HE3"]`; una prueba lo comprueba.
- `iluminacion` está en `architectural_v10.DECLARADOS`: una edición no puede perderlo.
- `_ratio_natural` da el mayor valor posible de Aw/A. Sirve para descartar la exigencia, no para afirmarla.
- «(varios)» no es un valor: `guardar` lo descarta y cada recinto conserva el suyo.
- `AGUA_FRIA` usa los nombres de provincia de `zonas_climaticas.TABLA`.

Pruebas: `tests/test_v14932_he345.py`.

### Mediciones y BC3, v1.49.33

| Módulo | Función |
| --- | --- |
| `bc3.py` | Formato FIEBDC-3: lee una base (`.bc3` o `.zip`), busca partidas y escribe mediciones. No conoce el modelo. |
| `mediciones.py` | Mide el contrato y los recintos por grupos, guarda las asignaciones y las reparte en capítulos. |
| `mediciones_tools.py` | `MEDICIONESARQ` y `-MEDICIONESARQ`. |

Reglas que conviene no romper:

- Se mide el contrato (`exchange.build`), no el dibujo: así coincide con IngeTrazo y el IFC.
- `bc3.parcial` redondea como los programas de presupuestos: dimensiones a 3 decimales y parcial a 2, con `Decimal`. El total es la suma de los parciales.
- Cada `Medida` conserva todos sus huecos con su superficie. Los descuentos se aplican al sacar las líneas, porque cada partida tiene su criterio.
- `criterio_huecos` devuelve `None` si el texto no lo dice o no se entiende. No se adivina.
- La clave de un grupo decide su código y sus asignaciones: cambiarla deja huérfanas las guardadas.
- Ninguna base de precios ni código suyo va en el repositorio. Las pruebas usan una inventada.

Las asignaciones están en `general.mediciones` de `PARAMETROSARQ`; la ruta de la base, en `mediciones.json` junto a la biblioteca del usuario.

Pruebas: `tests/test_v14933_mediciones.py`.

### IFC directo, v1.49.34

| Módulo | Función |
| --- | --- |
| `ifc_directo.py` | Contrato → IFC4. `Fichero` numera las entidades, `Marco` cambia de sistema local y `Escritor` recorre el modelo. |
| `ifc_esquema.py` | Atributos, enumerados, tipos, cantidades y propiedades de IFC4. Solo datos, generados desde el esquema oficial. |

Reglas que conviene no romper:

- **No se calcula geometría nueva.** Todo sale de `exchange.build`. El muro entero llega por el parámetro `cuerpos`, porque el contrato lleva el muro ya agujereado.
- El hueco de un muro curvo también llega por `cuerpos`, 1 cm más ancho que el muro por cada cara: con caras coincidentes la resta falla.
- Cada número se escribe en el sistema local del elemento. La parcela lleva el desplazamiento de las coordenadas lejanas.
- El GUID de una relación sale de los identificadores de lo que une: dos exportaciones iguales dan el mismo fichero.
- Una capa o un componente de material pertenece a un solo conjunto. `unica` comparte entidades; para esas, `compuestos`.
- La puerta abre hacia +Y de su sistema local: de eso depende `OperationType`.
- IfcOpenShell solo se usa en las pruebas.

Pruebas: `tests/test_v14934_ifc_directo.py`.

### LINEASAMURO, v1.49.34

| Módulo | Función |
| --- | --- |
| `conversion_capas.py` | Papel de una capa por su nombre, en varios idiomas. |
| `conversion_trazos.py` | Huecos sobre muro continuo, peldaños y polilíneas con grosor. |

`Plan.pulsar` cambia un hueco o retira un muro de la vista previa. `Plan.fuentes_finales` decide qué líneas se ocultan después de esos cambios. Pruebas: `tests/test_v14934_lineasamuro.py`.

### De una vez, v1.49.35

| Módulo | Función |
| --- | --- |
| `copia_plantas.py`, `copia_plantas_tools.py` | COPIARPLANTA. `_Plan.registro` da el registro de cada copia; `CopiarPlantas` las crea. |
| `cotas_exteriores.py`, `cotas_exteriores_tools.py` | COTAEXTERIOR. `lados` busca lo que se ve desde cada dirección; `CotasExterioresReactor` las mantiene. |
| `etiquetas.py`, `etiquetas_tools.py` | ETIQUETAARQ. `texto_de` lee el elemento; `cambios` decide qué etiquetas poner al día. |
| `alzados_edificio.py` | Opción `U` de ALZADOARQ. La clave `guia_edificio` de la vista la vincula al edificio. |
| `muros_rectangulo.py` | Opción `U` de MURO. `tramos_libres` evita repetir un muro existente. |

Reglas que conviene no romper:

- **Todo lo que mide una planta filtra por nivel.** Las plantas están superpuestas en el dibujo: `cotas.outline_edges(dibujo, nivel)`. `cotas.nivel_de_trabajo` devuelve `None` si solo hay una.
- `cotas.capa_de` da la capa de la planta. Con el sufijo `@P00`, la capa sigue los estados del nivel sin más código.
- La copia de un muro se registra antes que sus carpinterías: `_Plan.muros` traduce los identificadores.
- `CopiarPlantas` valida todo en el constructor. La ficha lo construye para comprobar, sin escribir nada.
- Una cota exterior se identifica por su fila y sus dos puntos, sin redondear. El contorno solo se resuelve si cambia el dibujo de la planta.
- Una etiqueta no guarda su desfase: se compara la posición del elemento antes y después de la orden.
- Rehacer una copia crea entidades nuevas: `SeguirElementos` rehace su plan si las suyas ya no viven.
- `resolver` de una vista vinculada al edificio no calcula nada si no recibe el modelo: la paleta y los agarres la llaman en cada selección.

Pruebas: `tests/test_v14935_de_una_vez.py` y `tests/ventana_v14935_recorrido.py`, que recorre las cinco funciones en la ventana de IngeCAD.

### Contraventanas, persianas y láminas, v1.49.36

| Módulo | Función |
| --- | --- |
| `protecciones.py` | Datos (`validar`), piezas 3D, planta, textos y alcance sobre la fachada de contraventanas, mallorquinas y persianas. |
| `lamina_aperturas.py` | Botones con dibujo de la ficha. `trazos` los saca de las mismas piezas que la carpintería. |

Reglas que conviene no romper:

- La protección vive en el registro de la carpintería (`proteccion*`). `openings.normalise` quita esas claves si no hay protección: un registro antiguo no cambia.
- En el contrato es un elemento derivado, `<id>-proteccion`, de clase `IfcShadingDevice`. Su `host` es la carpintería: así la vista sabe qué editar. `params.shading_of` sirve a las fases.
- `descuento_marco` es lo único que la protección cambia en la carpintería: el cajón compacto baja el cerco. Lo usan las piezas, la altura de la manilla y el símbolo del alzado.
- `he_proteccion` se deduce de lo dibujado en `normalise`. No la escriba aparte.
- Un paño de lamas es un solo sólido en diente de sierra. Un sólido por lama multiplicaría por tres las caras y alargaría los alzados.
- Cambiar la protección altera la planta: en IngeTrazo queda pendiente hasta sincronizar (`roundtrip_model.PLAN_FIELDS`).
- Los nombres del IFC se ponen en el contrato (`exchange.nombre_muro`, `nombre_carpinteria`) y los comparte la extensión. El del recinto, solo en `ifc_directo.py`.

Pruebas: `tests/test_v14936_protecciones.py` y `tests/ventana_v14936_recorrido.py`.

### Escaleras, v1.49.37

| Módulo | Función |
| --- | --- |
| `escaleras_trazado.py` | Geometría pura. `Trazado` es el eje con sus paralelas; `compensada` y `con_mesetas` dan las contrahuellas (`Linea`). |
| `escaleras_pasamanos.py` | Recorrido en el espacio, sólidos, planta e `IfcRailing` de cada lado. |
| `escaleras_hueco.py` | `revisar` compara los huecos de los forjados con los que piden las escaleras; `HuecosEscaleraReactor` lo hace tras cada orden. |

Reglas que conviene no romper:

- Las escaleras recta, en L y en U **con meseta** conservan su cálculo. `por_trazado` decide qué camino se sigue; `eje_y_lineas` da el eje y las contrahuellas de cualquiera.
- En una compensada por recorrido, `going` es un resultado. Con mesetas es la huella pedida: la real la da `huella(datos)`.
- `e` es la distancia al borde izquierdo. La línea de marcha es concéntrica al vértice interior de cada esquina; los bordes van en inglete.
- La dirección de las contrahuellas es el giro repartido en una rampa (`_direccion`). Así, los bordes nunca se cruzan si el lado estrecho es positivo, y eso es lo que se comprueba.
- El pasamanos tiene las caras superior e inferior en triángulos: entre dos juntas oblicuas, una cara de cuatro vértices puede no ser plana.
- El forjado guarda de quién es cada hueco en `stair_holes`. El identificador del hueco sale de la pareja escalera y forjado, y no cambia al mover la escalera.
- Los pasamanos llevan `railing_of`: por él siguen la fase de la escalera, se miden en metros y no cuentan como muros en las interferencias.

Pruebas: `tests/test_v14937_escaleras.py` y `tests/ventana_v14937_recorrido.py`.

### Tejados y secciones, v1.49.38

| Módulo | Función |
| --- | --- |
| `cubiertas_huecos.py` | Geometría pura de ventanas de tejado y buhardillas: datos, hueco en el faldón y celdas de cada sólido. |
| `cubiertas_huecos_modelo.py` | Sus elementos del contrato: huecos, ventanas, paredes y cubierta. |
| `cubiertas_huecos_cad.py` | Su dibujo en planta y `reconciliar`, que pasa a los datos lo que el usuario mueve, copia o borra. |
| `cubiertas_huecos_tools.py` | Órdenes, ficha, edición y agarre. |
| `vistas_quebrada.py` | La línea por tramos: datos, texto, trazado en planta y agarres. |
| `vistas_cotas.py`, `vistas_cotas_tools.py` | Qué alturas se acotan, cómo se dibujan, y la orden `COTASVISTA`. |

Reglas que conviene no romper:

- Las piezas viven en la cubierta (`openings`). No hay otra fuente. `huella_entrada` no las cuenta: perforan los paños ya resueltos.
- Los muros se recortan con la cubierta **entera** (`celdas_cubierta`). Solo el sólido pide `perforada=True`.
- Una pieza que no cabe no lanza un error al leer la cubierta: `resolver` la devuelve con su motivo. El error lo da la orden que la coloca.
- `openings_drawn` lleva el manejador de la cubierta: en una copia, que aún no tiene portadores, no debe parecer que se han borrado.
- `comprobar` mira la pieza la última. Si tropieza con otra, la que sobra es la que se está poniendo.
- `leer(entidad, marco=…)`: tras deshacer una simetría, el marco guardado no vale. Dentro de una orden se usa el que da el reactor.
- Los quiebros son relativos a la línea: `[posición, desplazamiento hacia donde se mira]`. Invertir la mirada cambia su signo; reflejar la guía, no.
- En una sección quebrada, cada corte lleva `contornos`; el relleno sigue usando `anillos`.
- Las cotas de una vista son líneas y textos con papel `cota`, no entidades `DIMENSION`: así cuentan para saber si la vista está al día y no dejan bloques sueltos al actualizar.

Pruebas: `tests/test_v14938_tejado.py`, `tests/test_v14938_vistas.py` y `tests/ventana_v14938_recorrido.py`.

### Fijos, brochales y agarres de la escalera, v1.49.39

| Módulo | Función |
| --- | --- |
| `fijos.py` | Fijos laterales y montante: datos, validación y `modulo`, la parte que se abre como una carpintería propia. |
| `cubiertas_huecos_recintos.py` | A qué recintos dan las ventanas de la cubierta, y sus unidades de `MEMORIACARP`. |
| `escaleras_agarres.py` | Agarres del recorrido de una escalera, su vista previa y la orden al soltar. |
| `cubiertas_estructura.py` | `_brochales_de_hueco` y `pares_sin_brochal`. |

Reglas que conviene no romper:

- Con fijos, `width` sigue siendo el hueco entero. La hoja, los símbolos y la manilla salen de `FJ.modulo(rec)`; el cerco, el vidrio fijo y la planta de los laterales, de `_piezas_con_fijos`. `_modulo=True` evita dos tapajuntas y dos protecciones.
- Un fijo a cero no se guarda: el registro de una carpintería sin fijos es el mismo de siempre.
- Los pares de un hueco con brochales se cortan por el **rectángulo** del hueco en los ejes del faldón; las correas, por el hueco real. Si a un lado no hay un par entero a menos de una separación, no se pone brochal y se avisa.
- Un par cortado sin brochal sale «SIN DATOS» en `ESTRUCTURAVERIFICAR`. Antes se daba por apoyado en el borde del hueco.
- `structure.brochales_en_piezas` lo pone `sincronizar_identidades`. Sin él (dibujos de la 1.49.38) no hay brochales en los huecos: `generar` no inventa identidades al leer, así que el dibujo se exporta igual que antes hasta que se vuelve a resolver su cubierta.
- La marca de una ventana de cubierta se guarda en la pieza (`mark`). `H.poner` la quita si cambia algo más que el punto; la vuelve a dar `memoria_modelo.preparar`.
- Una ventana de cubierta es del recinto de debajo: `repartir` recorre recintos y forjados de arriba abajo y se queda con lo que nadie tapa.
- Los agarres de la escalera no tocan sus datos: el gesto cambia el bloque por `ARQ_ESC_PREVIA`, que se retira al soltar o al volver a pedir agarres. Una escalera simétrica sigue siéndolo.

Pruebas: `tests/test_v14939_fijos.py`, `tests/test_v14939_brochales.py`, `tests/test_v14939_ventanas_cubierta.py`, `tests/test_v14939_agarres_escalera.py` y `tests/ventana_v14939_recorrido.py`.

### Sombras de los huecos, v1.49.40

| Módulo | Función |
| --- | --- |
| `sombras.py` | Tabla 18 (lamas), `voladizo` medido en el modelo y `combinar`. Puro: viaja a la extensión. |
| `sombras_fijas.py` | Lamas fijas, aletas y toldo de una carpintería: datos, piezas, planta y texto. |
| `balcones.py`, `balcon_tools.py` | `BALCON`: forjado de la clase «balcón» y su defensa, en un Deshacer. |
| `he_envolvente.py` | `superficies_voladizo` y `voladizo_hueco`; columnas de sombra del listado. |
| `he_huecos.py` | `_del_modelo` y `sombras_modelo`: retranqueo, voladizo y lamas. |

Reglas que conviene no romper:

- La opción «Del modelo» de `he_obstaculo` conserva la clave `retranqueo`: los dibujos antiguos ganan el voladizo y las lamas sin cambiar sus datos.
- Varias sombras se combinan tomando el **menor** Fsh; nunca se multiplican: el DA no lo dice.
- El voladizo se mide en secciones a lo ancho del hueco, a ambos lados de cada vértice: vale el menor vuelo y la mayor separación. Un forjado que no cubre todo el ancho, o que está por debajo del dintel, no cuenta. Si hay varios, el más próximo por encima.
- Con retranqueo, L se suma desde el acristalamiento (nota de la tabla 16).
- Entre dos ángulos de la tabla 18 se toma el valor que da menos sombra; fuera de ella, o con D/L > 1, Fsh = 1.
- Las aletas no tienen tabla: se dibujan y exportan, pero no se concede su sombra. El toldo es una protección móvil: pone `he_proteccion = otra` si no había otra.
- Cada elemento es un `IfcShadingDevice` con `host`: lamas `JALOUSIE`, toldo `AWNING`, aletas `USERDEFINED` con `ObjectType` «Aletas».

Pruebas: `tests/test_v14940_sombras.py` y `tests/ventana_v14940_recorrido.py`.

### Sombra geométrica, obstáculos y doble carpintería, v1.49.41

| Módulo | Función |
| --- | --- |
| `sombras_geom.py` | Puro. `leer_met` (julio de un clima de referencia), `hacia_el_sol`, `escena`, `Hueco`, `soleado` (unión de sombras), `factor` (directa, difusa y reflejada) y `perfil`. |
| `clima_referencia.py` | Carpeta de los `.MET` del CTE (para todos los proyectos) y el clima de la zona del proyecto. |
| `obstaculos.py`, `obstaculo_tools.py` | `OBSTACULOARQ`: prisma vecino, `IfcShadingDevice` USERDEFINED «Obstáculo remoto», fuera de las mediciones. |
| `doble.py` | Doble carpintería: segunda carpintería enrasada con la cara exterior, sitio y U del conjunto (UNE-EN ISO 10077-1). |
| `he_envolvente.py` | `sombra_geometrica`, `hueco_en_su_vidrio`, `perfiles` y `escribir_perfiles`. |
| `he_huecos.py` | `uh_efectiva`; el Fsh geométrico manda sobre las tablas cuando hay clima. |

Reglas que conviene no romper:

- La sombra es la **unión** de las sombras proyectadas sobre el vidrio (`geom.polygon.subtract`): nunca el producto ni el menor. Lo de cada elemento solo se informa.
- Cuenta la irradiación de julio (directa, difusa isótropa del cielo y reflejada del suelo con albedo 0,2), como Fsh;obst de qsol;jul. El sol se calcula en los días 1, 16 y 31; cada hora toma el más próximo.
- El vidrio es el de la carpintería **más exterior**: con doble carpintería, el de la segunda.
- El toldo, las persianas y las contraventanas son móviles: no entran en la escena. Entran el muro anfitrión (jambas y dintel), lamas, aletas, obstáculos y el resto del edificio.
- Sin clima o sin zona, se usan las tablas del DA y el motivo queda en `motivo_clima`.
- El azimut del `.MET` cuenta desde el sur, negativo al este. El perfil usa el mismo convenio y el azimut relativo crece en sentido horario.
- La segunda carpintería es otro `IfcWindow`/`IfcDoor` que rellena el mismo hueco, con id `<id>-doble`. Si no cabe, no se crea y se dice por qué.

Pruebas: `tests/test_v14941_sombras_geometricas.py`, `tests/clima_sintetico.py` y `tests/ventana_v14941_recorrido.py`.

**v1.49.42.** `clima_referencia.clave` reconoce un clima por la primera línea o por el nombre del fichero: el oficial (`zonaC3.met`, `zonaC3c.met`, `zonaAlfa1c.met`) o el del ejemplo del documento (`C3_peninsula`). En el IFC directo, `planta_de` devuelve la parcela para los obstáculos (`shading_kind = "obstaculo"`): se contienen en el `IfcSite`, no en una planta.

### Usabilidad, caracol y zona por municipio, v1.49.43

| Módulo | Función |
| --- | --- |
| `muros_vecinos.py` | Distancia libre a los muros paralelos de cada lado (`vecinos`), traslado que estira esquinas y muros en T (`comandos_traslado`) y candados (`SeguirCandados`). |
| `cotas_muro_modelo.py`, `cotas_seleccion.py` | Cotas «Vecino A» y «Vecino B» de la selección y su botón de candado (`alternar_candado`). |
| `cota_vecino_tools.py` | `COTAVECINO`, lo mismo por la línea de órdenes. |
| `menu_contextual.py` | Sección «Arquitectura» del menú del botón derecho (`ENTRADAS`, `entradas`, `completar`). |
| `ficha_unica.py`, `ficha_tools.py` | `FICHAARQ` y `-FICHAARQ`: ficha de uno, de varios iguales (solo lo cambiado) o de cada grupo de una mezcla. |
| `escaleras_caracol.py` | `Espiral`: la caracol con la interfaz de `Trazado`; `contrahuellas` radiales. |
| `escaleras_agarres.py`, `escalera_puntos_tools.py` | Agarres de punto nuevo y `PUNTOESCALERA`. |
| `rampas_trazado.py`, `rampas_pasamanos.py` | Rampas en L, en U y curvas: piezas (tramos, mesetas, arco) que se sueldan quitando las caras iguales y opuestas, bordes de la pisada; pasamanos por los bordes con `escaleras_pasamanos._tubo`, un `IfcRailing` por lado con `host` en la rampa. `soportes()` da las cajas de montantes o barrotes (cortadas bajo y sobre cada pasamanos) y `zocalo_local()` el zócalo, un `IfcRailing` propio; las tapas del zócalo recorren la sección al revés que sus caras laterales. |
| `rampas.py`, `rampa_tools.py` | Rampa BIM (`RAMPAARQ`, `-RAMPAARQ`); la recta se resuelve aquí: tramos y mesetas a partir del desnivel y la pendiente, sección longitudinal extruida a lo ancho (un sólido cerrado), DB-SUA 1, 4.3 e `IfcRamp`. Sigue el patrón de la escalera (INSERT con XDATA; crear y editar con `CrearEscalera` y `EditarEscalera` de `modulo` propio). Tipo `ramp` en los registros de tipos (`frame`, `sync`, `integrity`, `levels`…). |
| `guias.py`, `guias_tools.py` | Guías de construcción por grupos (`GUIA`, `GUIAS`): XLINE y CIRCLE de IngeCAD en capas `ARQ-GUIA-*` que no se imprimen; reutiliza `add_xline`, `add_circle`, `NewLayerCommand`, `LayerPropertyCommand` y `EraseCommand` en una sola orden compuesta. `simetricas()` da el par a ± una abertura (`abertura_de_texto`: grados o `8%`). |
| `esquina_muros.py` | `ESQUINAMURO`: `cruce()` de las líneas de referencia y `extremo_que_se_mueve()` (si el cruce cae dentro, se conserva la parte designada; si cae fuera, se alarga el extremo más próximo); los dos `reshape_wall` van en un solo `apply`. |
| `zonas_municipios.py` | Zona de cada municipio de Extremadura (CTE-DR-052/16), generado por `scripts/generar_zonas_extremadura.py`. |

Reglas que conviene no romper:

- **Candados.** Se guardan en el muro que sigue (`candados`: vecino, lado y distancia libre). `ArchitecturalRegeneration` y `reactor.SyncCommand` ejecutan `SeguirCandados` tras regenerar, en el mismo Deshacer; si traslada algo, vuelve a regenerar. Un candado cuyo vecino ya no existe o ya no es paralelo no se fuerza. Las copias no lo heredan (`sync`, `CAMPOS_CLONADO_MURO`).
- **Menú contextual.** IngeCAD 0.8.0 no ofrece gancho: el plugin escucha la pulsación del botón derecho en el viewport (IngeCAD abre su menú al pulsar) y completa el `QMenu` cuando se muestra. No sustituye ningún método del anfitrión.
- **Ficha de varios.** `cambios` nunca copia lo que identifica o sitúa a cada elemento (`PROPIOS`). Todo va en un `SafeArchitecturalCommand` con `validar_conjunto`.
- **Caracol.** Menos de una vuelta (`GIRO_MAXIMO`), para que la planta no se solape. La huella se mide en la línea de huella (centro, o a 50 cm del núcleo si mide más de 1 m). Se comprueba como tramo curvo y sale como `SPIRAL_STAIR`.
- **Zona por municipio.** `origen_zona = "documento"`: prevalece sobre la tabla del Anejo B y se valida contra el documento, como la de la tabla.

Pruebas: `tests/test_v14943_*.py` y `tests/ventana_v14943_recorrido.py`.


### Proyecciones y documentación, v1.49.66

Base 4cae613 (v1.49.65): se conserva el DB-HR. El encargo originalmente numerado 1.49.64 se entrega como 1.49.66 por indicación posterior del propietario de trabajar sobre el main acústico.

- `proyecciones` lee forjados, cubiertas resueltas y escaleras. Persiste una definición de conjunto y la procedencia de los trazos, no otro edificio. La entrada canónica no depende de la fecha. Actualizar sustituye solo lo propio mediante órdenes nativas en `SafeArchitecturalCommand`. `plantas_referencia` excluye expresamente sus capas y marcas: ni siquiera viajan como referencia 2D.
- `proyecciones_tools` comparte `ejecutar` entre ficha y texto. El usuario decide el nivel receptor, encima/debajo e impresión. Capas por nivel, trazos y no imprimibles por defecto.
- `ayuda.dialogo` devuelve el nombre elegido; nunca despacha otra herramienta dentro de la ayuda. `AyudaArqTool` termina primero y usa después `PluginContext.run_command`. `ayuda.ejecutar` vuelve a comprobar registro y perfil.
- `seleccionar_arq` reutiliza `ficha_unica.clave`, la categoría de muro y `fase_efectiva`. Compara espesor con TOLERANCIA, sin cuantizarlo. La única salida con efecto es `ctx.select`; no hay orden de edición ni historial.
- `impresion_arq` reutiliza integridad, estados de vistas, proyecciones y cotas. En 0.8.0, sin gancho de impresión, un filtro de eventos Qt añade una etiqueta al `PrintDialog` público al mostrarse, sin sustituir métodos del anfitrión. `retirar` limpia el filtro; en 0.8.0 se consulta también el gestor público para no intervenir después de desactivar y se sustituye el observador propio al recargar. Se propone un evento público antes de imprimir en el informe.
- `cotas_pendiente` lee las caras del contrato, calcula el gradiente de la cara superior escogida y dibuja con `AddDimensionCommand`. Comparte una lectura durante la actualización, conserva la identidad y no altera fuente ni contrato. La cota porcentual es un símbolo nativo con texto derivado; su longitud gráfica no es una cantidad del edificio.
- `cota_cadena_tools` conserva los puntos pendientes en la herramienta hasta Intro. Usa el constructor existente `dimension_commands`, estilo ARQ y capa de la cota de partida; Esc no escribe nada y la confirmación tiene un solo Deshacer.
- La actualización de vistas ya conservaba notas independientes: se añade la prueba de línea, texto, bloque y dimensión, con Deshacer/Rehacer; no se cambia `VistaArq`.

Pruebas: `test_v14966_*.py`, `ventana_v14966_recorrido.py`; evaluación separada en `EVALUACION_ESQUELETO_v1.49.69-dev.md`. No se añade el motor externo al núcleo ni al paquete compartido.


### v1.49.71-dev: lecturas acotadas y escrituras atómicas (auditoría de la 1.49.70)

- `lectura_acotada.py` (viaja también a `arq_shared`): `leer_fichero` comprueba el tamaño antes de leer; `descomprimir_gzip` y `leer_miembro` (ZIP) leen por bloques con tope de salida, y `leer_miembro` rechaza una razón de compresión mayor que `RAZON_MAXIMA` (100); `leer_respuesta` acota una descarga; `json_acotado` y `leer_json` rechazan NaN, infinitos, claves duplicadas y el anidamiento que agota la pila. La usan `biblioteca_termica.leer_bytes`, `catalogo_constructivo._ficheros` (además, recorre carpetas sin seguir enlaces simbólicos y limita la suma leída), `bc3.leer`, `tipologias.leer_biblioteca`, `plantagen_lectura.leer` y `roundtrip.leer_cambios`.
- `biblioteca_termica.descargar` va al commit `COMMIT_DESCARGA` (no a `master`), comprueba `SHA256_DESCARGA` antes de escribir nada y guarda la copia con `escritura.abrir_atomico(..., binario=True)`.
- `parcelario_tools.etiquetas_xdata`: ARQPARCELA en grupos 1000 de 200 caracteres ASCII. `datos_de` no lee el formato anterior (un solo grupo, UTF-8): la parcela aparece sin datos.
- Escrituras atómicas: el GML de la parcela (`parcelario_ficha.escribir_gml`), el `.arqcambios` de IngeTrazo (`_arq_edit.export_changes`, antes con un `.tmp` de nombre fijo) y el BC3 (`mediciones._guardar`, ahora con la misma ayuda).

### v1.49.70-dev: lecturas por orden y deuda técnica

`indice_orden.lectura` conserva una tupla de entidades únicamente durante un
cálculo. Sus mapas por clase BIM y por nivel declarado y sus frentes de armario
se preparan al pedirlos. El contexto se restaura con `finally`, también entre
dibujos anidados; fuera de la orden no se retiene el índice ni el documento.
No se indexan fases de escritura y no se sustituye ningún objeto del anfitrión.

`calculos_orden` abre ese ámbito para los paneles y variantes textuales de
cumplimiento, expediente y mediciones. Llama a sus motores existentes, cuyos
ficheros permanecen intactos. `exchange.build`, ARQVALIDAR y el cálculo de las
vistas comparten la misma lectura. Regenerar abre un ámbito solo para planificar
los recintos, después de sincronizar las fuentes y antes de escribir resultados.

Los colaboradores de carpintería reciben los controles existentes y reutilizan
los mismos validadores. Los callbacks que leen variables todavía no construidas
se resuelven al llamar; los que solo necesitan controles ya creados se enlazan
con `functools.partial`. La conversión separa lectura, detección y reconocimiento;
el esqueleto separa iniciación, búsqueda de eventos e iteración. El validador del
contrato mantiene el orden de comprobación y el primer mensaje de error. Las
herramientas de vista conservan la clase Tool inyectada y sus métodos públicos.

`tests/escenario_grande.py` genera el edificio sintético;
`scripts/medir_rendimiento.py --plantas 6 --salida medida.json` mide las ocho
operaciones. Sin esas opciones conserva el banco de amueblado anterior, que
ahora reside en `scripts/medir_amueblado.py`. Las pruebas grandes llevan `lenta`
y se ejecutan expresamente con `pytest -m lenta`; la batería habitual las excluye.
La caracterización previa está en `tests/referencias_v14970/`: las huellas no
cuantizan geometría. El informe de entrega recoge los barridos que permanecen
en los motores reservados y en las transacciones de regeneración y vistas.


### v1.49.72-dev: lectura compartida y separación de responsabilidades

`cumplimiento`, `expediente` y `planta_recintos` reutilizan `indice_orden.entidades`
solo durante los cálculos envueltos por `calculos_orden`. La zona reservada no se
modifica fuera de esas sustituciones. El índice no interviene en las escrituras.
La lectura de cubiertas de `fotovoltaica_he5` usa el mismo índice: solo se alcanza
al superar 1000 m² construidos, por lo que también se prueba con seis plantas.

`registro_ordenes` conserva el inventario exacto, y `__init__` ensambla el
PluginSpec manteniendo las reexportaciones. Las fichas viven en `fichas_*`; los
auxiliares de entrada de muros que no necesitan interfaz están en
`validacion_muros`. `muros_*` agrupa cada familia de interacción y
`regeneracion_*` comparte el diario del comando central sin crear otro Deshacer.

`anfitrion` concentra los internos comprobados y sus degradaciones. Se ensaya
IngeCAD 0.8.1; no se vuelve a probar 0.8.0. La guardia AST impide dispersar estos
accesos. La propuesta de puntos públicos, incluido before_print, es documental.

`geom.tolerancias.DOMINIOS` declara valor, dominio, procedencia y motivo de los
criterios centralizados. No se igualan la soldadura, los encuentros, las vistas
ni la banda térmica por compartir unidades. Las funciones compartidas ofrecen
nombres públicos en español; los alias anteriores conservan los consumidores
internos de los módulos reservados.

La prueba de pureza analiza el bundle sin importarlo y vigila los imports de
editor durante propuestas y geometría de puerta, ventana y armario en IngeTrazo.
El respaldo y el clon conservan su método: reducirlos sin declarar el ámbito de
las fábricas pondría en riesgo la recuperación. Los estudios numéricos no
cambian resultados normativos. Véase `../INFORME_v1.49.72-dev.md`.

### v1.49.73-dev: opciones de la línea de órdenes en IngeCAD 0.8.2.1

La versión ensayada es IngeCAD 0.8.2.1, commit
`6ba2c2fb8447da6d3f2255c856b027559fb57ad4`, e IngeTrazo 0.6.6. La CI queda
anclada a esas fuentes; las versiones anteriores no se vuelven a ensayar.
`anfitrion.preparar_opciones` conserva las respuestas de los handlers y prepara
las pistas explícitas de los botones con `shown_options`, la función pública del
anfitrión. Las listas `#n`, los estados de los conmutadores y las barras que forman
parte de una etiqueta se resuelven aquí, sin duplicar la conversión en cada orden.
Las abreviaturas ambiguas no eligen silenciosamente la primera opción.

El recorrido `tests/ventana_opciones_v14973.py` utiliza MainWindow, ToolController,
CommandLine y los botones reales. Para cada opción compara el estado, el aviso,
los mensajes, los diálogos, los metadatos BIM, los parámetros y el historial con
la entrada escrita. Recorre los menús siguientes y aísla los dibujos y los
archivos de usuario de cada medición. La selección de fuentes y los recorridos
con puntos se comprueban por separado. Las variantes con guion no pueden abrir
fichas ni selectores de archivo.

Los colores de validación de parcela se ajustan a la paleta efectiva con una
relación de contraste mínima de 4,5. El icono de perspectiva utiliza el trazo
adaptable del anfitrión. Las capturas se obtienen de widgets reales con Qt
`offscreen`; no son diseños simulados.


### v1.49.73-dev: datos del expediente sin otro motor normativo

`expediente._superficies` añade identidades y unidades a las filas medidas por
SUPERFICIES sin modificar esa tabla; reutiliza la agrupación y el acumulador.
`_envolvente` resuelve el vínculo por `tipologias.tipologia_de`, igual que el
recuento de soluciones. La edición autonómica pendiente se distingue de una
edición cotejada en `normativa_fuentes.EDICIONES_PENDIENTES`.

El argumento opcional `datos_calculo` de `cumplimiento.evaluar` recoge los
valores producidos por las comprobaciones. Viaja por `bloque_recintos`,
`seguridad_filas`, `acs_he4` e `incendio_si`. El llamador normal no lo necesita.
`alturas_evacuacion` comparte las fórmulas preexistentes con instalaciones;
ACS entrega la misma serie mensual que utiliza al redactar HE 4. No se analiza
texto ni se crea otro motor normativo. No añade dependencias al núcleo.

El generador `scripts/generar_ejemplos_arqexp.py` procede de la respuesta de
Claude del 28-12-2026 y es una herramienta de pruebas, no del plugin. Sustituye
las identidades aleatorias solo dentro de su contexto y guarda los DXF. La
referencia autorizada anterior a C está en `tests/referencias_v14973_C/`.
`test_v14973_ejemplos` retira únicamente las claves aditivas permitidas y
contrasta el resto; su prueba lenta repite el generador y compara los bytes.


### v1.49.74-dev: IngeCAD 0.8.3 y persistencia real

La versión de ensayo es `383536be9f1b76920c63a2e69fb69c52da5f1dd9`, etiqueta
`v0.8.3`, con IngeTrazo 0.6.6. `anfitrion.py` conserva la 0.8.2.1 como anterior
admitida, sin volver a probarla ni añadir ramas de compatibilidad.

La biblioteca Rust es opcional: las pruebas exigen carga efectiva de ABI 5 en
`INGECAD_NATIVE=1` y ausencia de carga en `0`. Los conversores de DWG se preparan
con `scripts/preparar_conversores_prueba.py`: paquete oficial anclado y SHA-256,
sin incorporar binarios al repositorio ni al instalable. La CI tiene cuatro
combinaciones (Windows/Linux por motor nativo activado/desactivado).

`tests/test_v14974_persistencia.py` guarda y abre ambos ejemplos y seis plantas
por el anfitrión, incluyendo fragmentación XDATA y desborde XRECORD, parámetros,
niveles y marcos. Los JSON y la huella deben ser idénticos; las coordenadas del
marco, reexpresadas por DWG en decimal, se contrastan con `soldadura.TOLERANCIA`,
sin redondeos. `test_v14974_apertura.py` usa MainWindow y preparación anticipada
reales; `test_v14974_seleccion_y_dibujo.py` compara geometría, visibilidad, orden
y edición deshacible. El recorrido de opciones de la v73 se conserva íntegro.

El detalle de los 56 commits, los contrastes y sus límites está en
`IMPACTO_IngeCAD_0.8.3_v14974.md`. Revisar un cambio de empaquetado del anfitrión
no acredita haber ejecutado esa distribución.

La escritura numérica de IFC usa `repr(float)` para conservar el dato al
releerlo: no limita los valores a doce cifras ni convierte valores pequeños
en cero. El contraste está en `test_v14974_ifc_por_orden.py`: además del
esquema EXPRESS, mide por otro motor la intersección real de los cortantes
con sus anfitriones. Un cortante sobresale de la pared para evitar caras
coincidentes y ese exceso no es volumen descontado. Los GlobalId se cotejan
en dos exportaciones y tras editar otro elemento.

`partidas_ifc.py` traslada las asignaciones existentes del proyecto; no calcula
cantidades de presupuesto. La función procede de la clave del grupo dueño de
la medición. El lector independiente de pruebas interpreta `~K` sin valores
predeterminados: cuantiza partes y dimensiones, multiplica y cuantiza la
cantidad con `Decimal` y `ROUND_HALF_UP`. Se exige igualdad exacta; ningún valor
de esa comparación vuelve al modelo ni a los archivos.

`ficha_procedimiento_simplificado.py` escribe HTML y CSV desde la trazabilidad
opcional de `he_global_modelo.medir`; sin esa opción, el resultado del dueño
permanece igual. No hay un cálculo térmico paralelo. Los datos no finitos se
rechazan antes de escribir. Cada archivo se reemplaza atómicamente; el par
lleva huellas comunes para reconocer una entrega incompleta. Los nombres de
programas de certificación se limitan al estudio documental.

La opción `ifc_energia` se prepara desde `he_global_modelo` y
`he_limites_espacio`: son caras y clasificaciones del mismo dueño de DB-HE.
`ifc_energia.py` valida el intercambio y conserva fuentes y ausencias;
`ifc_limites_espacio.py` solo escribe las entidades IFC4. La comprobación de
cierre usa la soldadura existente y completa los vértices en T sin mover las
aristas. Las correspondencias se cortan por su área común, sin emparejar caras
parcialmente distintas. Una frontera lógica sin soporte físico se representa
como `IfcVirtualElement`, nunca como una losa inventada. La API y las pruebas
conservan la exportación habitual con la opción desactivada.

La matriz de contratos, orígenes, validación y límites está en
`EXPORTACIONES_v1.md`. `recorrer_comprobaciones_v14974.py` permite comparar los
recorridos de CUMPLIMIENTOCTE y EXPEDIENTEARQ de dos fuentes explícitas sobre
un mismo DXF, sin regenerar referencias para hacerlas pasar.

La CI ejecuta la matriz en PR y en `push` a `main`/etiquetas `v*`; los respaldos
de la rama no duplican el recorrido completo. Las pruebas construyen un paquete
provisional para verificar su contenido y su carga aislada, que no se sube como
instalable. La construcción de entrega se ejecuta tras superar la matriz, solo
en esos `push`. Evidencias y registros se conservan tres días, instalable siete.
`preparar_publicacion.py` obtiene SHA-256 de los tres archivos construidos y
prepara sus notas, sin publicar por sí mismo. La Release solo se crea para una
etiqueta, con `GITHUB_TOKEN` y `contents: write`; no se añaden secretos. Esta
propuesta no crea una etiqueta ni publica una Release por su cuenta.
