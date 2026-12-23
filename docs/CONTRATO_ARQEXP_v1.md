# Contrato `.arqexp` v1 — expediente del proyecto para MEMORIAS-CTEX

- **Esquema:** `arqbim-ctex.expediente/1`.
- **Lo escribe:** ARQBIM-CTEX desde la v1.49.58-dev (orden `EXPEDIENTEARQ`).
- **Lo lee:** MEMORIAS-CTEX.
- **Revisión:** 1.49.69-dev: el ejemplo del DB-HR tiene su planta 1 en el catálogo y cada elemento asignado a su planta (antes todo figuraba en la planta baja). 1.49.68-dev: `soluciones.*.elementos` cuenta los elementos por la tipología resuelta (identidad o nombre) y `validar` no se interrumpe con datos mal formados. 1.49.67-dev: DB-HR completo por la opción simplificada (tabla 3.3, cubiertas, suelos al exterior, valores entre paréntesis y reverberación). Desde la 1.49.65-dev, datos acústicos declarados en las tipologías (RA, RA,tr, mejoras). Desde la 1.49.63-dev, con las reservas A60-01 a A60-06 de la auditoría de Codex resueltas.
- **Referencia de forma:** `arquitectura_ingecad/expediente.py` (`ESQUEMA`, `CLAVES`, `ESTADOS`, `validar`). Si este documento y el código discrepan, manda el código, y la discrepancia es un error que hay que corregir aquí.
- **Ejemplo:** `docs/ejemplo_v1.arqexp`, generado con la 1.49.69-dev. Es un edificio de prueba de 10 × 8 m con un recinto, una ventana, zona C4 y Badajoz; tiene 59 comprobaciones. Incluye un tipo «Fachada de ejemplo» con masa calculada, RA del catálogo y RA,tr declarado; sus densidades son de prueba, no de ningún material real.
- **Ejemplo del DB-HR:** `docs/ejemplo_v1_DBHR.arqexp`, generado con la 1.49.69-dev; tiene 56 comprobaciones. Bloque de dos plantas (planta baja y planta 1, en el catálogo de niveles) con dos viviendas por planta, forjado entre plantas y cubierta plana, Ld 62 dBA, tipologías con datos acústicos declarados (de prueba, no de productos reales) y las filas `hr_*` con su `detalle` por elemento y por recinto: sirve para la ficha del Anejo K. No tiene puertas entre viviendas, así que `hr_puertas` sale `NO APLICA`.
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

## 2. Claves de primer nivel (todas obligatorias)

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
| `normativa` | lista | Una fila `{documento, edicion, revisado}` por cada `documento` citado en `comprobaciones`. Si ARQBIM-CTEX no tiene registrada la edición, `edicion` y `revisado` valen `null` y la fila añade `motivo` (desde la 1.49.61-dev). Desde la 1.49.69-dev, la Parte I del CTE (`CTE`) y la familia del DB-SE llevan su edición según codigotecnico.org, sin cotejar con su PDF (el texto lo dice); solo `Habitabilidad` queda sin edición `validar` rechaza un documento citado que no tenga fila |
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
