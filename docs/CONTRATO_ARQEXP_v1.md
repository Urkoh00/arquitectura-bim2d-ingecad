# Contrato `.arqexp` v1 — expediente del proyecto para MEMORIAS-CTEX

- **Esquema:** `arqbim-ctex.expediente/1`.
- **Lo escribe:** ARQBIM-CTEX desde la v1.49.58-dev (orden `EXPEDIENTEARQ`).
- **Lo lee:** MEMORIAS-CTEX.
- **Revisión 1.49.73-dev:** identidades y unidades de los recintos, enlace entre envolvente y soluciones, y valores numéricos de evacuación y ACS. Habitabilidad identifica el Decreto 10/2019, con el cotejo completo pendiente. El esquema sigue en `/1`.
- **Revisión:** 1.49.69-dev: el ejemplo del DB-HR tiene su planta 1 en el catálogo y cada elemento asignado a su planta (antes todo figuraba en la planta baja). 1.49.68-dev: `soluciones.*.elementos` cuenta los elementos por la tipología resuelta (identidad o nombre) y `validar` no se interrumpe con datos mal formados. 1.49.67-dev: DB-HR completo por la opción simplificada (tabla 3.3, cubiertas, suelos al exterior, valores entre paréntesis y reverberación). Desde la 1.49.65-dev, datos acústicos declarados en las tipologías (RA, RA,tr, mejoras). Desde la 1.49.63-dev, con las reservas A60-01 a A60-06 de la auditoría de Codex resueltas.
- **Referencia de forma:** `arquitectura_ingecad/expediente.py` (`ESQUEMA`, `CLAVES`, `ESTADOS`, `validar`). Si este documento y el código discrepan, manda el código, y la discrepancia es un error que hay que corregir aquí.
- **Ejemplo:** `docs/ejemplo_v1.arqexp`, generado con la 1.49.73-dev. Es un edificio de prueba de 10 × 8 m con un recinto, una ventana, zona C4 y Badajoz; tiene 59 comprobaciones. Incluye un tipo «Fachada de ejemplo» con masa calculada, RA del catálogo y RA,tr declarado; sus densidades son de prueba, no de ningún material real.
- **Ejemplo del DB-HR:** `docs/ejemplo_v1_DBHR.arqexp`, generado con la 1.49.73-dev; tiene 56 comprobaciones. Bloque de dos plantas (planta baja y planta 1, en el catálogo de niveles) con dos viviendas por planta, forjado entre plantas y cubierta plana, Ld 62 dBA, tipologías con datos acústicos declarados (de prueba, no de productos reales) y las filas `hr_*` con su `detalle` por elemento y por recinto: sirve para la ficha del Anejo K. No tiene puertas entre viviendas, así que `hr_puertas` sale `NO APLICA`.
- **Los ejemplos se regeneran con cada cambio del contrato.** Un ejemplo de una versión anterior puede traer menos comprobaciones o campos: el lector debe aceptarlo si `validar` no da errores.

## 1. Reglas generales

1. **Formato.** JSON en UTF-8, con extensión `.arqexp`. Se escribe de forma atómica y no se escribe si `validar` encuentra errores.
2. **Versión.** El lector rechaza cualquier `esquema` distinto de `arqbim-ctex.expediente/1`.
   - Un cambio que solo añade claves mantiene el `/1`. El lector debe ignorar las claves que no conozca.
   - Quitar una clave o cambiar su significado obliga a pasar a `/2`.
3. **Identidad.** Los elementos se citan por su **identidad BIM** (`id`, 32 caracteres hexadecimales). Esa identidad se conserva al guardar y abrir el dibujo. Nunca se usa el manejador del DXF.
4. **Nada se presume:**
   - Una exigencia que el plugin no comprueba va como `NO COMPROBADO`.
   - Un dato que falta va como `null`, o el estado `PENDIENTE` con su motivo.
   - Un bloque que no se pudo leer vale `null` y aparece en `incompletos`.
5. **Unidades.** Metros, m², W/m²K y grados; el sufijo del nombre lo indica cuando hace falta (`U_W_m2K`, `norte_grados`). Los números no finitos se escriben como `null`.
6. **Huellas** (SHA-256, 64 caracteres hexadecimales). Hay dos, y la memoria está al día solo si coinciden las dos:
   - `huella_modelo` identifica la **revisión del dibujo**: metadatos BIM ordenados, parámetros y catálogo de niveles. Desde la 1.49.63-dev incluye los niveles: añadir, borrar o renombrar una planta la cambia. No depende de la fecha ni del orden de las entidades, y se conserva al guardar y abrir el dibujo.
   - `huella_contenido` (desde la 1.49.63-dev) resume **todo lo exportado** salvo `fecha`, `generador` y ella misma. Cambia cuando cambia un resultado aunque no cambie el dibujo; por ejemplo, al cambiar la biblioteca térmica, la U y el estado de las comprobaciones cambian con la misma `huella_modelo`. Además, `validar` detecta un fichero editado a mano. Un fichero anterior a la 1.49.63 no la lleva y sigue siendo válido.
   - La memoria guarda las dos huellas con las que se redactó. Si alguna no coincide con la del expediente nuevo, los apartados afectados pasan a «desactualizado».
7. **Metros.** `EXPEDIENTEARQ` rechaza un dibujo que no esté en metros, con un mensaje que pide convertirlo. No escribe ningún fichero.
8. **Datos ilegibles.** Una entidad con datos BIM dañados no se exporta ni se le inventa identidad. Queda declarada en `incompletos` (bloque `entidades`), con su tipo, su manejador y su capa, para localizarla en el dibujo.

## 2. Claves de primer nivel

| Clave | Tipo | Contenido |
|---|---|---|
| `esquema` | texto | `arqbim-ctex.expediente/1` |
| `generador` | objeto | `programa` (`ARQBIM-CTEX`) y `version` (p. ej. `1.49.60-dev`) |
| `fecha` | texto | ISO 8601 local, en segundos |
| `huella_modelo` | texto | SHA-256 de la revisión del dibujo (§1.6) |
| `huella_contenido` | texto | SHA-256 del contenido exportado (§1.6). Desde la 1.49.63-dev; opcional en ficheros anteriores |
| `proyecto` | objeto o null | Datos de partida (§3) |
| `niveles` | objeto o null | Catálogo de plantas (§4) |
| `superficies` | objeto o null | Cuadro de superficies (§5) |
| `soluciones` | objeto o null | Tipos constructivos (§6) |
| `envolvente` | lista o null | DB-HE 1 por elemento (§7) |
| `comprobaciones` | lista | Filas de CUMPLIMIENTOCTE (§8) |
| `resumen` | objeto | `estado` (el peor entre las exigencias que no son ayudas) y `por_estado` (recuento) |
| `normativa` | lista | Una fila `{documento, edicion, revisado}` por cada `documento` citado en `comprobaciones`. Si ARQBIM-CTEX no tiene registrada la edición, `edicion` y `revisado` valen `null` y la fila añade `motivo` (desde la 1.49.61-dev). Desde la 1.49.69-dev, la Parte I del CTE (`CTE`) y la familia del DB-SE llevan su edición según codigotecnico.org, sin cotejar con su PDF (el texto lo dice); desde la 1.49.73-dev, `Habitabilidad` identifica su decreto, pero conserva `revisado: null` y el motivo del cotejo pendiente. `validar` rechaza un documento citado que no tenga fila |
| `datos_calculo` | objeto opcional | Desde la 1.49.73-dev: valores numéricos del cálculo (§11). Su ausencia es válida en un expediente anterior |
| `incompletos` | lista | `{bloque, motivo}` de cada bloque que no se pudo leer |
| `no_incluido` | lista de textos | Lo que el v1 aún no lleva: agentes; catastro y urbanismo; instalaciones calculadas; mediciones; documentos aportados |

## 3. `proyecto`

| Campo | Tipo | Notas |
|---|---|---|
| `emplazamiento` | objeto | `provincia`, `municipio`, `altitud` (m o null) y `origen_zona` («manual», «municipio»…) |
| `zona` | objeto | `invierno` (A–E, α o null), `verano` (1–4 o null) y `texto` legible («C4», «sin fijar») |
| `norte_grados` | número | Norte del dibujo |
| `datos_confirmados` | booleano | El usuario confirmó los datos de partida en PROYECTOARQ |
| `usos` | objeto | `tipo_edificio_cee`, `uso_dbhe`, `carga_dbhe`, `horario_dbhe` y `uso_dbsi` |
| `pendientes` | lista de textos | Datos de partida que faltan, en lenguaje llano |

## 4. `niveles`

Es el catálogo de plantas tal como lo guarda el plugin:
- `schema`;
- `active`, el id de la planta activa;
- `levels`, una lista de `{id, name, elevation, codigo}`, con `elevation` en metros.

## 5. `superficies`

- `criterio`: el criterio de cómputo; por ejemplo `extremadura_2019`, que es el Decreto 10/2019, art. 2.3.
- `recintos`: una lista. Las claves salen del cuadro SUPERFICIES y están en inglés:
  - `name`, `level` y `use`;
  - `enclosure` (`interior` o `exterior`);
  - `height`;
  - `net`, `useful`, `factor` y `computable`;
  - `habitable` (booleano), `notes` y `criterion`.
- `totales`:
  - `useful_interior`, `exterior_computable`, `computable` y `habitable`;
  - `construida`;
  - `construida_por_planta`, un objeto `{planta: m²}`.

## 6. `soluciones`

Hay cinco listas: `muros`, `pilares`, `forjados`, `cubiertas` y `huecos`. Cada entrada lleva:
- `nombre`;
- `elementos`: cuántos elementos del dibujo usan el tipo, resuelto igual que en las comprobaciones: por la identidad asignada o, si no la hay, por el nombre (corregido en la 1.49.68-dev; antes los forjados y cubiertas asignados por identidad contaban 0). Un 0 significa que el tipo está en el catálogo pero no se usa;
- `definicion`: el tipo tal como lo guarda el plugin. En los muros va `layers` como `[[espesor_m, material], …]`, de una cara a la otra según `orden_capas`, y además `thickness`, `wall_category` e `id`.

- `prestaciones` (desde la 1.49.63-dev; ampliadas en la 1.49.65-dev): la masa y el aislamiento acústico de la solución. Cada valor lleva su origen; si falta, va `null` con su motivo. Los datos acústicos los declara el técnico en TIPOLOGIAS (`definicion.acustica`), normalmente desde el Catálogo de Elementos Constructivos o un ensayo, con su referencia.

| Campo | Contenido |
|---|---|
| `masa_kg_m2`, `masa_origen`, `masa_motivo` | Masa superficial. `declarado`: la del elemento base declarada en TIPOLOGIAS (sin trasdosados ni suelos flotantes), que prevalece. `calculo`: suma de espesor × densidad de las capas, con la biblioteca térmica; las cámaras de aire no suman. `catalogo`: la declarada por el catálogo, si no se puede calcular. `null` y motivo: no hay capas, no hay biblioteca o faltan densidades |
| `masa_calculo_kg_m2` | La calculada por capas cuando prevalece la declarada (1.49.65) |
| `masa_catalogo_kg_m2` | La masa declarada por el catálogo cuando también hay otra, para contrastarlas |
| `RA_dBA`, `RA_origen`, `RA_motivo` | Índice global de reducción acústica del elemento base. **Solo el declarado**: `declarado` (TIPOLOGIAS) o `catalogo`. ARQBIM-CTEX no lo calcula: sin dato va `null` con el motivo |
| `RA_tr_dBA`, `RA_tr_origen`, `RA_tr_motivo` | Muros, cubiertas y huecos (1.49.65) y forjados (1.49.67, para cubiertas planas y suelos sobre el exterior): índice para ruido de tráfico. En un hueco, el del conjunto de ventana, caja de persiana y aireador |
| `RA_tr_huecos_dBA` | Cubiertas inclinadas (1.49.67): RA,tr de sus ventanas de tejado, o `null` |
| `sistema_acustico`, `mejora_RA_dBA` | Muros (1.49.65): `fabrica`, `fabrica_bandas`, `entramado` o `null`; mejora ΔRA del trasdosado, o `null` sin trasdosado |
| `trasdosado_una_cara`, `condicion_fachada` | Muros (1.49.67): `true` si el trasdosado va por una sola cara (pide 4 dBA más); `1H`, `2H` o `null` en fachadas y medianerías (tabla 3.3, nota 6) |
| `mejora_Lw_dB`, `mejora_RA_suelo_dBA`, `mejora_RA_techo_dBA` | Forjados (1.49.65): mejoras del suelo flotante y del techo suspendido, o `null` |
| `entrevigado_eps` | Forjados (1.49.67): `true`, `false` o `null` sin declarar (la comprobación lo supone `true`, tabla 3.3, nota 4) |
| `Lnw_dB`, `Lnw_origen` | Solo en forjados, si el catálogo lo declara: nivel global de presión de ruido de impactos normalizado |
| `referencia_acustica` | De dónde salen los datos acústicos declarados, si se indica |

**Lo que no lleva en el v1:** las propiedades térmicas de cada capa (las da la biblioteca térmica del usuario) ni la procedencia del tipo, salvo el código y la fuente del catálogo en `definicion.catalogo`.

## 7. `envolvente`

Una fila por elemento de la envolvente térmica. Salen de `he_envolvente.filas`.

| Campos | Contenido |
|---|---|
| `tipo`, `id`, `nombre`, `referencia` | Qué elemento es (`wall`, `opening`, `roof`, `slab`…) |
| `zona_invierno`, `severidad_verano`, `clima` | Clima aplicado |
| `U_W_m2K`, `U_lim_W_m2K`, `estado_U`, `motivo_U` | Transmitancia frente a su límite |
| `clase_aire`, `clase_minima`, `estado_aire`, `motivo_aire` | Permeabilidad, solo en los huecos |
| `g_efectivo`, `g_objetivo`, `estado_solar`, `motivo_solar` y `Fsh*` | Control solar, solo en los huecos |
| `orientacion` | Orientación del elemento |
| `retranqueo_m`, `voladizo_*`, `doble_ventana`, `sombra_de` | Sombras y retranqueos |
| `alcance` | Qué se ha comprobado y qué no |

## 8. `comprobaciones`

Una fila por exigencia, en el orden del panel CUMPLIMIENTOCTE: `datos`, `he1_*`, `hs*`, `sua*`, `si*`, `he3_veei`, `he4`, `he5`, `he6`, `hab_*`, `hr_*`, `si_resto`, `hs_resto`, `sua_resto`, `hr` y `se`.

El DB-HR por la opción simplificada (3.1.2) trae, desde la 1.49.65-dev, `hr_tabiqueria` (tabla 3.1), `hr_separacion_vertical` (tabla 3.2), `hr_puertas` (3.1.2.3.4, 4), `hr_medianerias` (3.1.2.4) y `hr_fachadas` (tablas 2.1 y 3.4, por recinto protegido). Desde la 1.49.67-dev añade `hr_separacion_horizontal` (tabla 3.3, aéreo e impactos), `hr_cubiertas_suelos` (tabla 3.4 en cubiertas planas e inclinadas y en suelos sobre el exterior) y `hr_reverberacion` (2.2 y 3.2: lo que se pide, en REVISAR), y comprueba con los valores entre paréntesis los encuentros con recintos de instalaciones, de actividad y garajes (el `detalle` lo dice). Si el uso del edificio no está regulado por el DB-HR, en su lugar va una sola `hr_simplificada` con `NO APLICA`. La clave `hr` sigue, como `NO COMPROBADO`, para el ruido y las vibraciones de las instalaciones. Para la ficha del Anejo K, el `detalle` de cada fila da por elemento o recinto los valores y el mínimo de la tabla.

| Campo | Tipo | Contenido |
|---|---|---|
| `clave` | texto | Identificador estable: la memoria puede usarlo para enlazar un apartado |
| `documento` | texto | `CTE`, `DB-HE`, `DB-SI`, `DB-SUA`, `DB-HS`, `DB-HR`, `DB-SE` o `Habitabilidad` (norma autonómica) |
| `exigencia` | texto | Nombre legible |
| `articulo` | texto | Artículo o tabla de la norma |
| `estado` | texto | Uno de `INCUMPLE`, `PENDIENTE`, `REVISAR`, `CUMPLE`, `NO APLICA` y `NO COMPROBADO` (de peor a mejor para el resumen; `NO COMPROBADO` nunca cuenta como cumplimiento) |
| `valor`, `limite` | texto | Valor obtenido y límite, ya redactados con sus unidades |
| `alcance` | texto | Qué cubre la comprobación y qué no |
| `ayuda` | booleano | `true` si es una ayuda orientativa, no una exigencia. No entra en el resumen |
| `detalle` | lista | `{texto, estado, elementos: [id…]}` por elemento o motivo |
| `origen` | texto | `calculo` (cálculo de ARQBIM-CTEX). MEMORIAS-CTEX puede añadir `calculo_externo` o `usuario` en su propia copia; el plugin nunca los escribe |

## 9. Lo que hace el lector de MEMORIAS-CTEX con el contrato

1. Comprueba `esquema` y la forma con las mismas reglas que `validar`, y rechaza el fichero si no cumple. Esas reglas son:
   - la presencia y el tipo de cada clave (objeto, lista, texto o null, según §2);
   - `generador` con `programa` y `version` como texto;
   - las dos huellas como SHA-256, y `huella_contenido` igual al contenido;
   - cada comprobación como objeto, con sus campos de texto, su estado y un `detalle` de objetos cuyos `elementos` son textos;
   - una fila de `normativa` por documento citado.

   `validar` nunca lanza una excepción por un dato mal formado: lo devuelve como error. El `.arqbim` de ArqLISP v5.9 es otro formato.
2. Muestra `incompletos`, `proyecto.pendientes` y `no_incluido` como tareas pendientes de la memoria.
3. Guarda `huella_modelo`, `huella_contenido` y `generador.version` con cada redacción.
4. Nunca convierte `NO COMPROBADO` ni `PENDIENTE` en un texto de cumplimiento.

## 10. Previsto para versiones siguientes (sin fecha)

Se añadirán sin romper el `/1`:
- `agentes`;
- `trabajo` (tipo de encargo y título);
- catastro y urbanismo;
- `instalaciones`;
- `mediciones` (ruta y huella del BC3);
- `documentos` aportados;
- la procedencia de cada tipo constructivo;
- las propiedades térmicas de sus capas;
- el ruido y las vibraciones de las instalaciones (DB-HR, 3.3), con los datos de los suministradores.


## 11. Ampliaciones aditivas de la 1.49.73-dev

Un expediente anterior, sin estas claves, sigue siendo válido. Las cifras,
los estados y los textos de las comprobaciones permanecen iguales. No se
obtienen datos analizando los textos redactados.

### 11.1 Edición autonómica y fuentes reproducibles

La fila `Habitabilidad` lleva `edicion` = «Decreto 10/2019, de 12 de febrero
(DOE n.º 33, de 18-02-2019)». `revisado` sigue en `null`: el propietario solo
confirmó las alturas el 07-11-2026; falta el cotejo completo, que se declara
en `motivo`. No es una fecha de revisión normativa.

**Los ejemplos pasan a generarse de forma reproducible; el modelo es el mismo,
con otras identidades.** Los originales se generaron con identidades aleatorias
y no se guardó el DXF de la vivienda sencilla. Por la respuesta de Claude del
28-12-2026, se establece una nueva referencia con
`scripts/generar_ejemplos_arqexp.py` (semilla fija 1497 y fechas fijas). No se
trasplanta una huella a otro modelo. La prueba contrasta las salidas de la base
`ebffa4b` con las nuevas, retirando solo las ampliaciones autorizadas.

| Ejemplo | Huella del modelo, igual en base y ampliación |
| --- | --- |
| Vivienda sencilla | `9ea1cfef0585542e5150592f2d59baf1351e990034b96fba4c649fe822bd1555` |
| Edificio DB-HR | `81114ae1fb7677ef415d9b80fb035de125df8587e11548db9003da69e02a3b9b` |

El generador guarda también los dos DXF. Se entregan en
`docs/ejemplos_arqexp/`, con la biblioteca de prueba. Dos ejecuciones conservan
los bytes de los expedientes; no se exige identidad binaria de las cabeceras
internas del DXF. Todos estos datos son sintéticos.

### 11.2 `envolvente`: vínculo con la solución

Cada fila añade `solucion`, un objeto con `familia` (nombre de lista de
`soluciones`) y `nombre`. Se resuelve mediante `tipologias.tipologia_de`, igual
que el recuento `elementos`, por identidad y después por nombre cuando no hay
identidad asignada. No se enlaza por parecido geométrico.

Si no se encuentra el tipo, `solucion` es `null` y `capas` lleva
`[[espesor_m, material], …]`, procedentes del elemento. Si tampoco hay capas,
la lista está vacía y `motivo_solucion` lo explica. Las piezas sin tipología
propia, como un hueco de cubierta sin registro equivalente, también explican
su ausencia; no se les atribuye la solución de su anfitrión.

### 11.3 `superficies`: identidad y unidad de uso

Cada fila de recinto añade:

- `id`: identidad BIM del recinto, incluso en una fila con error de medición.
- `unidad_uso`: `{id, nombre, tipo}`, o `null` si no está asignada. Las unidades
  actuales no tienen identidad BIM propia: `id` es `null` con `motivo_id` y el
  nombre identifica la unidad en el edificio. Un tipo no declarado queda en
  `null`; no se asigna por el nombre de la unidad.
- `use_deducido`: grupos de uso deducidos del nombre, solo si `use` está vacío,
  con la misma función que las comprobaciones. Es texto; si hay varios grupos,
  se separan con `; `. Si no se deduce, es `null` y `motivo_use_deducido` explica
  si ya existe un uso declarado o si el nombre no permite deducirlo. `use` no cambia.

`totales.por_unidad_uso` es un objeto indexado por nombre, con `unidad_uso`,
`useful_interior`, `exterior_computable`, `computable` y `habitable`. La clave
vacía `""` agrupa los recintos sin asignar. La suma de todas las entradas,
incluida esa, coincide con cada total correspondiente. Los recintos con error
no suman. No se inventa una superficie construida por unidad.

Las áreas siguen midiendo las caras interiores de muros y particiones y
aplican el mismo criterio de SUPERFICIES, sin sustituirlas por áreas a ejes.

### 11.4 `datos_calculo.altura_evacuacion`

| Campo | Unidad o significado |
| --- | --- |
| `descendente_m` | m, máximo de las cotas interiores sobre la salida |
| `ascendente_m` | m, máximo de las cotas interiores bajo la salida |
| `cota_salida_m` | m, nivel de referencia que emplea el cálculo |
| `por_planta` | `null`: el cálculo no genera esa tabla; `motivo_por_planta` lo explica |
| `origen` | `calculo` |
| `motivo` | Motivo si no se ha podido obtener el dato |

Las fórmulas se comparten con SI 3 e instalaciones. No se analiza el texto de
una fila ni se aplica una segunda fórmula. Si no se pudieron comprobar los
recintos o sus unidades, las alturas son `null` con motivo. El cero es una
altura calculada, no un sustituto de un dato desconocido.

### 11.5 `datos_calculo.demanda_acs`

| Campo | Unidad o significado |
| --- | --- |
| `litros_dia_60C` | l/día a 60 °C, **sin pérdidas**; el valor del cálculo existente |
| `ocupacion_personas` | Personas equivalentes empleadas para ACS; puede ser fraccionaria |
| `energia_mensual_kWh` | 12 valores, enero a diciembre; misma serie que usa HE 4, incluidas las pérdidas porcentuales declaradas cuando las hay |
| `perdidas_mensual_kWh` | `null`: no se declara un reparto mensual en kWh; `motivo_perdidas` lo explica |
| `perdidas_porcentaje` | Porcentaje global declarado, o `null` |
| `unidades` | Nombre, dormitorios empleados, `dormitorios_supuestos`, personas equivalentes y litros/día de cada vivienda, con el factor común de centralización |
| `centralizada_declarada` | `si`, `no` o `null`; no se da por declarada la opción que falta |
| `factor_centralizacion` | Factor que aplica el cálculo existente |
| `origen` | `calculo` |
| `motivo`, `motivo_energia` | Información que falta o hipótesis ya empleadas por el cálculo |

No cambia el criterio de HE 4: si falta la centralización, el cálculo existente
no reduce la demanda y mantiene su aviso. El expediente conserva el resultado
y explica esa condición; no lo presenta como una declaración del técnico.
Cuando faltan recintos, unidades o datos de consumo para obtener la demanda
completa, esta es `null`. Si falta provincia o altitud, la serie mensual es
`null` con `motivo_energia`. Si la demanda conocida es cero, la serie tiene
12 ceros sin necesitar una localidad.

**Ejemplos:** vivienda sencilla: altura descendente 0 m, demanda 42 l/día,
1,5 personas equivalentes y un dormitorio supuesto. DB-HR: 3 m, 168 l/día,
6 personas equivalentes y las viviendas A–D. Este último ejemplo no declara
provincia ni altitud, por lo que su energía mensual es `null`; no se le ha
asignado la localidad del otro ejemplo ni modificado el modelo de referencia.

### 11.6 Datos ya existentes de huecos y fuego

En `soluciones.huecos[].definicion.values` ya viajan:

| Clave | Significado y unidad |
| --- | --- |
| `he_uh` | Transmitancia del hueco completo, W/(m²·K); no es la Ug del vidrio ni la Uf del marco |
| `he_clase_aire` | Clase de permeabilidad 1–4; 0 significa sin declarar en el plugin, sin unidad |
| `he_fraccion_vidrio` | Fracción acristalada, 0–1, sin unidad |
| `he_g_vidrio` | Factor solar del vidrio, 0–1, sin unidad |

No se añaden campos para Ug, Uf ni longitudes de separadores. Una ausencia se
mantiene como dato sin declarar. El desglose completo de vidrio y marco sigue
pendiente de desarrollo.

En `definicion` ya pueden viajar `resistencia_fuego` (p. ej. `EI 60`: letras de
prestación y minutos), `reaccion_fuego` (p. ej. `B-s3,d0`) y `reaccion_camara`
(p. ej. `A2-s3,d0`). Son clases **declaradas**, no calculadas a partir de las capas.
Su ausencia no equivale a una clasificación favorable. No sustituyen la
justificación de SI 1, SI 2 o SI 6 ni una declaración de prestaciones.

`docs/ejemplo_tipologias_MEMORIAS.json` contiene un fragmento relleno, validado
con las funciones existentes, con datos ficticios. Se mantiene separado de los
modelos reproducibles para no alterar su huella ni atribuirles prestaciones.
Las respuestas 004 y 005 se consideran aportadas **en parte**.
