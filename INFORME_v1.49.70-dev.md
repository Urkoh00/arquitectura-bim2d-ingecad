# Informe v1.49.70-dev — deuda técnica y rendimiento

Propuesta para revisión e integración de Claude. Base: v1.49.69-dev,
`8f251167b221705d33b51930aedf822ca155aea1`. Rama: `codex/v1.49.70-dev`.
No se fusiona el PR. No cambia ninguna orden, opción, texto de ficha ni dato geométrico.

## Resultado y alcance

Se completan, en el orden encargado, el edificio sintético y la medida previa,
el índice de lectura por cálculo, la clasificación de las excepciones silenciadas
y la división de las cinco funciones de mayor complejidad real fuera de la zona reservada.
Los motores reservados, su contrato y los dos ejemplos `.arqexp` permanecen intactos.
No se modifica ninguno de los anfitriones ni se añaden dependencias al núcleo.

El edificio de seis plantas tiene 24 viviendas/unidades de uso, 600 muros,
312 carpinterías, 252 recintos, seis forjados, una cubierta plana y dos escaleras.
Las escaleras son casos de cálculo entre las primeras plantas: el generador no
pretende definir la evacuación completa de un edificio real de seis plantas.
Los tipos acústicos son sintéticos y no tienen valor de justificación de proyecto.
Los recintos se resuelven por la cara interior. Cada fuente lleva la planta real;
no aparece el aviso de MEDICIONESARQ de elementos cuya cota cae en otra planta.

## Método de medida

Anfitriones: IngeCAD 0.8.0 e IngeTrazo 0.6.6; Python 3.12.14, Qt 6.11.3,
ezdxf 1.4.5. Se usan los mismos DXF antes y después, con dos repeticiones por
operación y procesos nuevos. Preparar el DXF, cargarlo y crear la vista de ensayo
quedan fuera del cronómetro. Sí se incluye la instrumentación del contador.
Los tiempos locales, sin CPU aislada, son orientativos; los barridos y las
huellas permiten comprobar el trabajo efectivamente realizado.

El contador distingue obtener `modelspace()` de recorrerlo. Cuenta también
iteraciones cortas y entidades visitadas; no interpreta añadir una entidad
como un barrido. Los JSON incluyen cada repetición y el origen de cada recorrido.
IFC y el guardado IGZ utilizan los exportadores reales. IngeTrazo se ejecuta en
un proceso separado para no mezclar los paquetes `core` de ambos anfitriones.

Para comparar se fijan UUID, fecha y etiqueta de versión del productor **solo en
el banco de ensayo**. El plugin conserva su versión real. Se comparan SHA-256
de contenido JSON canónico, sin `round()` ni cuantización, de las entidades y
metadatos, las filas CTE, el expediente, las mediciones y las vistas; también el
texto IFC y el archivo IGZ real. Las referencias se guardaron antes de tocar el
núcleo, en el commit `08f5f9a` y `tests/referencias_v14970/`. Los primeros errores
del serializador del banco, corregidos antes de medir el núcleo, no se presentan
como defectos del plugin.

### Seis plantas

| Operación | Tiempo antes (s) | Tiempo después (s) | Barridos antes | Barridos después |
|---|---:|---:|---:|---:|
| Regenerar muros | 10.803 | 4.176 | 275 | 21 |
| CUMPLIMIENTOCTE | 83.272 | 17.705 | 1297 | 11 |
| EXPEDIENTEARQ | 112.484 | 19.660 | 1816 | 16 |
| MEDICIONESARQ | 51.443 | 12.953 | 795 | 4 |
| IFC | 38.246 | 10.980 | 532 | 1 |
| IGZ | 53.899 | 25.391 | 532 | 1 |
| VISTASARQ | 40.480 | 12.686 | 538 | 7 |
| ARQVALIDAR | 69.292 | 13.760 | 1050 | 1 |

### Una planta

| Operación | Tiempo antes (s) | Tiempo después (s) | Barridos antes | Barridos después |
|---|---:|---:|---:|---:|
| Regenerar muros | 0.687 | 0.589 | 65 | 21 |
| CUMPLIMIENTOCTE | 4.863 | 3.723 | 246 | 10 |
| EXPEDIENTEARQ | 6.345 | 3.955 | 345 | 15 |
| MEDICIONESARQ | 3.856 | 2.301 | 165 | 4 |
| IFC | 3.077 | 2.077 | 112 | 1 |
| IGZ | 6.195 | 6.342 | 112 | 1 |
| VISTASARQ | 3.379 | 2.110 | 118 | 7 |
| ARQVALIDAR | 4.348 | 2.501 | 210 | 1 |

### Qué se comparte y por qué quedan varios barridos en algunas órdenes

`indice_orden.lectura` toma una tupla en un barrido. Las consultas por clase,
planta declarada y frentes de armario son locales a ese cálculo; se construyen
al pedirlas. El contexto se restaura con `finally`. No queda una caché entre
órdenes, no se sustituye el documento ni se toca `Drawing.modelspace` en producción.
Los filtros existentes pueden seguir recorriendo la tupla en memoria: el contador
no confunde esas iteraciones con nuevos barridos del espacio DXF. No se afirma
que cada entidad se examine una sola vez. Las consultas sin ámbito siguen
leyendo el dibujo original. Las pruebas cubren
liberación, errores, dibujos anidados, cambios entre órdenes, argumento por nombre
y un recorte real de frente de armario.

El mayor coste estaba en `cabinets.red_recintos`: volvía a recorrer todos los
objetos por cada recinto aunque no hubiese armarios. Comparte ahora los mismos
registros dentro del cálculo y conserva el predicado histórico de selección.
Los lectores del contrato comparten las entidades sin cambiar orden ni filtros.

IFC, IGZ y ARQVALIDAR cumplen el objetivo de **un barrido**. En las demás:

- Regenerar: 21. Hay sincronización de fuentes, retirada y creación de geometría,
  símbolos, grupos y memoria. El índice solo vive durante la planificación de
  recintos, tras sincronizar y antes de escribir. Una instantánea única durante
  toda la transacción ocultaría cambios. No se altera Deshacer/Rehacer.
- Vistas: siete. Una lectura del modelo y seis recorridos de designación,
  respaldo y transacción antes y después de retirar/redibujar. Se mantiene la
  recuperación atómica frente a un fallo.
- CUMPLIMIENTOCTE: 11 en seis plantas y 10 en una. Permanecen los lectores directos
  de `cumplimiento.py` y `planta_recintos.py`, reservados por el encargo. Alguno
  interrumpe la búsqueda al encontrar un elemento, por eso el recuento varía.
- EXPEDIENTEARQ: 16 y 15, respectivamente. Añade los lectores directos de
  `expediente.py` a los del cumplimiento, también reservados.
- MEDICIONESARQ: cuatro. Quedan los tres lectores de recintos, forjados y
  ascensores en `planta_recintos.py`, además de la lectura compartida del modelo.

No se fuerza el objetivo mediante un proxy que sustituya el documento o mediante
una caché que sobreviva a una modificación. Los orígenes restantes constan en
los JSON, para una continuación coordinada por Claude en la zona reservada.

### Recorridos de CUMPLIMIENTOCTE y EXPEDIENTEARQ

| Orden | Antes, una / seis plantas | Después, una / seis plantas |
|---|---:|---:|
| CUMPLIMIENTOCTE | 246 / 1.297 | 10 / 11 |
| EXPEDIENTEARQ | 345 / 1.816 | 15 / 16 |

Antes, el panel y la variante textual llamaban directamente a `cumplimiento.evaluar`;
ahora pasan por `calculos_orden.evaluar_cumplimiento`, que abre la lectura y llama
al mismo evaluador con el documento original. EXPEDIENTEARQ y -EXPEDIENTEARQ
pasan por `calculos_orden.escribir_expediente` y el mismo `expediente.escribir` /
`construir`; su evaluación CTE interna reutiliza ese ámbito. El banco llama a
`construir_expediente` con fecha fija para comparar el contenido. No sustituye el
motor ni duplica sus comprobaciones. Los recorridos que permanecen corresponden
a los módulos reservados, como se detalla arriba y en los JSON completos.

La mediana IGZ de una planta pasa de 6,195 a 6,342 s en esta medición, pese a
bajar de 112 barridos a uno. Son dos muestras con arranque del modelador y sin
CPU aislada: no se afirma una mejora temporal para todos los tamaños. En seis
plantas pasa de 53,899 a 25,391 s. Las huellas coinciden en ambos casos.

## Excepciones silenciadas

La base contiene **25**, no 22. Siete pasan a `incidencias_ejecucion.registrar`;
18 se mantienen como situaciones esperadas con el motivo en la línea `except`.
El registro es acotado y no escribe en el modelo. Se comprueba que un fallo de
lectura y uno de retirada de grupos quedan registrados, y que un `AssertionError`
de programación se propaga. No se introduce `except Exception` ni `BaseException`.
Las líneas de la tabla son las de la base v1.49.69, para localizar cada caso antes
de los desplazamientos causados por el refactor.

| Fichero | Línea base | Decisión |
|---|---:|---|
| `arquitectura_ingecad/architectural.py` | 156 | Esperado: sin XDATA o con JSON ilegible se devuelve None; ilegible distingue ambos casos |
| `arquitectura_ingecad/architectural.py` | 180 | Esperado: JSON cortado: se identifica la entidad por su handle y capa |
| `arquitectura_ingecad/biblioteca_termica.py` | 596 | Esperado: sin dibujo o clima válido la consulta sigue disponible para la U |
| `arquitectura_ingecad/bim_dialogs.py` | 1849 | Registrar: carpinteria.catalogo_disponible |
| `arquitectura_ingecad/bim_export.py` | 54 | Esperado: no guardar la preferencia no impide exportar |
| `arquitectura_ingecad/catalogo_constructivo.py` | 262 | Esperado: FILE_NAME es informativo; se sigue leyendo DATA |
| `arquitectura_ingecad/cotas.py` | 215 | Registrar: cotas.estilo |
| `arquitectura_ingecad/escalera_tools.py` | 93 | Esperado: el bloque compartido sigue en uso y no debe purgarse |
| `arquitectura_ingecad/escaleras_edicion.py` | 73 | Esperado: el bloque compartido sigue en uso y no debe purgarse |
| `arquitectura_ingecad/frame.py` | 51 | Registrar: frame.vertices |
| `arquitectura_ingecad/geom/spaces.py` | 56 | Esperado: un resultado inmutable admite lectura pero no la aceleración local |
| `arquitectura_ingecad/isometrias.py` | 34 | Esperado: sin fachadas reconocidas se usa la arista horizontal más larga |
| `arquitectura_ingecad/muebles.py` | 206 | Esperado: el bloque compartido sigue en uso y no debe purgarse |
| `arquitectura_ingecad/muebles_edicion.py` | 94 | Esperado: el bloque compartido sigue en uso y no debe purgarse |
| `arquitectura_ingecad/muebles_miniaturas.py` | 54 | Esperado: caché opcional ilegible: se renderiza en memoria |
| `arquitectura_ingecad/muebles_miniaturas.py` | 61 | Esperado: caché opcional no escribible: se conserva la miniatura en memoria |
| `arquitectura_ingecad/opening_tools.py` | 606 | Esperado: la posición bloqueada no cabe; Intro explica el motivo |
| `arquitectura_ingecad/sync.py` | 248 | Registrar: sync.delete_groups |
| `arquitectura_ingecad/vendor/walldetect.py` | 88 | Esperado: el lector autónomo sin anfitrión usa INSUNITS y tamaños |
| `arquitectura_ingecad/vistas_arq.py` | 882 | Esperado: el siguiente tramo provisional no es válido; se conserva el trazo confirmado |
| `arquitectura_ingecad/vistas_ficha.py` | 114 | Esperado: cámara inválida: la ficha general permite revisar sus datos |
| `arquitectura_ingecad/wall_tools.py` | 258 | Registrar: muro.instalar_f5 |
| `arquitectura_ingecad/wall_tools.py` | 268 | Registrar: muro.retirar_f5 |
| `arquitectura_ingecad/wall_tools.py` | 600 | Registrar: muro.tolerancia_enganche |
| `arquitectura_ingetrazo/arquitectura_bim.py` | 1203 | Esperado: sin barra de estado el mismo aviso se imprime en consola |

## Complejidad y caracterización

Ruff 0.17.6, regla C901 y umbral 25, sobre núcleo y extensión propios, excluyendo
la copia generada `arq_shared`. La base tiene 51 funciones por encima del umbral;
la propuesta queda en 44. Las cinco elegidas quedan en 25 o menos.

| Fichero y función | Antes | Después |
|---|---:|---:|
| `arquitectura_ingecad/bim_dialogs.py:carpentry_form` | 122 | 25 |
| `arquitectura_ingecad/conversion_plan.py:analyse` | 113 | 25 |
| `arquitectura_ingecad/geom/esqueleto_cubierta.py:_esqueleto` | 92 | 23 |
| `arquitectura_ingecad/vistas_arq.py:crear_herramientas` | 83 | 1 |
| `arquitectura_ingetrazo/arquitectura_bim.py:validate_contract` | 83 | 17 |

Se toma el inventario real: `validate_contract` (83) es la quinta, empatada con
la factoría de vistas; `integrity.audit` (71) queda para una entrega posterior.
La referencia a `construir` de 54 en el encargo corresponde en este árbol a
`muebles_piezas.construir`; no se toca el expediente reservado.

Se separan montaje de controles, lectura y callbacks de carpintería; lectura,
detección y reconocimiento de conversión; iniciación, eventos e iteración del
esqueleto; comportamiento de vistas y factoría con Tool inyectada; y comprobaciones
de números, identidades, sólidos, elementos, particiones, plantas y rejillas del
contrato. Las dependencias se pasan explícitamente. Las listas y widgets siguen
siendo los mismos objetos y se conserva la lectura tardía donde es necesaria.
El formateo de los cinco módulos permite estudiar una instrucción por línea.
No se copia lógica de validación ni se introduce un segundo motor geométrico.

Antes de dividirlos se capturaron 15 fichas en tres perfiles (estado inicial y
editado, etiquetas y controles), doce esqueletos (uniformes y ponderados, incluido
patio), cinco conversiones, contrato válido y diez daños con su primer error y
los métodos públicos de las herramientas. Los JSON y huellas permanecen sin
regenerar después de modificar el núcleo. Se añaden los ensayos existentes de
entrada revisada. No se detectan diferencias de resultados en estos casos. En las siete rutas de error
revisadas se añade el diagnóstico de sesión exigido en 3.3; no se presenta ese
nuevo registro como una diferencia geométrica ni se guarda en el DXF.
Las clases y métodos internos pueden tener otra ubicación y `__qualname__`;
no son identidades BIM persistidas ni textos de interfaz.

### Deuda restante, sin correcciones adicionales

| Fichero | Función | Complejidad |
|---|---|---:|
| `arquitectura_ingecad/integrity.py` | `audit` | 71 |
| `arquitectura_ingecad/muebles_ficha.py` | `formulario` | 63 |
| `arquitectura_ingecad/quality.py` | `audit_architecture` | 60 |
| `arquitectura_ingecad/frame.py` | `transform_record` | 57 |
| `arquitectura_ingecad/muebles_piezas.py` | `construir` | 54 |
| `arquitectura_ingecad/exchange.py` | `build` | 51 |
| `arquitectura_ingecad/geom/junctions.py` | `_solve` | 48 |
| `arquitectura_ingetrazo/arquitectura_bim.py` | `build_scene` | 48 |
| `arquitectura_ingecad/mediciones_tools.py` | `formulario` | 47 |
| `arquitectura_ingecad/bim_dialogs.py` | `wall_types_form` | 44 |
| `arquitectura_ingecad/parcelario_ficha.py` | `formulario` | 43 |
| `arquitectura_ingecad/cubiertas_ficha.py` | `formulario` | 40 |
| `arquitectura_ingecad/openings.py` | `plan_symbol` | 40 |
| `arquitectura_ingecad/tipologias_tools.py` | `ficha` | 40 |
| `arquitectura_ingecad/conversion_curves.py` | `recover` | 39 |
| `arquitectura_ingecad/wall_network.py` | `_do` | 39 |
| `arquitectura_ingecad/biblioteca_termica.py` | `biblioteca_he` | 38 |
| `arquitectura_ingecad/cubiertas_cad.py` | `do` | 38 |
| `arquitectura_ingecad/opening_tools.py` | `_set` | 38 |
| `arquitectura_ingecad/parameters_arq.py` | `validate_defaults` | 37 |
| `arquitectura_ingecad/bano_distribucion.py` | `proponer` | 36 |
| `arquitectura_ingecad/vistas_edicion.py` | `normalizar` | 36 |
| `arquitectura_ingecad/sync.py` | `sync_changes` | 35 |
| `arquitectura_ingecad/escaleras_ficha.py` | `formulario` | 34 |
| `arquitectura_ingecad/estructura_enlaces.py` | `transferir` | 32 |
| `arquitectura_ingecad/he_global_modelo.py` | `medir` | 32 |
| `arquitectura_ingecad/cabinets.py` | `form` | 31 |
| `arquitectura_ingecad/levels.py` | `form` | 31 |
| `arquitectura_ingecad/cubiertas.py` | `validar_fuente` | 30 |
| `arquitectura_ingecad/entrada_revisada.py` | `cargar_procedencia` | 30 |
| `arquitectura_ingecad/cubiertas.py` | `resolver` | 29 |
| `arquitectura_ingecad/cubiertas_estructura.py` | `descriptores` | 29 |
| `arquitectura_ingecad/geom/solido_afin.py` | `frontera` | 28 |
| `arquitectura_ingecad/incendio_instalaciones.py` | `dotacion` | 28 |
| `arquitectura_ingecad/openings.py` | `normalise` | 28 |
| `arquitectura_ingecad/bim_dialogs.py` | `carpentry_preview` | 27 |
| `arquitectura_ingecad/grids.py` | `build` | 27 |
| `arquitectura_ingecad/utilidades_tools.py` | `on_option` | 27 |
| `arquitectura_ingecad/architectural_v10.py` | `edit_wall` | 26 |
| `arquitectura_ingecad/bim_export.py` | `exportar_bim` | 26 |
| `arquitectura_ingecad/conversion_openings.py` | `sliding` | 26 |
| `arquitectura_ingecad/conversion_plan.py` | `_conversion_emitir` | 26 |
| `arquitectura_ingecad/memoria_dibujo.py` | `ficha` | 26 |
| `arquitectura_ingecad/wall_network.py` | `_plan_openings` | 26 |

## Verificación y límites

- 20 pruebas propias normales correctas y una prueba grande excluida expresamente.
- Edificio completo: una correcta, tres reducidas deseleccionadas con `-m lenta`.
- Caracterización y ensayos de entrada revisada: 76 correctas durante el refactor.
- Los 16 pares operación/escenario conservan las huellas de contenido y entidades.
- La zona reservada se compara con el commit base y no presenta diferencias.
- Qt se prueba sin ventana. No se presenta como un nuevo recorrido manual del
  anfitrión; no hay cambios visibles que requieran nuevas capturas del manual.
- No se infiere que las ayudas normativas o el IFC experimental estén validados
  para un proyecto profesional por superar estas pruebas de regresión.

Batería completa final: **6843 correctas, 6 omitidas, 0 fallos**; 4 avisos de ejecución.

`6843 passed, 6 skipped, 4 warnings in 1058.83s (0:17:38)`


Los cuatro avisos son de Pytest por usar un iterador `itertools.product` en
la parametrización de dos pruebas existentes (`test_v14936_protecciones.py` y
`test_v14937_escaleras.py`), repetidos al recoger con dos trabajadores. Se dejan
registrados para su adaptación antes de Pytest 10; no se suprimen los avisos.

El manual Word y el PDF se han reconstruido fuera del PR: 155 páginas en PDF
y 99 figuras conservadas. La verificación del contenido acompaña las evidencias.

Código ensayado: `a6c13e7813f5719a74bfd4fa17f42b14c112e3e8`. El commit posterior solo incorpora este informe y sus evidencias.

Motivos de las omisiones:

- SKIPPED [1] tests/test_catalogo_constructivo.py:267: sin IFC reales del catálogo (ARQ_CEC_PRUEBA)
- SKIPPED [1] tests/test_biblioteca_termica.py:195: sin catálogo instalado (ARQ_BDC_PRUEBA)
- SKIPPED [1] tests/test_r45_cadena.py:67: Pendiente JSON limpio del productor: ARQ_PLANTAGEN_V18
- SKIPPED [1] tests/test_r48b_cadena_con_propuesta.py:23: Requiere copia aislada de IngeTrazo con la propuesta R48B aplicada
- SKIPPED [1] tests/test_v14915_forjados_ive.py:234: sin IFC del IVE ni BDCatalogo reales
- SKIPPED [1] tests/test_vistas_arq.py:156: sin ARQ_VISTAS_DXF

[Salida completa y duraciones](docs/evidencias_v14970/bateria_completa_final.log).


La primera ejecución detectó una importación que faltaba en las órdenes de
cumplimiento, un import sobrante, la entrada del historial del manual y un
`next()` nuevo sin respaldo. Se corrigen y 55 ensayos dirigidos pasan. También
faltaban `INGECAD_SRC` e `INGETRAZO_SRC` para los procesos de integración aislados;
se fija el entorno y se repite la batería completa, sin omitir esas pruebas.

## Reproducción

Desde el repositorio, con los anfitriones en `../ingecad` y `../ingetrazo`, o mediante
`INGECAD_SRC` e `INGETRAZO_SRC`:

```bash
export INGECAD_SRC=/ruta/a/IngeCAD
export INGETRAZO_SRC=/ruta/a/IngeTrazo
python -m pytest -q
python -m pytest -q -m lenta tests/test_v14970_escenario.py
python scripts/medir_rendimiento.py --plantas 1 --repeticiones 2 --salida reducido.json
python scripts/medir_rendimiento.py --plantas 6 --repeticiones 2 --salida grande.json
```

Para comparar exactamente hay que conservar el DXF creado antes y pasarlo con
`--entrada`; el informe declara las versiones de las herramientas auxiliares.
Los requisitos de desarrollo son los ya existentes. pytest-xdist, Ruff y las
herramientas de construcción documental se instalan solo en el entorno de ensayo.
La marca `lenta` no convierte las pruebas grandes en omitidas: quedan deseleccionadas
en el recorrido habitual y se ejecutan separadamente.

La entrega contiene instalable, fuentes, dosier de auditoría, evidencias y sumas.
Word y PDF, si se adjuntan en la rama de entregas, se construyen fuera del PR;
el manual versionado actualiza la versión y su historial, al conservarse la interfaz.
