# Encargo a Codex — R46: biblioteca paramétrica de amueblado 2D (Fase 1)

**Base:** `arquitectura-bim2d-ingecad` en **v1.48.42-dev** (identidad `Urkoh00`).
Batería base: **2758 passed, 3 skipped, 0 fallos** (`QT_QPA_PLATFORM=offscreen
INGECAD_SRC=… INGETRAZO_SRC=… ARQ_PERFIL=termico`).

**Encargo directo del propietario:** implementar una **biblioteca paramétrica de
amueblado en 2D** (Fase 1). El 3D se estudiará en el futuro (ver §6). Dirección:
Claude. Ejecuta: Codex, con tests.

## 0. Contexto y por qué

Nuestra orden actual **`BLOQUE`** (`BloqueTool` en `__init__.py`) es un **marcador de
posición**: inserta un rectángulo 0,8×0,6 con una etiqueta de 4 letras en la capa
`ARQ-MOBILIARIO`, con 6 «tipos» que no son símbolos reales. Hay que convertirla en una
**biblioteca de símbolos 2D paramétricos** de verdad, con identidad y clase IFC, para
que el amueblado deje de ser decorativo y pueda proyectarse a 3D/IFC en el futuro.

Referencia estudiada (programa del propietario «Croquis2D», solo como **referencia de
comportamiento**, no se copia código ni se añaden sus dependencias): su
`GeneradorAmueblado` coloca piezas **paramétricas por tipo y tamaño de recinto** —
cocina (encimera, fregadero, placa, frigorífico), baño/aseo (ducha, lavabo, inodoro),
salón (sofá, mesa de comedor), dormitorio (cama simple/doble, armario) — cada pieza
como `{kind, x, y, width, depth, angle, isWetFixture}`. Ese es el nivel de
parametrización que buscamos.

## 1. Catálogo de símbolos 2D paramétricos

Una **biblioteca** de piezas de mobiliario, cada una **dibujada como símbolo 2D limpio**
(no un rectángulo con texto), **paramétrica por ancho/fondo** y colocable por **punto +
ángulo** en la capa `ARQ-MOBILIARIO`. Conjunto mínimo (ampliable):

- **Dormitorio:** cama individual, cama doble, mesita, armario (enlaza con `ARMARIOBIM`
  para el empotrado; aquí el exento).
- **Salón-comedor:** sofá (2/3 plazas), sillón, mesa de centro, mesa de comedor con
  sillas (nº de sillas según largo), mueble de TV.
- **Cocina:** encimera (recta y en L), fregadero, placa, horno, frigorífico, lavavajillas.
- **Baño/aseo:** inodoro, lavabo, bidé, ducha (plato), bañera.
- **Garaje/otros:** coche, escritorio, estantería, electrodoméstico genérico.

Cada tipo tiene **dimensiones por defecto realistas** (editables) y se dibuja con su
geometría característica (p. ej. el inodoro con su tanque y taza, el sofá con brazos y
respaldo, la cama con almohadas), no con una caja.

## 2. Identidad y clase IFC por pieza (clave para el futuro 3D)

Cada pieza insertada lleva en sus datos ARQ (XDATA/propiedades), con el patrón del resto
de elementos del plugin:
- **Clase IFC** adecuada: `IfcFurniture` (mobiliario), `IfcSanitaryTerminal` (sanitarios),
  `IfcSystemFurnitureElement` (encimeras/armarios de cocina), etc.
- **Parámetros**: `ancho`, `fondo`, `angulo`, `cota`/`nivel`, y **`alto` reservado** para
  el 3D futuro (aunque en Fase 1 no se dibuje en 3D).
- Marca de **pieza húmeda** (sanitario/cocina) y **recinto anfitrión** (opcional, por el
  recinto que la contiene).
- **Identidad persistente** por pieza (mismo esquema de id del plugin), para que
  mover/girar/copiar la conserve.

Principio **huella única**: el símbolo 2D y el futuro sólido 3D proceden de la **misma
definición paramétrica** (tipo + ancho + fondo + alto + ángulo + cota). No se inventará
una geometría 3D distinta de la 2D.

## 3. Inserción y edición

- **Colocar** por punto base + rotación, con rastreo y previsualización; **un solo
  Deshacer** por inserción (`transactions.apply_architectural_change` o un compuesto
  seguro, como el resto de órdenes).
- **Editar** (mover, girar, escalar) por las **órdenes nativas** de IngeCAD, reconciliadas
  por el marco como el resto de elementos del plugin (no un editor propio).
- Catálogo accesible desde un **diálogo** (elegir tipo y dimensiones) y desde la orden.

## 4. (Opcional, 2ª parte del encargo) Auto-amueblado por recinto

Inspirado en `GeneradorAmueblado`: una orden que, dado un **recinto** con su uso
(`RECINTO`/`SUPERFICIES` ya dan uso y geometría), **sugiere y coloca** las piezas típicas
por tipo y tamaño (p. ej. dormitorio ≥2,8 m → cama doble + armario). Debe respetar los
barridos de puertas (no colocar sobre el arco de una hoja) y dejar todo en **un solo
Deshacer**. Márcalo como fase 2 del encargo; prioriza §1–§3.

## 5. Reutilización (no duplicar)

- Capa **`ARQ-MOBILIARIO`** ya existente.
- El **patrón de símbolos** de carpintería (cómo se dibujan e identifican puertas/ventanas).
- **`ARMARIOBIM`** para el armario empotrado; aquí solo el mobiliario exento.
- El uso y la geometría de recinto de `RECINTO`/`geom/spaces.py` para el auto-amueblado.
- **No** reimplementes edición genérica ni un motor propio; usa el existente.

## 6. Futuro 3D (NO en este encargo, solo dejarlo preparado)

En Fase 1 es **solo 2D**. Pero como cada pieza queda con tipo + parámetros + clase IFC +
`alto` reservado, el 3D futuro será una **extrusión/representación de esa misma
definición**, exportable a IngeTrazo/IFC como `IfcFurnishingElement`. No escribas 3D ahora;
solo **no cierres la puerta** a ello (parámetros completos en los datos).

## 7. Reglas permanentes (no negociables)

1. **Identidad de TODOS los commits** (autor y committer):
   `Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`. «Unverified» es lo esperado.
2. **Nunca `round()`** para identificar puntos/identidades; tolerancia explícita.
3. **Sin nombres comerciales** (símbolos genéricos; nada de marcas de mobiliario ni de
   otros programas en código, UI ni valores).
4. **Sin terceros**: nada de OpenCV ni dependencias nuevas; Python estándar + lo que ya
   usa el plugin.
5. **No dupliques** el motor de edición/encuentros ni la lógica de carpintería.
6. **Cada cambio con su test que falla primero**; código y textos en español.
7. **Entregar para revisión de Claude** (ZIP + `SHA256SUMS` + parches `git am` sobre
   v1.48.42-dev + informe). **No publicar.**

## 8. Alcance / plazo (nota de director)
El propietario lo quiere en **Fase 1 (2D)**. Es una **ampliación de función**: desarróllala
sin desestabilizar la base (batería siempre verde) y **coordina el perfil** — si no llega a
tiempo para la congelación de la 1.0 (3-12), queda para 1.0.x, pero **no debe retrasar la
1.0**. Mantén `perfiles.PUBLICADOS` coherente con lo que el propietario decida publicar.

## 9. Criterios de aceptación (tests)
- **Catálogo**: cada tipo se inserta como **símbolo 2D paramétrico** (no caja), con sus
  dimensiones por defecto y editables; test que comprueba geometría y capa.
- **Identidad/IFC**: cada pieza lleva su **clase IFC** y parámetros en los datos ARQ; test.
- **Un solo Deshacer** por inserción, que restaura por completo; test.
- **Edición nativa** (mover/girar) conserva identidad y parámetros; test.
- (Si se hace §4) auto-amueblado por recinto respeta barridos de puertas y un solo
  Deshacer; test.
- **Sin nombres comerciales ni terceros**; **batería completa verde** (≥2758).

---

## Addenda (28-11-2026) — indicaciones del propietario a Codex

El propietario ha indicado a Codex dos criterios adicionales, que Claude verificará en la
revisión de la entrega:

1. **Bloques ligeros, con uso moderado de curvas.** Cada símbolo 2D debe dibujarse con
   **pocos segmentos/arcos** (nada de mallas densas ni multitud de arcos): mejor
   rendimiento, regeneración y tamaño de fichero. *Verificación:* contar la complejidad
   de cada símbolo (nº de entidades/vértices/arcos) y rechazar los innecesariamente
   pesados.
2. **Aspa roja en el punto de inserción** de las **imágenes de selección** (miniaturas
   del catálogo): una marca en cruz roja sobre el **punto base** de inserción de cada
   bloque, para que el usuario vea dónde anclará. *Verificación:* el aspa aparece en cada
   miniatura y **coincide** con el punto base real con el que luego se inserta el bloque.
