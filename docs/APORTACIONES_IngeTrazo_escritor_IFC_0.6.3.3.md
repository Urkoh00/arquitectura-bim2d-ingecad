# Aportaciones a IngeTrazo — escritor IFC (verificado contra 0.6.3.3)

**De:** proyecto del plugin Arquitectura BIM-2D para IngeCAD (Urkoh00). **Para:**
IngeTrazo (`ingelibre/ingetrazo`). **Verificado contra:** IngeTrazo **0.6.3.3**
(`formats/ifc.py`), re-corriendo nuestra cadena real `.arqbim → IGZ → IFC` con
`ifcopenshell` (reglas EXPRESS). **Método del proyecto:** documentar y proponer; el
desarrollador de IngeTrazo decide e implementa. No parcheamos su código.

> Contexto: el contrato `.arqbim`/IGZ **ya conserva** eje, nivel, tipo, material,
> propiedades y anfitrión de cada elemento; lo que sigue se **pierde o deforma al
> escribir el IFC**. Con «IFC4.3 estable» como característica de la 0.6.3, cantidad y
> semántica deberían viajar correctas.

Cada punto es una **incidencia** independiente (sugerencia: abrirlas por separado en
`ingelibre/ingetrazo`, o integrarlas en la serie `ERRORES_Y_MEJORAS`).

---

## I-1 · Longitud de barras por la caja envolvente (no por el eje 3D)

**Síntoma.** Una barra inclinada (lima/par) recibe en el IFC una **longitud derivada de
su caja envolvente**, no de su eje 3D. Una lima de **4,500 m** de eje real sale como
**3,098995 m** (`IFCQUANTITYLENGTH 'Length'`, `Qto_BeamBaseQuantities`). Las
horizontales/verticales salen bien; las inclinadas se **infravaloran**.

**Dónde (0.6.3.3).** `formats/ifc.py`, línea ~369: las cantidades se obtienen de
`class_quantities(obj["class"], faces)` — es decir, **de la malla (faces)**, de donde
sale la longitud por caja.

**Propuesta.** Para elementos lineales (`IfcMember`, `IfcBeam`, y `IfcReinforcingBar`
con su `BarLength`), tomar la **longitud de la directriz/eje 3D** (distancia 3D entre
extremos del contrato, que ya la lleva), no la de la caja de la malla. Volumen y masa
pueden seguir de la malla; la **longitud** debe ser axial.

**Repro.** `tests/test_r34_estructura_ifc.py` del plugin; caso mínimo de subestructura
con limas inclinadas (entrega R34 parcial_15). Comparar, por barra, longitud de eje
del contrato vs `Length` en IFC.

**Prioridad.** Alta (afecta a mediciones de estructura).

---

## I-2 · Estructura espacial en una sola planta

**Síntoma.** Todos los elementos se escriben bajo **una única `IfcBuildingStorey`**,
aunque el **nivel** de cada uno persiste en el contrato/IGZ. Edificios de varias
plantas quedan con la estructura espacial aplanada.

**Dónde (0.6.3.3).** `formats/ifc.py`, línea ~349: se crea **una** `IFCBUILDINGSTOREY`
y todo se contiene/agrega a ella.

**Propuesta.** Crear **una `IfcBuildingStorey` por nivel** (tomando el nivel del
contrato/IGZ) y contener/agregar cada elemento y recinto en su planta. (La agregación
recinto→planta con `IfcRelAggregates` que ya hace 0.6.3.3 es correcta; solo falta que
las plantas sean varias.)

**Prioridad.** Alta para multiplanta; media para vivienda de una planta.

---

## I-3 · Pérdida de semántica al exportar (ObjectType, material, Pset)

**Síntoma.** La red de **pluviales** sale como `IfcBuildingElementProxy` con el nombre
de la pieza, pero **sin `ObjectType`**, con **material asociado solo en 1 de 12**
elementos y **sin `IfcPropertySet`** (ni el `ARQ_Pluviales`: zona pluviométrica,
intensidad, superficie tributaria, diámetros). La geometría viaja; la semántica no. Es
el patrón de **cualquier elemento con Pset propio**.

**Dónde (0.6.3.3).** `formats/ifc.py`: existe `_properties(...)` (línea ~222) que
escribe `IfcPropertySet` + `IfcRelDefinesByProperties`, pero **no se alimenta con los
Pset del contrato** para estos elementos; `ObjectType` queda `$` y la
`IfcRelAssociatesMaterial` no se emite por elemento.

**Propuesta.** Al exportar, **conservar del contrato/IGZ**: el `ObjectType`, la
`IfcRelAssociatesMaterial` por elemento, y los **Pset propios** (p. ej. `ARQ_Pluviales`)
vía el `_properties` ya existente. En estructura esto ya mejora (material 1:1); falta
extenderlo a pluviales y a cualquier elemento con Pset.

**Repro.** `tests/test_r35_cadena_ifc.py`; entrega R35 parcial_16. Comparar ObjectType,
material y Pset del contrato frente al IFC (0 `IfcPropertySet` observados).

**Prioridad.** Alta (es el objetivo «IFC con propiedades», no solo sólidos).

---

## I-4 · Faltan las relaciones de hueco: `IfcOpeningElement` + `IfcRelVoidsElement` + `IfcRelFillsElement`

**Síntoma.** Puertas y ventanas se escriben como `IfcDoor`/`IfcWindow` **sueltas**: no
se emite el **hueco** (`IfcOpeningElement`), ni la relación **muro–hueco**
(`IfcRelVoidsElement`), ni **carpintería–hueco** (`IfcRelFillsElement`). El contrato ya
conoce el muro anfitrión y la posición del hueco.

**Dónde (0.6.3.3).** `formats/ifc.py`: `IFCOPENINGELEMENT` figura en la lista de
entidades (línea ~90) pero **no se crea** la cadena hueco/relleno (no hay
`IfcRelVoidsElement` ni `IfcRelFillsElement` en el escritor).

**Propuesta.** Por cada carpintería con muro anfitrión: crear el `IfcOpeningElement`,
relacionarlo con el muro por `IfcRelVoidsElement` y con la carpintería por
`IfcRelFillsElement`. Es la semántica estándar de vano y la que esperan los visores/IDS.

**Prioridad.** Alta (coherencia BIM de carpinterías; es la reserva nº 2 de nuestro R45).

---

## I-5 · `IfcRelSpaceBoundary` de 2º nivel (recinto ↔ elementos que lo delimitan)

**Síntoma.** No se emiten **límites de recinto**: cada `IfcSpace` no se conecta con los
muros/forjados/carpinterías que lo delimitan (`IfcRelSpaceBoundary2ndLevel`). Es la base
del análisis energético y de la interoperabilidad OpenBIM (y lo que el ArqLISP 2.8 del
propietario ya genera por su cuenta).

**Dónde (0.6.3.3).** `formats/ifc.py`: no hay `IfcRelSpaceBoundary` (solo la agregación
recinto→planta). El contrato tiene la adyacencia recinto–elemento.

**Propuesta.** Emitir `IfcRelSpaceBoundary2ndLevel` por cada cara de recinto contra su
elemento delimitador (interno/externo, físico/virtual), con el elemento relacionado y la
geometría del límite. Habilita medición de envolvente por recinto e IDS.

**Prioridad.** Media-alta (clave para el modelo térmico y OpenBIM; se puede abordar tras
I-1…I-4).

---

## Nota de versiones y reproducibilidad
- Verificado contra **0.6.3.3** (fuente facilitada por el propietario). El repo público
  `ingelibre/ingetrazo` que alcanzamos está en 0.6.2.1; nuestra CI fija `v0.6.3.2` por
  reproducibilidad. Al abrir las incidencias conviene confirmar la etiqueta pública de
  la 0.6.3.3.
- **Ya corregido en 0.6.3.3** (no son incidencia): recintos agregados a la planta
  (`IfcRelAggregates`), coordenadas de mundo y Reference View. Gracias por ello.
- El plugin **no duplica** el escritor IFC: la medición fiable entretanto es el
  despiece/CSV y el contrato (así se indica en el caveat de `EXPORTARBIM`).
