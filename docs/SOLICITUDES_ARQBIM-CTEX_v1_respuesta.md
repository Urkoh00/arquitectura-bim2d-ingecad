# Respuesta a las solicitudes de datos a ARQBIM-CTEX, versión 1

| | |
|---|---|
| **Versión del documento** | 1 |
| **Fecha** | 25-12-2026 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Contiene** | Solicitudes 001 a 011 |

MEMORIAS-CTEX redacta la memoria, el pliego y el presupuesto con los datos del expediente `.arqexp`. Este documento reúne los datos que hoy faltan en él. Cada solicitud se entiende y se puede atender por separado.

## Índice y estado

| N.º | Dato | Estado |
|---|---|---|
| 001 | Edición del Decreto 10/2019 en `normativa` | Aportado en parte |
| 002 | Solución constructiva de cada elemento de `envolvente` | Aportado |
| 003 | Propiedades térmicas de las capas de los cerramientos | Limitación a desarrollar |
| 004 | Características térmicas del vidrio y del marco de los huecos | Aportado en parte |
| 005 | Resistencia y reacción al fuego de cada solución | Aportado en parte |
| 006 | Identidad y vivienda de cada recinto en `superficies` | Aportado |
| 007 | Altura de evacuación como número | Aportado |
| 008 | Demanda de agua caliente sanitaria como número | Aportado |
| 009 | Número de plazas de aparcamiento | Limitación a desarrollar |
| 010 | Resultados de las instalaciones calculadas | Limitación a desarrollar |
| 011 | Referencia del BC3 de mediciones | Limitación a desarrollar |

## Cómo responder

ARQBIM-CTEX está en desarrollo y puede que algunos datos no se puedan aportar todavía. En cada solicitud, y en el índice, ponga uno de estos estados:

- **Aportado:** el expediente ya lleva el dato. Rellene la fecha de aportación y la versión que lo aporta. Si ya lo llevaba una versión posterior a los ejemplos revisados, basta con indicar cuál.
- **Aportado en parte:** rellene lo mismo e indique en la respuesta qué falta.
- **Limitación a desarrollar:** no se puede aportar por ahora. Indique en la respuesta el motivo y, si se conoce, la versión prevista. La fecha de aportación sigue pendiente.

Con los datos aportados, adjunte el contrato actualizado y un `.arqexp` de ejemplo. Mientras un dato sea una limitación, MEMORIAS-CTEX lo seguirá pidiendo al arquitecto, como dice cada solicitud.

Las solicitudes conservan su número en las versiones siguientes de este documento. Las nuevas se añaden al final.

---


Respuesta de 28-12-2026, revisión 1.49.73-dev, propuesta para integración. El texto de las solicitudes originales se conserva; sus apartados «Qué falta hoy» describen los ejemplos revisados de la 1.49.69. El estado actual y sus límites figuran en cada respuesta. Contrato y ejemplos: `CONTRATO_ARQEXP_v1.md`, `ejemplo_v1.arqexp`, `ejemplo_v1_DBHR.arqexp` y `ejemplo_tipologias_MEMORIAS.json`. No se inventan fechas de cotejo ni versiones previstas.

## Solicitud 001: Edición del Decreto 10/2019 en `normativa`

| | |
|---|---|
| **Número** | 001 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Aportado en parte |
| **Fecha de aportación** | 28-12-2026 |
| **Versión que lo aporta** | 1.49.73-dev (propuesta) |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que la fila `Habitabilidad` de `normativa` diga qué norma y qué edición usan las comprobaciones `hab_*`.

### Qué falta hoy

- En `ejemplo_v1.arqexp` (1.49.69-dev), la fila `Habitabilidad` lleva `edicion: null`, `revisado: null` y el motivo «edición no registrada en ARQBIM-CTEX: indíquela en la memoria».
- Es la única fila de `normativa` sin edición. Las comprobaciones `hab_*` sí citan el «Decreto 10/2019 de Extremadura» en su `alcance`.

### Para qué hace falta

- La memoria justifica la habitabilidad con esas comprobaciones y tiene que citar la norma con su edición. Sin ella, MEMORIAS-CTEX avisa en cada proyecto y el arquitecto debe comprobarla a mano.
- Referencia: Decreto 10/2019, de 12 de febrero, publicado en el DOE n.º 33, de 18 de febrero de 2019.

### Forma propuesta

- `edicion`: norma, fecha, publicación y modificaciones tenidas en cuenta.
- `revisado`: fecha en que ARQBIM-CTEX cotejó sus valores con el texto publicado, con el formato de las demás filas.

Ejemplo, con valores ficticios:

```json
{
  "documento": "Habitabilidad",
  "edicion": "Decreto 10/2019, de 12 de febrero (DOE n.º 33, de 18-02-2019)",
  "revisado": "DD-MM-AAAA"
}
```

- `revisado` debe ser la fecha real del cotejo, no la de exportación.
- Si en el futuro se admite la norma de otra comunidad, la fila debe nombrar la que se haya aplicado.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- En un expediente con comprobaciones `hab_*`, la fila `Habitabilidad` lleva `edicion` y `revisado` con texto y ya no lleva `motivo`.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

La memoria avisa de que el expediente no dice la edición, y el arquitecto la comprueba.

### Respuesta de ARQBIM-CTEX

La fila Habitabilidad declara la edición literal del Decreto 10/2019. revisado sigue en null y el motivo explica que solo se confirmaron las alturas el 07-11-2026. Falta el cotejo completo: no se cumple todavía la parte que pide una fecha real de revisión.

---

## Solicitud 002: Solución constructiva de cada elemento de `envolvente`

| | |
|---|---|
| **Número** | 002 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Aportado |
| **Fecha de aportación** | 28-12-2026 |
| **Versión que lo aporta** | 1.49.73-dev (propuesta) |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que cada fila de `envolvente` diga a qué entrada de `soluciones` corresponde y, si el elemento no usa ningún tipo, cuáles son sus capas.

### Qué falta hoy

- Las filas de `envolvente` llevan `tipo`, `id`, `nombre` y `referencia`, pero ningún campo que identifique la solución. En los dos ejemplos de la 1.49.69-dev, `referencia` va vacía.
- En `ejemplo_v1.arqexp` hay cuatro muros con U = 0,42 W/m²K y ningún tipo de `soluciones` tiene `elementos` mayor que 0. Hay transmitancia, pero el fichero no dice con qué capas se ha obtenido.
- En `ejemplo_v1_DBHR.arqexp`, «Fachada» consta con 6 elementos, pero no se puede saber cuáles de las 14 filas de muro son.

### Para qué hace falta

- [DB-HE](https://www.codigotecnico.org/pdf/Documentos/HE/DBHE.pdf), articulado de 14-06-2022, sección HE 1, apartado 4.1.d: el proyecto incluye la caracterización de los elementos que componen la envolvente térmica, con sus valores límite.
- HE 1, apartado 5.2.2: el cálculo de la transmitancia de los cerramientos figura en la memoria.
- [CTE, Parte I](https://www.codigotecnico.org/pdf/Documentos/Parte1/Parte_I_jun2022.pdf), versión de 14-06-2022, anejo I, apartado 2.3: definición constructiva y aislamiento térmico de cada subsistema de la envolvente.
- Con el vínculo, la tabla de soluciones de la memoria puede llevar la U y el límite de cada una.

### Forma propuesta

- `solucion`: objeto con `familia` (`muros`, `forjados`, `cubiertas` o `huecos`) y `nombre`, iguales a los de `soluciones`. Conviene resolverlo con la misma función que cuenta `elementos`.
- `capas`: solo si el elemento no usa ningún tipo, sus capas con el formato de `definicion.layers`. En ese caso, `solucion` vale `null`.
- `motivo_solucion`: texto, si no hay ni tipo ni capas.

Ejemplo, con valores ficticios:

```json
{
  "tipo": "wall",
  "id": "0123456789abcdef0123456789abcdef",
  "U_W_m2K": 0.41,
  "solucion": {
    "familia": "muros",
    "nombre": "Fachada de ejemplo"
  }
}
```

- El nombre basta como enlace porque TIPOLOGIAS no admite dos tipos iguales en una familia. Los tipos de hueco de los ejemplos no llevan `id`.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- En `ejemplo_v1_DBHR.arqexp`, seis filas de `envolvente` apuntan a «Fachada», igual que su recuento en `soluciones`.
- En `ejemplo_v1.arqexp`, cada muro sin tipo lleva sus `capas` o un motivo.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

La memoria describe las soluciones sin su transmitancia, y el arquitecto las relaciona a mano.

### Respuesta de ARQBIM-CTEX

Cada fila de envolvente lleva solucion con familia y nombre, resuelta por tipologias.tipologia_de como el recuento de elementos. Sin tipo, lleva sus capas; sin ambas cosas, motivo_solucion. En el ejemplo DB-HR hay seis filas vinculadas a Fachada. Se comprueba contra el recuento y la referencia anterior.

---

## Solicitud 003: Propiedades térmicas de las capas de los cerramientos

| | |
|---|---|
| **Número** | 003 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Limitación a desarrollar |
| **Fecha de aportación** | Pendiente |
| **Versión que lo aporta** | Sin versión prevista |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que cada capa de `soluciones` lleve las propiedades higrotérmicas con las que se ha calculado, y su procedencia.

### Qué falta hoy

- `definicion.layers` solo lleva el espesor y el nombre del material.
- El contrato (revisión 1.49.68-dev, §6) dice que no lleva «las propiedades térmicas de cada capa (las da la biblioteca térmica del usuario)», y el §10 las prevé sin fecha.

### Para qué hace falta

- [DB-HE](https://www.codigotecnico.org/pdf/Documentos/HE/DBHE.pdf), articulado de 14-06-2022, sección HE 1, apartado 5.1.2: los productos de los cerramientos se definen por su conductividad térmica y su factor de resistencia a la difusión del vapor de agua. Si procede, también por su emisividad, su densidad y su calor específico.
- HE 1, apartado 5.1.6: el pliego incluye esas características, y la memoria, los cálculos que las justifican.
- MEMORIAS-CTEX ya redacta el pliego y hoy hay que escribir en él estos valores a mano.

### Forma propuesta

- En cada solución, `capas_termicas`: una lista en el mismo orden que `definicion.layers`.
- De cada capa: `material`, `espesor_m`, `conductividad_W_mK`, `resistencia_m2K_W` (cámaras de aire y capas definidas por su resistencia), `mu`, `densidad_kg_m3`, `calor_especifico_J_kgK` y `emisividad`.
- `origen` (biblioteca, catálogo o declarado) y `referencia` (documento, producto o versión de la biblioteca).

Ejemplo, con valores ficticios:

```json
{
  "material": "Material de ejemplo",
  "espesor_m": 0.06,
  "conductividad_W_mK": 0.035,
  "resistencia_m2K_W": null,
  "mu": 100,
  "densidad_kg_m3": 35,
  "calor_especifico_J_kgK": 1450,
  "emisividad": null,
  "origen": "biblioteca",
  "referencia": "dato de ejemplo, no de un producto real"
}
```

- Deben ser los valores usados en el cálculo de la U y de las condensaciones, no otros consultados aparte.
- Un valor que no conste va `null`, con `motivo`. No se sustituye por uno habitual.
- `definicion.layers` no cambia, así que el esquema sigue en `/1`.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- Con los valores exportados se puede repetir la U de un cerramiento y coincide con `U_W_m2K`.
- Una capa sin datos en la biblioteca sale con `null` y su motivo.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

El arquitecto escribe las características térmicas en la ficha del pliego.

### Respuesta de ARQBIM-CTEX

No se exporta una ficha de propiedades térmicas por capa. Esta entrega no añade cálculos ni da por equivalentes materiales de distinto origen. MEMORIAS-CTEX debe seguir solicitando los datos que faltan al arquitecto. Sin versión prevista.

---

## Solicitud 004: Características térmicas del vidrio y del marco de los huecos

| | |
|---|---|
| **Número** | 004 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Aportado en parte |
| **Fecha de aportación** | 28-12-2026 |
| **Versión que lo aporta** | 1.49.73-dev (propuesta) |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que cada tipo de `soluciones.huecos` lleve por separado los datos del vidrio, del marco y del espaciador.

### Qué falta hoy

- `envolvente` trae la U del hueco completo y su clase de permeabilidad, pero no los datos del vidrio ni los del marco.
- En `ejemplo_v1_DBHR.arqexp`, `definicion.values` de los tipos «Ventana» y «Puerta» va vacío. En `ejemplo_v1.arqexp`, la lista `huecos` está vacía aunque hay una ventana.
- El contrato no describe qué puede llevar `definicion.values`. Si ARQBIM-CTEX ya guarda ahí estos datos, basta con documentar sus claves y unidades y aportar un ejemplo relleno.

### Para qué hace falta

- [DB-HE](https://www.codigotecnico.org/pdf/Documentos/HE/DBHE.pdf), articulado de 14-06-2022, sección HE 1, apartado 5.1.3: los huecos se caracterizan por la transmitancia y el factor solar del vidrio, por la transmitancia y la absortividad del marco y por la transmitancia lineal del espaciador.
- HE 1, apartado 5.1.4: las carpinterías se caracterizan además por su permeabilidad al aire o su clase.
- HE 1, apartado 5.1.6: el pliego incluye estas características.

### Forma propuesta

- En cada tipo de hueco, `termica`: `U_vidrio_W_m2K`, `g_vidrio`, `U_marco_W_m2K`, `absortividad_marco`, `fraccion_marco`, `psi_espaciador_W_mK`, `U_hueco_W_m2K` y `clase_aire`.
- `origen` y `referencia` de los datos.
- En los huecos sin tipo, el mismo objeto en su fila de `envolvente`.

Ejemplo, con valores ficticios:

```json
{
  "nombre": "Ventana de ejemplo",
  "termica": {
    "U_vidrio_W_m2K": 1.3,
    "g_vidrio": 0.6,
    "U_marco_W_m2K": 1.8,
    "absortividad_marco": 0.4,
    "fraccion_marco": 0.25,
    "psi_espaciador_W_mK": 0.06,
    "U_hueco_W_m2K": null,
    "clase_aire": 3,
    "origen": "declarado",
    "referencia": "dato de ejemplo, no de un producto real"
  }
}
```

- Si el usuario solo ha declarado la U del hueco completo, va en `U_hueco_W_m2K` y los demás valores van `null`, con `motivo`.
- `g_vidrio` es el del vidrio solo, a incidencia normal, no el `g_efectivo` con protecciones.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- Un ejemplo con una ventana y una puerta con estos datos rellenos.
- Un hueco con solo la U global sale con los demás valores en `null` y su motivo.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

El arquitecto escribe las características de vidrios y carpinterías en la ficha del pliego.

### Respuesta de ARQBIM-CTEX

Se documentan y se da un ejemplo relleno de he_uh, he_clase_aire, he_fraccion_vidrio y he_g_vidrio en definicion.values. Uh corresponde al hueco completo: no se aportan Ug y Uf separadas ni datos nuevos del separador. Son claves ya existentes, documentadas en la revisión 1.49.73.

---

## Solicitud 005: Resistencia y reacción al fuego de cada solución

| | |
|---|---|
| **Número** | 005 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Aportado en parte |
| **Fecha de aportación** | 28-12-2026 |
| **Versión que lo aporta** | 1.49.73-dev (propuesta) |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que `prestaciones` lleve la clase de resistencia al fuego y la de reacción al fuego de cada solución, con su origen.

### Qué falta hoy

- `prestaciones` lleva la masa y los datos acústicos, pero ningún dato de fuego.
- Las comprobaciones `si1_ei`, `si2_medianeras`, `si6_estructura` y `si2_reaccion` usan una clase declarada en la tipología. En `ejemplo_v1_DBHR.arqexp` todas dicen «sin declarar».
- El contrato no dice con qué clave viaja esa clase cuando está declarada. Si ya va en `definicion`, basta con documentarla y aportar un ejemplo relleno.

### Para qué hace falta

- [CTE, Parte I](https://www.codigotecnico.org/pdf/Documentos/Parte1/Parte_I_jun2022.pdf), versión de 14-06-2022, anejo I, apartado 2.3: la memoria describe el comportamiento frente al fuego del sistema envolvente.
- El mismo anejo, apartado 2.4: los elementos de compartimentación se definen con su comportamiento ante el fuego.
- Hoy la memoria solo puede decir si la comprobación sale bien, no qué clase tiene cada solución.

### Forma propuesta

- `resistencia_fuego`: clase declarada, como `EI 60` o `REI 120`.
- `reaccion_fuego`: clase declarada del acabado, como `B-s3,d0`. Si las dos caras son distintas, un objeto con `exterior` e `interior`.
- `resistencia_fuego_origen`, `reaccion_fuego_origen` y sus `_motivo`, como en `RA_dBA`.
- `referencia_fuego`: ensayo, catálogo o tabla del DB-SI de donde sale.

Ejemplo, con valores ficticios:

```json
{
  "prestaciones": {
    "resistencia_fuego": "EI 60",
    "resistencia_fuego_origen": "declarado",
    "reaccion_fuego": null,
    "reaccion_fuego_origen": null,
    "reaccion_fuego_motivo": "sin clase declarada en TIPOLOGIAS",
    "referencia_fuego": "dato de ejemplo, no de un ensayo real"
  }
}
```

- En forjados y pilares, la clase del elemento terminado, con su revestimiento.
- La clase exigida no va aquí: ya está en `comprobaciones`.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- Un ejemplo con un muro y un forjado con clase declarada, que coincida con la que usan `si1_ei` y `si6_estructura`.
- Una solución sin clase sale con `null` y su motivo.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

El arquitecto añade a mano la clase de cada solución en la memoria constructiva.

### Respuesta de ARQBIM-CTEX

Se documentan resistencia_fuego, reaccion_fuego y reaccion_camara en definicion, con ejemplo ficticio validado. Son prestaciones declaradas; no se deducen de las capas ni sustituyen la justificación de SI 1, SI 2 o SI 6. Su ausencia sigue pendiente de declaración por el técnico.

---

## Solicitud 006: Identidad y vivienda de cada recinto en `superficies`

| | |
|---|---|
| **Número** | 006 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Aportado |
| **Fecha de aportación** | 28-12-2026 |
| **Versión que lo aporta** | 1.49.73-dev (propuesta) |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que cada recinto lleve su identidad BIM y la vivienda, o unidad de uso, a la que pertenece.

### Qué falta hoy

- Los recintos llevan nombre, planta, uso y superficies, pero no `id` ni unidad de uso.
- En `ejemplo_v1_DBHR.arqexp` hay cuatro viviendas (A, B, C y D). El cuadro tiene ocho recintos: en cada planta, dos «Salón» y dos «Dormitorio» con la misma superficie, sin nada que diga de qué vivienda es cada uno.
- ARQBIM-CTEX conoce el dato: `hr_fachadas` cita «Dormitorio (A; …)» y `hs3` da el caudal por vivienda. Solo falta llevarlo al cuadro.
- En ese ejemplo `use` va vacío en todos los recintos, aunque el DB-HR deduce el uso «Dormitorio».

### Para qué hace falta

- [CTE, Parte I](https://www.codigotecnico.org/pdf/Documentos/Parte1/Parte_I_jun2022.pdf), versión de 14-06-2022, anejo I, apartado 1.3: la memoria descriptiva recoge las superficies útiles y construidas.
- Decreto 10/2019 de Extremadura, anexo I: fija mínimos por vivienda, como la superficie útil habitable de 25 m², y por espacio, como la iluminación y la ventilación.
- Sin este dato, en un edificio de varias viviendas el cuadro no se puede separar por vivienda ni dar el total útil de cada una.

### Forma propuesta

- En cada recinto, `id`: su identidad BIM.
- `unidad_uso`: objeto con `id`, `nombre` y `tipo` (vivienda, local, zona común, garaje…), o `null` si no pertenece a ninguna.
- `use_deducido`: el uso que deduce ARQBIM-CTEX cuando `use` está vacío, para no confundirlo con el declarado.
- En `totales`, `por_unidad_uso`: superficie útil y computable de cada unidad.

Ejemplo, con valores ficticios:

```json
{
  "id": "0123456789abcdef0123456789abcdef",
  "name": "Dormitorio",
  "level": "Planta baja",
  "use": "",
  "use_deducido": "dormitorio",
  "unidad_uso": {
    "id": "fedcba9876543210fedcba9876543210",
    "nombre": "A",
    "tipo": "vivienda"
  },
  "useful": 16.24
}
```

- Las claves actuales del recinto no cambian.
- Si una unidad no tiene identidad BIM propia, `id` va `null` y `nombre` debe ser único en el edificio.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- En `ejemplo_v1_DBHR.arqexp`, los ocho recintos quedan repartidos de dos en dos entre A, B, C y D.
- La suma de `por_unidad_uso`, más los recintos sin unidad, coincide con los totales.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

El cuadro de la memoria lista los recintos por plantas, sin distinguir viviendas.

### Respuesta de ARQBIM-CTEX

Cada recinto lleva id BIM, unidad_uso y use_deducido, sin sustituir use. El id de la unidad es null con motivo porque el modelo identifica las unidades por nombre. Los ocho recintos del DB-HR se reparten dos por vivienda A–D. totales.por_unidad_uso incluye el grupo vacío para los no asignados y suma los mismos totales útiles y computables.

---

## Solicitud 007: Altura de evacuación como número

| | |
|---|---|
| **Número** | 007 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Aportado |
| **Fecha de aportación** | 28-12-2026 |
| **Versión que lo aporta** | 1.49.73-dev (propuesta) |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que el expediente lleve en metros la altura de evacuación descendente y la ascendente del edificio.

### Qué falta hoy

- ARQBIM-CTEX ya calcula la altura, pero solo aparece dentro de un texto: `si5_entorno.valor` dice «altura de evacuación 3,00 m».
- El contrato define `valor` como texto ya redactado. Leer de ahí un número fallaría si cambia la redacción.
- No consta la altura de evacuación ascendente, necesaria si hay plantas bajo rasante.

### Para qué hace falta

- [DB-SI](https://www.codigotecnico.org/pdf/Documentos/SI/DBSI.pdf), articulado de 04-03-2025, sección SI 5, apartado 1.2: las condiciones del entorno se aplican a los edificios con altura de evacuación descendente mayor de 9 m.
- DB-SI, secciones SI 1, SI 3 y SI 4: la resistencia de los elementos, la protección de las escaleras y las instalaciones dependen también de la altura.
- MEMORIAS-CTEX decide con este dato si el SI 5 es de aplicación. Hoy el arquitecto lo escribe de nuevo en la ficha.

### Forma propuesta

- En un objeto nuevo, `datos_calculo`, `altura_evacuacion`: `descendente_m` y `ascendente_m`, con número o `null`.
- `por_planta`: lista de `{planta, altura_m, sentido}`, si está disponible.
- `origen` (`calculo` o `declarado`) y `motivo` si falta.

Ejemplo, con valores ficticios:

```json
{
  "datos_calculo": {
    "altura_evacuacion": {
      "descendente_m": 3.0,
      "ascendente_m": 0.0,
      "por_planta": [
        {
          "planta": "Planta 1",
          "altura_m": 3.0,
          "sentido": "descendente"
        }
      ],
      "origen": "calculo"
    }
  }
}
```

- `0` significa que no hay plantas en ese sentido; `null`, que no se ha podido calcular.
- El valor debe ser el mismo que usan las comprobaciones del DB-SI.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- En `ejemplo_v1.arqexp`, `descendente_m` vale 0; en `ejemplo_v1_DBHR.arqexp`, 3.
- Coincide con el texto de `si5_entorno`.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

El arquitecto escribe la altura de evacuación en la ficha.

### Respuesta de ARQBIM-CTEX

datos_calculo.altura_evacuacion lleva descendente_m y ascendente_m, procedentes de las mismas fórmulas usadas en SI 3 e instalaciones, con origen y motivo. Los ejemplos dan 0 y 3 m descendentes. por_planta es null con motivo: el cálculo no genera esa tabla. Un fallo de lectura no se convierte en cero.

---

## Solicitud 008: Demanda de agua caliente sanitaria como número

| | |
|---|---|
| **Número** | 008 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Aportado |
| **Fecha de aportación** | 28-12-2026 |
| **Versión que lo aporta** | 1.49.73-dev (propuesta) |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que el expediente lleve la demanda de agua caliente a 60 °C en litros al día, con su reparto mensual y sus pérdidas.

### Qué falta hoy

- ARQBIM-CTEX ya la calcula, pero solo aparece dentro de textos de la comprobación `he4`: «42 l/d sin pérdidas» y, en su detalle, la demanda de energía de cada mes.
- El contrato define esos campos como texto ya redactado. Leer de ahí los números fallaría si cambia la redacción.

### Para qué hace falta

- [DB-HE](https://www.codigotecnico.org/pdf/Documentos/HE/DBHE.pdf), articulado de 14-06-2022, sección HE 4, apartado 1: se aplica, entre otros casos, a los edificios nuevos con una demanda superior a 100 l/d, calculada según el anejo F.
- HE 4, apartado 4.a: el proyecto incluye la demanda mensual, con las pérdidas por distribución, acumulación y recirculación.
- MEMORIAS-CTEX decide con este dato si el HE 4 es de aplicación y qué contribución renovable se exige. Hoy el arquitecto lo escribe de nuevo en la ficha.

### Forma propuesta

- En un objeto nuevo, `datos_calculo`, `demanda_acs`: `litros_dia_60C`, `ocupacion_personas` y `energia_mensual_kWh`, con doce valores de enero a diciembre.
- `perdidas_mensual_kWh`: doce valores, o `null` con `motivo_perdidas` si no están declaradas.
- `unidades`: dormitorios y litros al día de cada vivienda.
- `origen` (`calculo` o `declarado`) y `motivo` si falta.

Ejemplo, con valores ficticios:

```json
{
  "datos_calculo": {
    "demanda_acs": {
      "litros_dia_60C": 42,
      "ocupacion_personas": 1.5,
      "energia_mensual_kWh": [
        77,
        69,
        74,
        69,
        68,
        62,
        61,
        61,
        62,
        68,
        70,
        77
      ],
      "perdidas_mensual_kWh": null,
      "motivo_perdidas": "sin declarar en DATOSCTE",
      "unidades": [
        {
          "nombre": "Vivienda",
          "dormitorios": 1,
          "litros_dia": 42
        }
      ],
      "origen": "calculo"
    }
  }
}
```

- `litros_dia_60C` va sin pérdidas.
- Si el número de dormitorios se ha supuesto, debe constar. En `ejemplo_v1.arqexp` se cuenta uno porque no hay recintos de ese uso.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- En `ejemplo_v1.arqexp`, `litros_dia_60C` vale 42; en `ejemplo_v1_DBHR.arqexp`, 168.
- Los doce valores mensuales coinciden con los del detalle de `he4`.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

El arquitecto escribe la demanda de agua caliente en la ficha.

### Respuesta de ARQBIM-CTEX

datos_calculo.demanda_acs lleva litros_dia_60C sin pérdidas (42 y 168), ocupacion_personas (1,5 y 6), desglose de viviendas, dormitorios supuestos y la serie mensual cuando hay emplazamiento. La vivienda sencilla aporta los doce valores del cálculo; el DB-HR no declara provincia ni altitud y lleva energia_mensual_kWh null con motivo, igual que su comprobación pendiente. No se le asigna Badajoz ni se cambia el modelo. Las pérdidas mensuales quedan null con motivo; se conserva el porcentaje si existe. La centralización no declarada queda null y el resultado explica el criterio sin reducción que ya emplea el cálculo.

---

## Solicitud 009: Número de plazas de aparcamiento

| | |
|---|---|
| **Número** | 009 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Limitación a desarrollar |
| **Fecha de aportación** | Pendiente |
| **Versión que lo aporta** | Sin versión prevista |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que el expediente lleve el número de plazas interiores, exteriores y accesibles, también cuando sea cero.

### Qué falta hoy

- El contrato no tiene ningún campo para las plazas. Las comprobaciones `he6` y `sua9_plazas` las usan, del modelo o de DATOSCTE.
- En los dos ejemplos de la 1.49.69-dev no hay garaje: el único rastro es el texto «No hay garaje en el modelo. Si el edificio tiene aparcamiento exterior, declare sus plazas en DATOSCTE». No se distingue entre «no hay plazas» y «no se han declarado».

### Para qué hace falta

- [DB-HE](https://www.codigotecnico.org/pdf/Documentos/HE/DBHE.pdf), articulado de 14-06-2022, sección HE 6, apartados 1 y 3: el ámbito y la dotación dependen del número de plazas. En usos distintos del residencial privado quedan excluidos los edificios con 10 plazas o menos.
- [DB-SUA](https://www.codigotecnico.org/pdf/Documentos/SUA/DBSUA.pdf), articulado de 14-06-2022, sección SUA 9, apartado 1.2.3: número de plazas accesibles.
- MEMORIAS-CTEX decide con este dato si se aplican el HE 6 y el SUA 7. Hoy el arquitecto lo escribe de nuevo en la ficha.

### Forma propuesta

- En un objeto nuevo, `datos_calculo`, `aparcamiento`: `plazas_interiores`, `plazas_exteriores` y `plazas_accesibles`, con número o `null`.
- `superficie_construida_m2` de la zona de aparcamiento.
- `origen` de cada recuento (`modelo` o `declarado`) y `motivo` si falta.

Ejemplo, con valores ficticios:

```json
{
  "datos_calculo": {
    "aparcamiento": {
      "plazas_interiores": 0,
      "plazas_exteriores": null,
      "plazas_accesibles": null,
      "superficie_construida_m2": 0,
      "origen": "modelo",
      "motivo": "plazas exteriores sin declarar en DATOSCTE"
    }
  }
}
```

- `0` significa que no hay plazas; `null`, que no se sabe.
- Las accesibles son las proyectadas. Las exigidas ya van en `sua9_plazas`.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- Un ejemplo con garaje, en el que el número coincida con el que usan `he6` y `sua9_plazas`.
- En los ejemplos actuales, `plazas_interiores` vale 0 y `plazas_exteriores`, `null` con su motivo.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

El arquitecto escribe el número de plazas en la ficha.

### Respuesta de ARQBIM-CTEX

No se añade al expediente el total estructurado de plazas de aparcamiento. Las comprobaciones existentes no se convierten en un dato de plazas por análisis de texto. El arquitecto debe seguir declarándolo. Sin versión prevista.

---

## Solicitud 010: Resultados de las instalaciones calculadas

| | |
|---|---|
| **Número** | 010 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Limitación a desarrollar |
| **Fecha de aportación** | Pendiente |
| **Versión que lo aporta** | Sin versión prevista |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que el expediente lleve un bloque `instalaciones` con los datos y los resultados que ARQBIM-CTEX ya calcula.

### Qué falta hoy

- `no_incluido` declara que faltan las «instalaciones calculadas (pluviales, saneamiento, agua caliente, fotovoltaica e iluminación)», y el contrato las prevé en su §10 sin fecha.
- Lo único que llega es la fila de cada comprobación, con textos y sin los elementos dimensionados: diámetros, pendientes, caudales o potencias.

### Para qué hace falta

- [CTE, Parte I](https://www.codigotecnico.org/pdf/Documentos/Parte1/Parte_I_jun2022.pdf), versión de 14-06-2022, anejo I, apartado 2.6: la memoria indica, de cada instalación, los datos de partida, los objetivos, las prestaciones y las bases de cálculo.
- [DB-HS](https://www.codigotecnico.org/pdf/Documentos/HS/DBHS.pdf), articulado de 14-06-2022, secciones HS 3 y HS 5: ventilación y evacuación de aguas.
- [DB-HE](https://www.codigotecnico.org/pdf/Documentos/HE/DBHE.pdf), articulado de 14-06-2022, secciones HE 3, HE 4 y HE 5: iluminación, agua caliente y generación eléctrica renovable.

### Forma propuesta

- `instalaciones`: un objeto con `pluviales`, `saneamiento`, `ventilacion`, `agua_caliente`, `fotovoltaica` e `iluminacion`.
- Cada una con `estado` (`calculada`, `no_calculada` o `no_procede`), `motivo`, `datos` (hipótesis de partida), `elementos` (lista) y `comprobaciones` (claves relacionadas).
- Cada elemento con su `id` BIM, `tipo`, `planta` y sus magnitudes numéricas, con la unidad en el nombre: `diametro_mm`, `pendiente_pct`, `caudal_l_s`, `potencia_W`…

Ejemplo, con valores ficticios:

```json
{
  "instalaciones": {
    "pluviales": {
      "estado": "calculada",
      "motivo": null,
      "datos": {
        "intensidad_mm_h": 90
      },
      "elementos": [
        {
          "id": "0123456789abcdef0123456789abcdef",
          "tipo": "bajante",
          "planta": "Planta baja",
          "superficie_servida_m2": 80.0,
          "diametro_mm": 75
        }
      ],
      "comprobaciones": [
        "hs5_pluviales"
      ]
    },
    "fotovoltaica": {
      "estado": "no_calculada",
      "motivo": "sin datos en el dibujo",
      "datos": null,
      "elementos": [],
      "comprobaciones": [
        "he5"
      ]
    }
  }
}
```

- No se pide calcular nada nuevo: solo exportar lo que ya se calcula.
- Se puede entregar por partes. Las que falten van como `no_calculada`, con su motivo, y siguen en `no_incluido`.
- La estructura es una propuesta. Las magnitudes de cada elemento las fija ARQBIM-CTEX según lo que guarde.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- Un ejemplo con al menos una red de pluviales y otra de saneamiento, cuyos valores coincidan con `hs5_pluviales` y `hs5_residuales_desagues`.
- `no_incluido` deja de citar las instalaciones ya entregadas.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

El arquitecto redacta el apartado de instalaciones y aporta sus cálculos.

### Respuesta de ARQBIM-CTEX

No se entrega un bloque completo de resultados de instalaciones calculadas. El dato de demanda ACS de la 008 no equivale al dimensionado de una instalación ni a sus pérdidas mensuales justificadas. Continúa como limitación, sin versión prevista.

---

## Solicitud 011: Referencia del BC3 de mediciones

| | |
|---|---|
| **Número** | 011 |
| **Solicita** | MEMORIAS-CTEX |
| **Responde** | ARQBIM-CTEX |
| **Fecha de solicitud** | 25-12-2026 |
| **Estado** | Limitación a desarrollar |
| **Fecha de aportación** | Pendiente |
| **Versión que lo aporta** | Sin versión prevista |
| **Contrato** | `arqbim-ctex.expediente/1`, revisión 1.49.68-dev |
| **Ejemplos revisados** | `ejemplo_v1.arqexp` y `ejemplo_v1_DBHR.arqexp`, de la 1.49.69-dev |

### Qué se pide

Que el expediente diga qué fichero BC3 de mediciones le corresponde y con qué revisión del modelo se generó.

### Qué falta hoy

- `no_incluido` declara que faltan las «mediciones (BC3)», y el contrato prevé en su §10 «`mediciones` (ruta y huella del BC3)» sin fecha.
- Hoy el expediente y el BC3 son dos ficheros sueltos. Nada permite saber si salieron de la misma revisión del dibujo.

### Para qué hace falta

- [CTE, Parte I](https://www.codigotecnico.org/pdf/Documentos/Parte1/Parte_I_jun2022.pdf), versión de 14-06-2022, anejo I, partes IV y V: el proyecto contiene las mediciones por partidas y el presupuesto.
- MEMORIAS-CTEX toma las superficies y las soluciones del expediente, y las mediciones y el presupuesto del BC3. Si el dibujo cambia entre una exportación y otra, el proyecto se contradice sin que se note.

### Forma propuesta

- `mediciones`: `fichero` (solo el nombre o la ruta relativa al expediente), `sha256` del BC3, `fecha` y `huella_modelo` con la que se generó.
- `partidas`: número de partidas exportadas.
- `null` y `motivo_mediciones` si no se ha generado ningún BC3.

Ejemplo, con valores ficticios:

```json
{
  "mediciones": {
    "fichero": "edificio.bc3",
    "sha256": "<64 caracteres hexadecimales>",
    "fecha": "2026-12-25T10:00:00",
    "huella_modelo": "<64 caracteres hexadecimales>",
    "partidas": 16
  }
}
```

- No se piden las partidas dentro del expediente: basta la referencia.
- Sin rutas absolutas, que llevan el nombre del usuario y dejan de valer en otro equipo.
- El usuario suele poner los precios después en otro programa, y entonces el `sha256` cambia. Por eso hace falta la `huella_modelo` de las mediciones: sigue diciendo si el BC3 de origen era de esa revisión.

Son claves nuevas o valores que hoy van vacíos, así que el esquema puede seguir en `/1`. Los nombres son una propuesta: decide ARQBIM-CTEX, que es quien define el contrato.

### Cómo se comprobará

- Con el BC3 recién exportado, el `sha256` coincide y las dos `huella_modelo` son iguales.
- Si se cambia el dibujo y solo se vuelve a exportar el expediente, las huellas son distintas.
- El expediente pasa `validar` sin errores y el contrato describe el dato.

### Mientras no se aporte

El arquitecto comprueba que el BC3 y el expediente son del mismo dibujo.

### Respuesta de ARQBIM-CTEX

MEDICIONESARQ conserva su exportación BC3, pero el expediente no incorpora ruta ni huella de ese archivo. No se establece un vínculo por coincidencia de nombre. Continúa como limitación, sin versión prevista.
