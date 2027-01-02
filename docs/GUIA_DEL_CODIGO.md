# Guía del código de ARQBIM-CTEX

Versión de referencia: **1.49.78-dev**.

Esta guía describe la organización vigente para estudiar y mantener el plugin.
El uso de las órdenes está en [el manual](MANUAL.md). Las decisiones anteriores,
sus motivos, las atribuciones y los ensayos desde R24 hasta la v1.49.76 se
conservan íntegros en [HISTORIAL_DECISIONES.md](HISTORIAL_DECISIONES.md).
Las novedades posteriores se consultan en CHANGELOG.md y en los informes de versión.

## Anfitriones y entrega

Se trabaja con **IngeCAD 0.8.3** e **IngeTrazo 0.6.6**. No se ensayan versiones
anteriores ni se añaden rutas de compatibilidad. Las comprobaciones de capacidades
heredadas pueden permanecer; no justifican usar API privada del anfitrión.

La instalación tiene dos carpetas: `arquitectura_ingecad/` y
`arquitectura_ingetrazo/`. El cargador de IngeCAD exige que el identificador de
PluginSpec coincida con su carpeta. `__init__.py` publica el PluginSpec y la
versión; `registro_ordenes.py` mantiene el registro de herramientas, menús,
eventos, perfiles y alias. No se necesita otra copia llamada `arquitectura/`
o `ingetrazo_ext/`.

`scripts/empaquetar.py` construye el instalable y el dosier de fuentes.
`scripts/bundle_roundtrip.py` genera `arquitectura_ingetrazo/arq_shared/` desde
los módulos propios que deben viajar al modelador, con manifiesto SHA-256.
No se mantiene ni se edita esa copia generada. `tests/conftest.py` también la
prepara antes de las pruebas, sin escritores concurrentes del mismo paquete.

## Fuente de datos y recorrido de una edición

El DXF es la fuente del modelo. Cada elemento conserva su identidad BIM y su
registro en XDATA. Los contornos, símbolos, rótulos, sólidos y vistas son
representaciones derivadas. `frame.reconcile` interpreta los cambios CAD
antes de reutilizar un registro; el manejador DXF no sustituye a la identidad BIM.

1. La herramienta recoge valores y designaciones, usando la ficha o sus mismos
   campos de texto en `-ORDEN`.
2. Los validadores del elemento preparan una orden completa antes de ejecutarla.
3. `transactions.SafeArchitecturalCommand` agrupa cambio, regeneración y efectos
   derivados en un solo Deshacer. Un fallo revierte el conjunto.
4. `wall_network.RegenerateContoursCommand` regenera encuentros y recintos con
   `geom.bands`, `geom.junctions`, `geom.spaces` y `space_envelope`.
5. Planta, vistas y exportación parten de esa geometría común. Una vista
   desactualizada se señala y se actualiza mediante su propia orden.

Las estancias se miden por las caras interiores de muros y particiones. La
superficie normativa no se confunde con la cantidad de una partida.

## Mapa de módulos

| Responsabilidad | Módulos y punto de entrada |
| --- | --- |
| Geometría pura | `geom/`: `polygon`, `soldadura`, `junctions`, `bands`, `spaces`, `solids`, `vistas`, `esqueleto_cubierta`, `indice_cajas`. No importa servicios superiores ni anfitriones. |
| Registros y edición | `architectural` lee/escribe XDATA; `architectural_v10` crea y edita muros y huecos; `frame`, `validacion_fuentes`, `esquemas_modelo` y `roundtrip_model` comprueban las fuentes y sus campos. |
| Interacción con muros | `wall_tools` conserva reexportaciones; `muros_trazado`, `muros_defensas`, `muros_paralelos`, `muros_division`, `muros_edicion`, `muros_interaccion` y `muros_recintos` contienen las operaciones separadas. `wall_operaciones` aporta la mecánica común. |
| Pilares y forjados | `columns`, `column_tools`, `slabs`, `slab_tools` y `recubrimientos_pilar`; `wall_constraints` resuelve alturas vinculadas a niveles o cubiertas. |
| Carpintería | `openings`, `carpentry`, `curved_carpentry`, `opening_tools`, `fichas_carpinteria`, `fichas_carpinteria_lectura` y `fichas_carpinteria_vista`. El mismo registro alimenta planta, piezas 3D y alzado. |
| Armarios y muebles | `cabinets`, `cabinet_tools`, `muebles_catalogo`, `muebles_vistas`, `muebles_edicion`, `muebles_pared` y `muebles_miniaturas`. El punto de inserción está en el suelo y el montaje se expresa respecto a su planta. |
| Niveles y capas | `levels`, `level_layers`, `parameters_arq`, `tipologias` y `tipologias_tools`. La capa aplica visibilidad, inutilización y bloqueo mediante los mecanismos del anfitrión. |
| Recintos y superficies | `muros_recintos`, `space_envelope`, `superficies`, `superficies_calculo`, `unidades_tools` y `particiones_virtuales`. `mismo_anillo` compara contornos cíclicamente con tolerancia sin modificar coordenadas. |
| Cubiertas y estructura | `cubiertas` resuelve y valida la solución; `cubiertas_tools` recoge sus parámetros; los módulos `cubiertas_*` derivan representación, huecos, estructura y pluviales de la misma solución. |
| Vistas derivadas | `vistas_arq`, `vistas_edicion`, `vistas_origen`, `vistas_modelo`, `vistas_reactor`, `vistas_cotas`, `alzados_edificio` y `perspectiva_*`. La edición desde una vista actúa sobre su fuente con una transacción. |
| Selección y propiedades | `arq_properties`, `paleta_arq`, `double_click`, `crear_similar`, `muros_agarres`, `cotas_seleccion` y `menu_contextual`. Doble clic edita; Crear similar consume una definición temporal una sola vez. |
| Conversión de planos | `conversion_plan` coordina clasificación y confirmación; `conversion_*` separan trazos, curvas, rangos, huecos y evidencias. `entrada_revisada` valida procedencia, SHA-256, escala y estados. |
| Comprobaciones | `cumplimiento`, los motores por DB, `datos_cte` y `normativa_fuentes`. `ruido_hr` y `acustica` contienen las comprobaciones acústicas. Los datos ausentes no se convierten en cumplimiento. |
| Diagnóstico | `quality`, `integrity`, `diagnostico` e `incidencias_ejecucion`: defectos de fuente, coherencia, diagnóstico de exportación y avisos recuperables. |
| Intercambio | `exchange`, `ifc_directo`, `ifc_energia`, `bim_export`, `expediente`, `bc3`, `roundtrip` y `sync`. Los contratos están en `docs/CONTRATO_*.md` y [EXPORTACIONES_v1.md](EXPORTACIONES_v1.md). |

Los nombres del mapa son responsabilidades, no capas intercambiables: el núcleo
geométrico no debe importar fichas, catálogos ni órdenes para resolver una figura.
El inventario exacto de módulos se obtiene del dosier que genera el empaquetador.

## Fichas y contextos

`contextos_carpinteria.py` declara cinco dataclasses para actualizar, leer,
cambiar clase, cambiar referencia y elegir tipo. Cada contexto conserva referencias
a los controles y a las funciones de su propia ficha; no copia un estado global
ni crea otra validación. Los callbacks admiten los argumentos de señal que ya
recibían. `fichas_carpinteria_lectura` conserva sus funciones públicas y sus alias.

`conversion_contextos.py` declara los contextos de emisión, lectura de fuentes y
detección de tramos. La clasificación, los avisos y los conjuntos de confirmación
siguen siendo los de la misma conversión. Ningún contexto se guarda en el DXF.

Las ocho firmas que transportaban controles o dependencias quedan reducidas.
Las cuatro firmas largas restantes se justifican individualmente en
`tests/test_v14978_contextos.py`: interfaz de edición, estado del frente de
cubierta, magnitudes normativas de dotación y fábrica de recintos.

`linea_campos` interpreta valores, `linea_fichas` reutiliza las definiciones de
las fichas y `linea_configuracion` interpreta los parámetros generales. Las
variantes con guion no abren diálogos ni selectores de archivo.

## MEMORIACARP vigente

La representación actual es **6**, declarada en `memoria_plano.VERSION`.
`memoria_tools` coordina ficha, línea de órdenes, ámbitos y Actualizar;
`memoria_plano` conserva definición, marcas, versión y estado;
`memoria_dibujo` dibuja fichas, cotas, rótulos y tabla desde esa definición.
No debe repetirse el cálculo de igualdad de tipos en la interfaz.

La representación guardada y la huella permiten detectar un plano desactualizado.
Actualizar reconstruye el plano y las marcas en la misma transacción; no se
regeneran referencias de pruebas para aceptar otro dibujo. Puertas, ventanas y
armarios usan sus piezas y posiciones reales; las manillas y tiradores conservan
sus diferencias de función y representación.

## Lecturas, índices y cachés

`indice_orden.lectura` crea un ámbito por documento y orden; las lecturas anidadas
reutilizan el mismo índice. `memoria_lectura` cachea `levels.load`,
`general_options` y `opening_level` únicamente dentro de ese ámbito. Devuelve
copias para que un consumidor no altere la lectura de otro. No cachea errores y
no deja datos entre órdenes, documentos ni pasos de Deshacer.

`entidades_de_orden` sustituye recorridos completos repetidos. Las fases que
escriben y luego vuelven a leer requieren un ámbito nuevo, no una copia antigua
del dibujo. `previsualizacion_lectura.por_revision` conserva una sola entrada por
herramienta, documento y revisión pública. Sin revisión disponible no cachea.

`geom.indice_cajas.IndiceCajas` solo descarta candidatos que no pueden coincidir;
las decisiones finales mantienen sus pruebas geométricas y el orden original.
`cubiertas.resolver` valida la solución terminada una sola vez. Las lecturas
externas a esa construcción siguen validando: la suspensión tiene ámbito local.
`ifc_energia._emparejar` indexa los grupos opuestos conservando el orden FIFO.

Las miniaturas tienen un límite de 256 iconos y 16 MiB de imagen en memoria,
con retirada de lo menos recientemente usado, y 32 MiB de PNG en disco, con
retirada del más antiguo. La limpieza solo reconoce nombres de caché propios.
La caché es prescindible: los fallos de disco no impiden mostrar una pieza.

## Extensión de IngeTrazo y contratos

`arquitectura_ingetrazo/arquitectura_bim.py` valida antes de importar.
Los auxiliares `_arqbim_*` y `_arq_*` son parte de nuestra extensión, no cambios
en IngeTrazo. Los módulos que viajan no pueden importar IngeCAD al cargarse.
`_arqbim_sync.huella` incluye posiciones, aristas, anillos exteriores e interiores,
orientación y marca de cara interior; ignora el aspecto y el orden de almacenamiento.
Compara coordenadas exactas, sin redondearlas para reconocer puntos.

El IFC directo conserva los GlobalId derivados de la identidad BIM e incorpora
`ARQ_Origen` en IfcProject con la misma huella que el expediente. El IFC del
modelador tiene sus propias identidades y no sustituye esa fuente para enlazar
versiones. Los ejemplos inventados de [juego_comun/](juego_comun/LEEME.md) se
comparten como datos; no se importa código de los otros programas del ecosistema.

MEDICIONESARQ permanece como medición sin valorar para funcionar de forma
independiente. MEDICIONES-CTEX es dueño del BC3 valorado y de los criterios de
partidas; MEMORIAS-CTEX es dueño de la redacción y los datos administrativos.
Rigen [AGENTS.md](../AGENTS.md) y [COORDINACION_ECOSISTEMA.md](COORDINACION_ECOSISTEMA.md).

## Convenciones para cambios nuevos

- Una instrucción por línea, nombres descriptivos y comentarios en español que
  expliquen el porqué. Cada módulo nuevo lleva SPDX `GPL-3.0-or-later` y `# Resumen:`.
- Las API públicas se llaman por su nombre público. Las reexportaciones deliberadas
  se declaran en `__all__`; los nombres de la biblioteca estándar no son API del plugin.
- No se añade una dependencia al núcleo sin autorización. No se cambia otro
  repositorio ni se importa código de otro programa del ecosistema.
- Los números del modelo no se redondean. Las capas declaran espesores decimales:
  su suma es exacta antes de convertir al tipo numérico del modelo. La tolerancia
  agrupa tipos al mostrarlos, sin cambiar sus datos. Al leer un tipo que ya tiene
  un espesor declarado coherente con esa suma, se conserva su valor nominal.
- Las tolerancias tienen nombre, unidad y motivo en `geom.tolerancias.DOMINIOS`.
  La identidad geométrica usa distancia y soldadura, nunca `round()` como clave.
- `null` lleva su motivo y significa que no consta. Cero declara una ausencia
  conocida. NaN e infinito se rechazan o se declaran ausentes según el contrato.
- Los lectores tienen topes y rechazan claves duplicadas y entradas dañadas con
  un mensaje. Un consumidor puede comprobar y avisar; no sustituye el dato del dueño.
- Los perfiles `2D`, `2D+BIM` y `2D+BIM+Normativa` consultan
  `perfiles.incluye(perfiles.perfil_activo(), minimo)` para ofrecer funciones;
  no cambian el modelo ni sus datos guardados.
- Una orden equivale a un Deshacer. La ficha y `-ORDEN` comparten validadores.
  No se modifica la herramienta Curvas3D sin decidir antes la representación que
  debe conservarse; su estudio está en el informe de esta versión.

## Comprobación y mantenimiento

Primero se añade la prueba que reproduce el problema. No se regeneran referencias
ni huellas para hacerla pasar. El inventario inicial de guardas de v1.49.77 está
anclado por SHA-256: sus excepciones solo disminuyen.

La batería usa `ARQ_PERFIL=termico`; las pruebas específicas cambian al perfil que
necesitan. El recorrido de opciones se ejecuta en una ventana real y compara
teclado y botones con las mismas condiciones de cursor, conservando el modelo,
el historial y el estado de la herramienta en la comparación.

La aceptación exige batería normal, `-m lenta`, cadena IFC, recorrido de opciones
e instalable en Windows y Linux, con y sin la biblioteca nativa de IngeCAD.
`scripts/medir_rendimiento.py` mide el mismo dibujo antes y después en procesos
nuevos y compara las huellas de las salidas. Se conserva la evidencia aunque una
ejecución falle; un tiempo menor no autoriza a cambiar un resultado.

## Procedencia y licencias

El frente de `geom/esqueleto_cubierta.py` adapta `roof_tile_tool.py`, v1.3, de
Pesi, árbol `324fd60ff00039b8069479dd5154e923fa63fb21`, blob
`8eba7e28983b8bd61f62bfbad0e596b4ffc65bd6`. Se conserva **Copyright (C) 2026
Pesi (pesi3d.de)** y **GPL-3.0-or-later**, incluido «o posterior». ArchXQ se
estudió como referencia; la adaptación parte del origen indicado. No usa
`bpypolyskel`. Las ampliaciones y sus límites están documentados en el historial.

`geom/barras.py` adapta la convención de marco y cierre de OpenTrace BIM, blob
`64fecde211b4b4ce18136d0915b34e1b0546293f`, GPL-3.0-or-later, con el crédito
a Leandro Lopes y la procedencia de [ESTRUCTURA_CUBIERTA_R34.md](ESTRUCTURA_CUBIERTA_R34.md).
Las demás atribuciones, estudios y decisiones anteriores se conservan en
el historial y en las cabeceras de sus módulos. No se usa ninguna biblioteca de SketchUp.
