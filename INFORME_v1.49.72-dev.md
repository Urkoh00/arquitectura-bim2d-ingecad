# Informe de v1.49.72-dev

Base: `c6ce77b999c8cd37c74a452d7c15eac6d57a13bb` (v1.49.71-dev). **Integrada en `main` mediante `ebffa4b3a01135cfadb1a767cc6e017570523d7a`, tras superar la CI completa en Linux y Windows.** Se fusionaron primero el PR #4 y después el PR #3, con commits de fusión y sin reescribir la historia. La referencia `integraciones/v1.49.72-dev` conserva el estado integrado. No se ha modificado ni enviado ninguna propuesta a los anfitriones.

## Entorno y referencias

Se utiliza IngeCAD **0.8.1**, rama oficial `release-0.8.1`, commit `42a39660198e48f44cd427f967174fe8cc7f7da6`, e IngeTrazo **0.6.6**. Python 3.12.14, Qt 6.11.3 y ezdxf 1.4.5. Las pruebas Qt de esta entrega son automáticas con plataforma `offscreen`; no certifican un recorrido en Windows ni una sesión de ventana visible. No se vuelve a ensayar IngeCAD 0.8.0. La CI también se ancla al commit oficial de 0.8.1: aún conservaba el de 0.8.0. Su prueba de configuración rechaza la referencia anterior y acepta la nueva; después se repite con Pytest. La guardia de pureza del bundle entra en la batería que ejecuta la CI.

Antes de editar el núcleo se guardaron dos repeticiones de las ocho operaciones del banco, para una y seis plantas, el inventario de las tres especificaciones, las métricas AST y las caracterizaciones. Se conservaron en el primer commit de la rama. El manifiesto `docs/evidencias_v14972/base/SHA256_REFERENCIAS.json` permite comprobar que no se han regenerado. Los dibujos son sintéticos.

## Lectura compartida

Se sustituyen diez recorridos de lectura en `cumplimiento`, `expediente` y `planta_recintos`, con sus imports de `indice_orden.entidades`. En `fotovoltaica_he5` se sustituye otro recorrido de cubiertas, alcanzable al superar 1000 m² construidos. `mediciones.py` no se modifica. Los envoltorios existentes de `calculos_orden` delimitan la vida del índice. Las pruebas exigen un barrido en cada cálculo real, igualdad de las entidades antes y después y liberación al terminar o fallar.

La prueba nueva fallaba antes con 10/15/4 barridos en una planta; pasa con uno en los tres cálculos. La ampliación a seis plantas detectó el recorrido condicional de HE 5: dos casos fallaban con dos barridos antes de sustituirlo. Después pasan los siete casos, con un barrido, dibujo intacto e índice liberado. Las salidas de rechazo y aceptación quedan en `lectura_he5_antes.log` y `lectura_he5_despues.log`. La evidencia AST de la excepción reservada demuestra que no hay otros cambios en esos cuatro módulos. La tabla recoge el banco anterior y el final con el mismo DXF de entrada.

### Banco de 1 planta

| Operación | Barridos antes | Barridos después | Segundos antes | Segundos después |
| --- | ---: | ---: | ---: | ---: |
| Regeneración | 21 | 21 | 0.525277 | 0.690996 |
| CUMPLIMIENTOCTE | 10 | 1 | 2.821582 | 3.081235 |
| EXPEDIENTEARQ | 15 | 1 | 3.777198 | 4.232642 |
| MEDICIONESARQ | 4 | 1 | 1.883913 | 2.264351 |
| IFC directo | 1 | 1 | 1.944306 | 2.337168 |
| IGZ | 1 | 1 | 5.587834 | 7.640965 |
| Actualizar vistas | 7 | 7 | 2.078259 | 3.149455 |
| ARQVALIDAR | 1 | 1 | 2.202196 | 3.707859 |

### Banco de 6 plantas

| Operación | Barridos antes | Barridos después | Segundos antes | Segundos después |
| --- | ---: | ---: | ---: | ---: |
| Regeneración | 21 | 21 | 3.469619 | 4.781359 |
| CUMPLIMIENTOCTE | 11 | 1 | 16.605624 | 18.692550 |
| EXPEDIENTEARQ | 16 | 1 | 20.469221 | 21.357460 |
| MEDICIONESARQ | 4 | 1 | 12.088107 | 13.040817 |
| IFC directo | 1 | 1 | 11.237613 | 11.841937 |
| IGZ | 1 | 1 | 24.127116 | 26.167201 |
| Actualizar vistas | 7 | 7 | 12.421120 | 13.916454 |
| ARQVALIDAR | 1 | 1 | 13.127998 | 15.066368 |

Los tiempos son medianas de dos procesos nuevos por operación y tamaño, con la misma entrada DXF. Son mediciones del entorno, no una garantía de velocidad en el equipo del propietario. Los barridos completos se distinguen de las consultas y recorridos cortos.

### Comprobación complementaria intercalada

La última pasada presenta tiempos más altos que los congelados. Para contrastarlo se ejecutaron después dos procesos nuevos por estado y operación en orden base–entrega–entrega–base, sobre el mismo DXF de seis plantas y el mismo anfitrión. La base procede de un archivo aislado de `c6ce77b`. Esta comprobación **no reemplaza las medidas ni las referencias previas**.

| Operación | Base contemporánea, s | Entrega contemporánea, s | Diferencia |
| --- | ---: | ---: | ---: |
| regenerar | 3.810060 | 3.767492 | -1.12 % |
| cumplimiento | 16.623500 | 16.700874 | +0.47 % |
| ifc | 11.849293 | 11.946056 | +0.82 % |
| validar | 14.117414 | 14.533291 | +2.95 % |

En estas cuatro operaciones las diferencias observadas van de aproximadamente −1,1 % a +2,9 %, con huellas idénticas. No reproducen las subidas mayores de la comparación con la medida inicial. Dos muestras por estado no permiten concluir una mejora global de velocidad ni garantizar ausencia de regresiones en otros casos. El resultado demostrado es la reducción de barridos; no se presenta como una aceleración proporcional del cálculo. Se guardan todas las muestras y sus contadores en `docs/evidencias_v14972/tiempos_intercalados.json`.

## Recuperación y coste

Se conserva `RespaldoCreacion`. La caracterización muestra un único Deshacer/Rehacer para MURO, CARPINTERIA, RECINTO, BLOQUE y CAPASARQ, y recuperación de una fábrica fallida que modifica una capa y un estilo anteriores y crea una capa, un bloque y un INSERT. La lista de recursos nuevos no bastaría para restaurar el estado anterior. Hace falta un contrato previo de recursos modificables antes de introducir el respaldo incremental; se detalla en `docs/DISENO_respaldo_incremental_v14972.md`.

En seis plantas y 6117 entidades, con `tracemalloc` activo, la mediana del respaldo es **0,33047 s**, con **1.248.872 bytes** de pico adicional de asignaciones Python. La del clon DXF es **4,00018 s**, con **27.824.737 bytes**. No son medidas de RSS ni deben compararse directamente con el banco sin seguimiento de memoria.

La prueba de ida y vuelta modifica un muro, una carpintería y el catálogo, recorre Deshacer/Rehacer y comprueba mediante referencias débiles que el documento clonado, su dibujo y sus entidades se liberan. Los comandos conservan las entidades del dibujo vivo. No hay motivo probado para cambiar el método del clon.

## Escritores reales del expediente y BC3

Además de los contenidos canónicos del banco, se ha ejecutado un ensayo complementario de los escritores reales `.arqexp` y BC3 contra una copia aislada del commit base. Las **cuatro comparaciones de archivos, en una y seis plantas, son idénticas byte a byte**. Se fijan la fecha y el generador, como en el banco, para comparar contenido sin diferencias de reloj ni de versión. Estas dos marcas de reloj y versión se fijan en ambos procesos; un expediente generado normalmente seguirá declarando su versión real. Las referencias previas no se sustituyen ni se regeneran. La evidencia con tamaños, SHA-256 e identificación de las entradas está en `docs/evidencias_v14972/escritores_byte_a_byte.json`.

## Adaptador del anfitrión

`anfitrion.py` concentra la adaptación del mensaje del cursor, el texto escrito sin autocompletado, el historial alcanzado por el método enlazado, el reconocimiento del diálogo de impresión, los filtros Qt, la heurística del menú contextual y el refresco tras Tab. Las pruebas cubren la presencia y ausencia de esos puntos; una guardia AST prohíbe dispersarlos otra vez.

`docs/PROPUESTA_IngeCAD_puntos_de_extension.md` propone los puntos públicos, incluido `before_print`. Queda para decisión del propietario. No se ha abierto ninguna incidencia ni PR en los repositorios de los anfitriones.

## Estructura y métricas

| Medida | Base medida | Entrega |
| --- | ---: | ---: |
| Llamadas AST a `modelspace()` | 248 | 237 |
| Imports relativos de símbolos privados, ocurrencias | 219 | 34 |
| Ficheros de más de 1000 líneas | 11 | 9 |
| Líneas de `__init__.py` | 636 | 177 |
| Herramientas `*_tools.py` con imports de Qt | 24 de 51 | 23 de 51 |
| Funciones de complejidad mayor que 25, Ruff 0.17.6 | 46 | 43 |
| Complejidad de `integrity.audit` | 71 | 1 |
| Complejidad de `quality.audit_architecture` | 60 | 12 |
| Complejidad de `frame.transform_record` | 57 | 4 |

La cifra inicial de unos 180 imports era aproximada: se midieron 219 ocurrencias y 67 pares de módulo/símbolo. La lista de funciones complejas tenía 46 por encima de 25 en esta base, frente a las 44 del antecedente. Se entregan las listas completas antes y después. Los imports privados cuentan las entradas relativas con módulo explícito; los siete imports de `_VERSION` desde la raíz no se incluyen en ninguno de los dos recuentos. Se excluye el bundle generado `arq_shared` de las métricas de fuentes.

`registro_ordenes` contiene las herramientas, menús, alias, perfiles y eventos; `__init__` conserva el ensamblaje literal de `PluginSpec` y las reexportaciones. El inventario debe coincidir exactamente con el congelado. Las fichas se reparten entre `fichas_*`; `validacion_muros` separa la lectura de espesores y la validación de muros paralelos de Qt. `muros_*` agrupa la interacción y `regeneracion_*` comparte el diario atómico del comando central.

| Fachada o comando central | Líneas antes | Líneas después |
| --- | ---: | ---: |
| `bim_dialogs.py` | 4123 | 196 |
| `wall_tools.py` | 2270 | 115 |
| `wall_network.py` | 909 | 465 |

La reducción de cada fachada se debe a trasladar responsabilidades a módulos propios; no implica que desaparezca toda esa lógica ni que todo el proyecto esté libre de Qt.

Se publican 107 funciones y clases compartidas con nombres en español y docstrings; los alias internos conservan los consumidores de la zona reservada. Los imports privados que permanecen corresponden a proveedores o consumidores reservados y a constantes. No se han editado los módulos reservados para reducir artificialmente la cifra.

La tabla `geom/tolerancias.py` reúne treinta criterios en 28 módulos y sustituye 66 literales. Al expandir los nombres a sus valores y retirar esos imports, el AST de los 28 módulos es idéntico al anterior: no cambia ningún número. `docs/TOLERANCIAS_v14972.md` explica dominios y discrepancias previas. Quedan literales locales de otros algoritmos sin clasificar y los de la zona reservada; no se afirma haber eliminado todos los literales del proyecto ni se equiparan por compartir valor.

El formateo general no se mezcla con esta entrega. Las separaciones mueven código por responsabilidad y conservan fachadas; la limpieza de imports tiene su propio commit. Las pruebas de iconos, inventario, cobertura de copias e inyección de fallos se adaptan a la nueva ubicación real sin retirar comprobaciones ni ampliar los avisos admitidos de Ruff.

## Código compartido y aproximaciones

La guardia AST recorre todas las fuentes del bundle sin importarlas y prohíbe imports inmediatos de PySide6, core, tools y views. Se identifican diez imports diferidos, también en particiones virtuales y perfiles, además de los módulos citados en el encargo. Las propuestas y previsualizaciones de puerta, ventana y armario se ensayan con el cargador real de la extensión y una guardia de imports. El alcance y las rutas de interfaz que no ejecuta la extensión constan en `docs/PUREZA_arq_shared_v14972.md`.

Se materializan los dos `itertools.product` usados por los decoradores de parametrización que originaban los avisos de Pytest. Los productos de los bucles de prueba no son parametrizaciones y conservan su forma.

El estudio numérico no cambia los motores. En ocho casos de rayos, el error finito máximo observado es **0,5950004 m**, al saltar una discontinuidad de 2 mm. Una salida a 2,999 m se clasifica como alcance agotado, que se declara aparte. En siete casos de captura de área conocida, el máximo absoluto es **0,0085841 m²** y el relativo **0,0004061 %**, en casos distintos. No son cotas generales. `docs/ESTUDIO_aproximaciones_v14972.md` propone alternativas y explica por qué la fórmula convexa no resuelve una unión arbitraria de plantas.

## Verificación y límites

- **Batería completa local:** 6898 correctas, seis omitidas y cero fallos, en 1263,18 s. Salida: [bateria_completa_final.log](docs/evidencias_v14972/bateria_completa_final.log).
- **Edificio grande y lecturas de seis plantas:** cuatro correctas y cero fallos, con 6904 casos ajenos a la marca lenta excluidos, en 110,51 s. Salida: [bateria_lenta_final.log](docs/evidencias_v14972/bateria_lenta_final.log).
- **Configuración de CI y paquete aislado:** ocho correctas en 7,58 s; [salida](docs/evidencias_v14972/ci_paquete_final.log).
- **GitHub Actions en Linux:** 6898 correctas, seis omitidas y cuatro lentas excluidas; cadena IFC obligatoria con siete correctas e instalable comprobado. El trabajo termina en `success`. [Evidencia](docs/evidencias_v14972/ci_linux_final.json).
- **Banco:** 16 parejas de operación/tamaño, dos repeticiones por pareja, deterministas. Coinciden todas las huellas de resultado y de entidades finales, y los 16 contenidos canónicos son idénticos byte a byte. Los SHA-256 completos están en [comparacion_huellas.json](docs/evidencias_v14972/comparacion_huellas.json). Las medidas finales se conservan en `despues_1.json` y `despues_6.json`.
- **Control de código:** sin nuevos avisos admitidos de Ruff, cero `except` genéricos y los mismos 17 manejadores solo con `pass` que en la base. No se amplía la lista de avisos admitidos. Las caracterizaciones y el inventario exacto forman parte de la batería completa.

La batería local se ejecutó con `ARQ_PERFIL=termico`, `QT_QPA_PLATFORM=offscreen`, `PYTHONUTF8=1`, `pytest -q -rs -n 4 --dist=loadfile`; después se ejecutó `pytest -q -rs -m lenta`. La retención de temporales se desactiva para que las copias de las pruebas quepan en el disco del entorno. No se excluyen pruebas adicionales por ese motivo.

Las seis omisiones requieren materiales externos: IFC reales del catálogo (`ARQ_CEC_PRUEBA`), BDCatalogo (`ARQ_BDC_PRUEBA`), la combinación real de ambos para forjados, un caso `ARQ_VISTAS_DXF`, el JSON `ARQ_PLANTAGEN_V18` y una copia de IngeTrazo con la propuesta R48B aplicada. Los casos sintéticos y los exportadores del banco sí se ejecutan.

Una ejecución intermedia registró 6897 correctas y un fallo de configuración porque se cambió la referencia de CI mientras un trabajador conservaba el assert anterior. Se conserva como `bateria_cambio_CI_intermedia.log`; no se presenta como cierre. Tras inmovilizar el árbol se repitió la batería completa y pasó con cero fallos.

### Antecedente de Windows y cierre posterior

La ejecución de Windows del mismo código pasó la recogida inicial tras fijar UTF-8, pero se interrumpió al alcanzar el límite de tiempo y había registrado **77 fallos, 5335 correctas y cinco omisiones**. No terminó la batería. Entre los problemas confirmados hay separadores Windows en nombres del manifiesto ZIP; también aparecen errores de codificación de subprocesos aislados, rutas, diagnóstico y cinco huellas de R51. No se han regenerado referencias para ocultarlos ni se presupone que los 77 tengan una sola causa o sean regresiones de esta entrega.

El [inventario](docs/evidencias_v14972/ci_windows_pendiente.json) conserva esos 77 mensajes y el enlace a la ejecución incompleta como antecedente. El [dossier de Windows](docs/CI_WINDOWS_v14972_pendientes.md) recoge ahora las correcciones y el resultado del cierre; el bloqueo quedó resuelto con la ejecución completa que se detalla a continuación.

### Cierre de CI del 27-12-2026

La [ejecución 52170470638](https://github.com/Urkoh00/arquitectura-bim2d-ingecad/actions/runs/52170470638), sobre `21dd09687cf4dee99a3d49ab0ffb3f5bfdcc5900`, termina en `success` en las dos plataformas:

| Plataforma | Batería completa | Cadena IFC obligatoria | Instalable aislado |
| --- | --- | --- | --- |
| Linux | 6904 correctas, 6 omitidas, 506,67 s | 7 correctas, 27,34 s | Construido y comprobado |
| Windows | 6904 correctas, 6 omitidas, 853,53 s | 7 correctas, 36,89 s | Construido y comprobado |

Se utiliza IngeCAD **0.8.1**, commit `42a39660198e48f44cd427f967174fe8cc7f7da6`, e IngeTrazo **0.6.6**. Las pruebas Qt son automáticas con `offscreen`; no certifican una sesión manual con ventana visible. Las seis omisiones son las ya declaradas por falta de materiales externos. La adaptación a IngeCAD 0.8.2.1 se entrega por separado en la v1.49.73.

El PR #4 corrigió W1–W5 sin modificar los módulos de la aplicación. Al repetir su CI se detectó además una carrera entre procesos: se copiaba un archivo temporal de `__pycache__` mientras Python lo renombraba. `21dd096` excluye el bytecode mutable de cinco copias de fuentes de las pruebas, conservando código y recursos. Su prueba falla antes del cambio; la verificación seleccionada posterior da 24 correctas con IngeCAD 0.8.2.1. Las salidas se conservan en `docs/evidencias_v14972/cierre_A/`.

El PR #4 se fusionó mediante `4f108e3c5a0b5aeb59c60cc5c4661a76517e0674` y el PR #3 mediante `ebffa4b3a01135cfadb1a767cc6e017570523d7a`. La comparación de archivos del commit ensayado con el integrado está vacía. Las ocho referencias congeladas conservan su SHA-256. El resumen verificable está en `docs/evidencias_v14972/cierre_A/ci_cierre.json`.

Los resultados previos de pruebas seleccionadas se conservan como evidencia intermedia; no sustituyen al resultado final. Las omisiones por catálogos externos no disponibles deben declararse. La zona reservada permanece intacta salvo los diez recorridos autorizados. La comprobación AST invierte solo sus imports y sustituciones de lectura y recupera exactamente el AST anterior de los cuatro módulos de la excepción; los otros ficheros reservados no cambian. Las ocho referencias congeladas conservan su SHA-256.

No se introduce el respaldo incremental, por falta de un ámbito declarado que permita garantizar la recuperación. No se sustituye el clon, porque se demuestra que no queda retenido. Tampoco se cambia ningún algoritmo normativo. Quedan por revisar progresivamente los otros nueve ficheros grandes, las funciones complejas restantes y los umbrales locales fuera del conjunto centralizado. Dos de esos ficheros grandes son reservados.

La versión se actualiza a **1.49.72-dev** en los seis ficheros indicados, con historial, fila de novedades y guía del código. No se reconstruyen los manuales Word/PDF: el encargo reserva su generación a Claude al integrar.

## Consultas adicionales del propietario

La revisión de lectura del complemento de referencia, sus novedades publicadas en la 0.42.1 y las respuestas sobre vídeos, acceso al equipo y zona reservada están en [el anexo](docs/REVISION_plugin_externo_y_futuras_mejoras.md). Son propuestas para una entrega posterior; no se han añadido funciones de ese complemento a esta versión.
