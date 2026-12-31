# Informe de ARQBIM-CTEX v1.49.77-dev

30-12-2026 · Propuesta en preparación para revisión e integración de Claude.
Rama `codex/v1.49.77-dev`, base `ba060817b5c9214e8150589c0f9202f7464b12d0`.

## Estado de la entrega

Bloques A y B completados y probados localmente. C en curso; D y E pendientes. Esta versión
no acredita aún la aceptación global de Windows/Linux, ambos modos nativos,
batería completa, lentas, cadena IFC y recorrido de opciones.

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

## C. Separación de capas (primera parte)

La geometría ya no importa servicios superiores: las seis excepciones iniciales
quedan resueltas. Las clases de elementos y la selección pura de datos viven en
`dominio/`, una capa que tampoco puede importar la geometría ni los anfitriones.
Se trasladan, sin duplicar algoritmos, las primitivas de secciones y perfiles,
línea quebrada, recorte de recubrimientos y límites de huecos. Los módulos
originales reexportan su API pública. El paquete de IngeTrazo incluye ambas capas
y carga sus datos por la identidad de su carpeta, sin importar IngeCAD.

Comprobación local: **85 correctas**, incluidas guardas, pureza de la copia
compartida, edición en IngeTrazo, pilares y recubrimientos. Falta cerrar la
publicación de los símbolos privados entre módulos; C no se declara terminado.

## Medición de partida

Se utiliza una copia separada e intacta de la v1.49.76. Cada repetición abre el
mismo DXF en otro proceso. El contador y la normalización de UUID, fecha y versión
del productor son los del banco existente. Se conservan las magnitudes sin redondear.
En seis plantas las ocho operaciones terminan tres veces con resultado determinista.
El caso mayor tiene doce plantas: 1200 muros, 624 carpinterías y 504 recintos;
se compone con los mismos constructores, sin ampliar la validación del generador
original limitado a seis. La comparación después se añadirá al cerrar D.

## Pendientes

Completar C, D y E; sustituir esta sección por los resultados y límites al
terminar. Curvas3DTool se estudia y se propone su criterio; no se cambia su dibujo.
El manual Markdown lleva las novedades; no se generan Word/PDF sin petición
expresa del propietario, según el encargo.

## Listas iniciales de excepciones

Las listas finales se obtienen restando exclusivamente las entradas resueltas;
se incorporarán aquí al cerrar los bloques de saneamiento.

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
