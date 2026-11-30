# Encargo a Codex — R49: ampliar la biblioteca paramétrica de amueblado 2D (hacia 3D/IFC)

**Base:** `arquitectura-bim2d-ingecad` en **v1.48.46-dev** (identidad `Urkoh00`). Dirección:
Claude. Ejecuta: Codex, con tests. Perfil **`planos`** (la biblioteca es pilar de la 1.0,
`PUBLICADOS` ya la incluye). **No publicar.**

## 0. Contexto y principio
La biblioteca R46 (`arquitectura/muebles_catalogo.py`) tiene **~27 símbolos** en cinco
familias (Dormitorio, Salón-comedor, Cocina, Baño/aseo, Garaje/otros). El propietario la
considera **aún pequeña** y pide ampliarla. Se han repasado como **referencia** (no se copian)
las bibliotecas de **CYPE Arquitectura** (mobiliario; electrodomésticos: campana, cocina,
microondas, frigorífico, lavavajillas, lavadora; sanitarios **con accesibilidad**: barras,
asientos de ducha, salvaescaleras; jardín), **Dibac** y objetos BIM.

**Principio que no cambia (huella única):** cada pieza es `(tipo, nombre, familia, ancho,
fondo, alto, clase_IFC, húmeda)` y su símbolo 2D y su **futuro sólido 3D proceden de la misma
definición paramétrica**. Toda pieza nueva debe quedar **lista para 3D/IFC**: con su **clase
IFC** y su **`alto`** real (no 0, salvo las marcadas «solo 2D», ver §6). El 3D futuro será una
extrusión/representación de esa definición, exportable como `IfcFurnishingElement` y afines.

## 1. Reglas de la biblioteca (heredadas de R46, obligatorias)
- **Símbolos ligeros**: presupuesto explícito de vértices (≤80 por símbolo), pocos arcos.
- **Aspa roja** en el punto de inserción de las miniaturas, **sin** dibujarla en el documento.
- **Sin nombres comerciales** (símbolos y nombres genéricos). **Sin terceros**. Español.
- Inserción por punto + ángulo en `ARQ-MOBILIARIO`, un solo Deshacer; edición nativa.
- **Cada pieza nueva con su test** (geometría, capa, clase IFC, presupuesto de vértices).

## 2. Ampliaciones por familia (piezas NUEVAS; no dupliques las 27 existentes)

### Dormitorio (`IfcFurniture`)
cama juvenil (0,90×1,90), **litera** (0,90×1,90), **cuna** (0,60×1,20), **cómoda**
(1,00×0,50), **tocador con espejo** (1,00×0,45), **canapé/arcón** (igual que cama + tapa),
mesita doble.

### Salón-comedor (`IfcFurniture`)
**sofá rinconera / chaise-longue** (en L, paramétrica), **aparador** (1,60×0,45), **vitrina**
(1,00×0,40), **librería** (ancho paramétrico, baldas), **butaca** (0,75×0,80), **puff**
(0,50×0,50), **mesa redonda** (Ø paramétrico, sillas según perímetro), **mesa ovalada**,
**consola** (1,10×0,35).

### Cocina — la más rica en las referencias
- Mobiliario (`IfcSystemFurnitureElement`): **módulo bajo** (ancho paramétrico, p. ej. 0,60),
  **módulo alto**, **columna** (horno/frigo, 0,60×0,60), **isla de cocina** (paramétrica),
  **office/barra** con **taburetes** (`IfcFurniture`), **fregadero doble** (`IfcSanitaryTerminal`,
  húmeda).
- Electrodomésticos (`IfcElectricAppliance`, IFC4): **lavavajillas** (0,60×0,60), **campana
  extractora** (0,60/0,90), **microondas** (0,50×0,35), **congelador**, **placa de gas** y
  **vitrocerámica** (variantes de `placa`), **horno** si no está ya como módulo.

### Baño/aseo (`IfcSanitaryTerminal`; mobiliario `IfcFurniture`)
**mueble bajo lavabo con encimera** (0,60–1,20×0,50), **doble lavabo** (1,20×0,50), **inodoro
suspendido**, **columna/panel de ducha** (sobre el plato), **toallero** (`IfcFurniture`),
**lavadero/pila** (0,60×0,50, húmeda), **bañera de hidromasaje**. **Mampara** de ducha: línea
fina (ver §6, puede ser solo 2D o `IfcFurnishingElement` fino).

### Electrodomésticos / lavandería — **familia nueva** (`IfcElectricAppliance`)
**lavadora** (0,60×0,60), **secadora** (0,60×0,60), **termo eléctrico/acumulador ACS**
(`IfcElectricAppliance` o `IfcBoiler`), **vinoteca**. (La TV y el ordenador existen/añádelos
como `IfcElectricAppliance` si procede; el **mueble de TV** ya está.)

### Instalaciones visibles (amueblado técnico, útil para la rama energética) — **familia nueva**
Mapea a clases MEP de IFC4 para que el 3D sea exportable:
- **radiador** → `IfcSpaceHeater` (largo paramétrico, 0,10 de fondo).
- **caldera / termo** → `IfcBoiler`.
- **split de aire acondicionado interior** → `IfcAirTerminal` o `IfcUnitaryEquipment`.
- **cuadro eléctrico** → `IfcDistributionBoard`; **caja de contadores**.
(Si alguna clase no la admite aún el escritor IFC de IngeTrazo, la pieza vale igual en 2D con
su clase declarada; el 3D llegará cuando el escritor la acepte —ver nota a IngeTrazo.)

### Garaje / exterior / vehículos
2.º **coche compacto**, **moto**, **bicicleta**, **plaza de aparcamiento** (rótulo),
**plaza accesible PMR** (con símbolo), **aparcabicis**. Vehículos: ver §6.

### Vegetación / exterior
**árbol** (copa Ø paramétrico), **arbusto/maceta**, **césped** (relleno), **piscina**
(contorno). Ver §6 para su clase.

### Accesibilidad (símbolos de comprobación) — **solo 2D** (§6)
**círculo de giro Ø1,50** y **Ø1,20**, **plaza de inodoro accesible** con barras, **símbolo
PMR**. Son **ayudas gráficas de DB-SUA**, no objetos constructivos: no se exportan a 3D/IFC.

## 3. Cómo organizarlo (sin romper R46)
- Añade las filas al `CATALOGO` con su familia; agrupa en el **diálogo** por familia (ya hay
  familias). Mantén el orden de inserción, el aspa y la ligereza.
- Donde una pieza sea **paramétrica de verdad** (librería, isla, módulos de cocina, radiador),
  que `ancho`/`fondo` editables cambien el dibujo (como ya hace `mesa_comedor` con las sillas).
- **Auto-amueblado por recinto** (R46 §4): aprovecha las piezas nuevas por uso (cocina →
  módulos+fregadero+placa+frigo; baño → inodoro+lavabo+ducha; lavandería → lavadora+termo),
  respetando los barridos de puertas y un solo Deshacer.

## 4. Convertibilidad a 3D (requisito del propietario)
Cada pieza nueva debe llevar **`alto` real** y **clase IFC** coherente, de modo que el 3D
futuro sea una extrusión/representación de la misma definición, **sin inventar** una geometría
3D distinta de la 2D. Las piezas con forma característica (inodoro, sofá, bañera) definirán su
**perfil 2D** de forma que el sólido sea una extrusión/combinación simple de ese perfil + alto.

## 5. Nota a IngeTrazo (no es de este encargo)
Algunas clases nuevas (`IfcElectricAppliance`, `IfcSpaceHeater`, `IfcBoiler`,
`IfcDistributionBoard`) pueden no estar aún en el escritor IFC de IngeTrazo (hoy soporta un
conjunto de clases). **Verifica** contra `core/turkiye_delivery.rules()` de 0.6.4.1 qué clases
admite; para las que no, **propón su alta upstream** (como las propuestas de R47) y, mientras,
la pieza vale en 2D con su clase declarada (el importador la degrada a `IfcFurnishingElement`
o `IfcBuildingElementProxy` si la clase no se admite, sin romper la exportación).

## 6. Piezas «solo 2D» (honestidad)
No todo es un objeto IFC constructivo. Márcalas con un flag `solo_2d=True` (alto 0, **no** se
extruyen ni se exportan como sólido): **símbolos de accesibilidad** (círculos de giro, PMR),
**vehículos** (coche, moto, bici — si se exportan, como `IfcFurnishingElement`/proxy, nunca
como elemento constructivo), **vegetación** y **piscina** (o, en IFC4.3, `IfcGeographicElement`;
si no, proxy). No fuerces una clase IFC constructiva donde no la hay.

## 7. Criterios de aceptación (tests)
- Cada pieza nueva: símbolo 2D ligero (≤80 vértices), en `ARQ-MOBILIARIO`, con su **clase IFC**
  y su `alto` (o `solo_2d`), editable por ancho/fondo donde aplique; test por pieza o por grupo.
- El aspa roja aparece en cada miniatura nueva y **no** se guarda en el bloque.
- El auto-amueblado usa las piezas nuevas por uso y respeta barridos y un solo Deshacer.
- **Sin nombres comerciales ni terceros**; **batería completa verde**.
- Entrega para revisión de Claude (ZIP + `SHA256SUMS` + parches `git am` sobre v1.48.46-dev +
  informe). **No publicar.**

## 8. Orden recomendado
Cocina (módulos + electrodomésticos) → Baño (mueble lavabo, doble lavabo, accesibilidad) →
Electrodomésticos/lavandería → Salón/Dormitorio (aparador, librería, cómoda, litera, cuna) →
Instalaciones (radiador, termo, split) → Exterior/vehículos/vegetación/accesibilidad (solo 2D).


## Adenda del propietario — 29-11-2026

Esta adenda prevalece sobre la base y las cantidades mínimas del texto anterior.

- Base de referencia: **v1.48.47-dev**, no v1.48.46-dev.
- La puerta correcta es la **fusión de la puerta de v1.48.47-dev**, conservando
  su hoja, cerco, medidas, mano y sentido, más los tapajuntas por ambas caras y
  la manilla del **Croquis2D v9 recibido**. No adoptar la puerta de v9.1 como
  sustituta: su manilla interior está mal dibujada y debe corregirse.
- Reutilizar las piezas y parámetros de Arquitectura para sus proyecciones;
  no introducir un segundo motor de carpintería ni el escalado global de un bloque.
- Inspiración de diseño: mobiliario minimalista de buen gusto, proporciones claras,
  pocos trazos; consulta de revistas y catálogos como referencia, sin copiar recursos.
- Presentación: galería de miniaturas por familias, propiedades y elección del punto
  de inserción, tomando como referencia la captura y manuales suministrados.
  Aspa roja en la imagen de elección y previsualización, nunca en el documento.
- La lista de Claude es un **mínimo**: se puede ampliar el número de elementos.
- **Rehacer también las piezas existentes** con los nuevos parámetros y el lenguaje
  gráfico común. Conservar los identificadores de tipo; no duplicarlas por cambiar
  de diseño. Las ediciones del usuario conservan identidad y Deshacer/Rehacer.
- La entrega es una propuesta revisable por Claude. No autoriza PR, incidencias,
  publicaciones públicas ni comunicaciones externas.


### Precisiones posteriores del propietario, 29-11

1. **Manillas:** en la lámina revisada, la interior —la que está junto al arco—
   es correcta. Conservarla. La exterior debe ser su reflejo exacto respecto del
   eje de la hoja; dos L paralelas no son correctas. Probar reflexión punto por
   punto, no solo igualdad de longitudes, y regenerar todas las láminas.
2. **Objetos, no solo símbolos:** el plugin genera plantas, alzados y secciones.
   Los muebles físicos deben ser objetos paramétricos 3D de los que deriven las
   vistas. No basta un símbolo con alto/clase guardados para una fase futura.
   Las ayudas puramente gráficas mantienen la excepción solo 2D. Esta precisión
   amplía los apartados 0 y 4 del encargo inicial.

3. **Suelo y esquinas:** todos los puntos de inserción se sitúan sobre el suelo
   de la planta, en una esquina de la huella, preferentemente posterior. Se
   descartan los anclajes centrales; el montaje en pared no levanta el punto base.
4. **Plantas:** las piezas deben poder asociarse a una planta concreta del edificio,
   conservando sus identificadores, capas de nivel y Deshacer/Rehacer.
5. **Diseño:** revisar el diseño de cada elemento. Los muebles de cocina llevan
   puertas y tiradores en su frontal, como geometría propia compartida por las vistas.
