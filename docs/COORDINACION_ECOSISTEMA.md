# Plan de coordinación del ecosistema ARQBIM-CTEX · MEDICIONES-CTEX · MEMORIAS-CTEX · FOTOCADEX

29-12-2026 (revisada el mismo día con el principio de funcionamiento independiente) · Propuesta de Claude (director técnico de ARQBIM-CTEX). **Aprobada por el propietario el 29-12-2026 a las 13:40.** **Revisión 2, aprobada el 31-12-2026**, tras las opiniones de Google AI Studio, Codex, MEDICIONES-CTEX y MEMORIAS-CTEX (`SINTESIS_CLAUDEM_opiniones_de_los_tres_programas_2026-12-31.md`): regla 1 aclarada, decisiones de §6 tomadas, MEDICIONESARQ permanente y juego común de datos de prueba repartido por dueños. **Revisión 3, aprobada el 01-01-2027:** FOTOCADEX entra como cuarto programa (levantamiento de fachadas existentes) y su contrato `fotocadex planta/1` se añade a la regla 3 (reglas comunes v1.3; `RESPUESTA_CLAUDEM_a_FOTOCADEX_consulta_v1_2027-01-01.md`). Coordina CLAUDEM (Claude, coordinador de los programas del ecosistema). Cómo se aplica: `APLICACION_PLAN_COORDINACION_2026-12-29.md`.

## 1. Objetivo

Que cada programa haga solo lo que sabe hacer bien y que un mismo problema se resuelva **de una sola manera y en un solo sitio**.

Cuando dos programas necesitan el mismo dato, lo calcula su dueño. Los demás lo leen y no lo recalculan para sustituirlo. **Comprobar no es sustituir:** un lector puede comprobar la coherencia de lo que recibe (sumas, contraste con la geometría) y avisar de la discrepancia, pero escribe y usa siempre la cifra del dueño.

**Y, a la vez, cada programa debe poder trabajar solo**, según la naturaleza del encargo (§2 bis). La coordinación decide quién manda cuando intervienen varios; no obliga a usarlos juntos.

## 2. Los cuatro programas y lo que hace cada uno

| Programa | Especialidad | Es dueño de | Entrega | Lee |
|---|---|---|---|---|
| **ARQBIM-CTEX** (plugin de IngeCAD) | El **modelo del edificio** y todo lo que se calcula con su geometría | Geometría e identidad BIM de cada elemento; plantas, recintos y unidades de uso; superficies normativas (útil, construida, computable); envolvente y transmitancias; **comprobaciones del CTE** (HE, HS, SI, SUA, HR, habitabilidad) y sus datos de cálculo (alturas de evacuación, demanda de ACS…); ediciones de la normativa que aplica; cantidades geométricas de cada elemento | `.arqexp` (expediente), IFC directo (con cantidades y, en adelante, códigos de partida `ARQ_Partidas`), `.arqbim`/`.igz` para IngeTrazo, datos para los programas de certificación energética | Las solicitudes de los demás; la XDATA `planta/1` de FOTOCADEX |
| **MEDICIONES-CTEX** | **Medir y presupuestar**: de la cantidad del modelo o del plano a la partida y al precio | Criterios de medición; descomposición en partidas; bases de precios; presupuesto; **el fichero BC3**; medición de modelos y planos de terceros | BC3 medido (y valorado si hay precios); resumen por capítulos | IFC (sobre todo el directo de ARQBIM-CTEX), planos, BC3 de terceros |
| **MEMORIAS-CTEX** | **Redactar** los documentos escritos del proyecto | Textos de la memoria, pliego, estudio de residuos, informe y valoración, suministros; datos administrativos del encargo (agentes, encargo, emplazamiento administrativo); la redacción de la normativa aplicable | Documentos (`.docx`, PDF) | `.arqexp`, BC3, informe XML del certificado energético, IFC (solo para lo que no traiga el `.arqexp`) |
| **FOTOCADEX** | **Levantar fachadas existentes** a partir de fotografías y medidas tomadas en obra | Rectificación de la imagen; alzado levantado; posición y tamaño de cada hueco (ancho, alto, antepecho, flecha) con su error estimado y su origen `medido` | Alzado DXF en metros (capas `FC_ALZADO_*` y `FC_PLANTA_*`) y datos de cada hueco con el contrato `fotocadex planta/1` | Fotografías y medidas de obra del técnico |

**Fuera del ecosistema, pero conectados:**
- **IngeCAD e IngeTrazo** son los anfitriones de ARQBIM-CTEX: no se modifican sin autorización del propietario.
- **Programas oficiales de certificación energética** (HULC, CYPETHERM HE Plus, SG SAVE, TeKton3D TK-CEEP, CE3X, CERMA): calculan la calificación. ARQBIM-CTEX les prepara los datos y MEMORIAS-CTEX lee su informe XML.
- **IngePresupuestos:** en estudio como compañero de MEDICIONES-CTEX.

## 2 bis. Funcionamiento independiente

Cada programa debe resolver por sí solo los encargos que son de su naturaleza, sin exigir los demás:

| Programa | Encargos que resuelve solo | De dónde saca lo que no es suyo |
|---|---|---|
| **ARQBIM-CTEX** | Dibujo y modelo BIM, comprobación del CTE, exportación a IFC e IngeTrazo, y un BC3 de mediciones sin valorar | No necesita a los demás; sin datos de FOTOCADEX, los huecos toman las alturas por defecto |
| **MEDICIONES-CTEX** | Medición y presupuesto de un IFC de cualquier programa, de un plano DXF, DWG o PDF, o de un BC3 de terceros | Si no hay IFC de ARQBIM-CTEX, mide con sus propios criterios sobre lo que haya |
| **MEMORIAS-CTEX** | Memoria, informe y valoración, residuos, pliego y suministros de una obra sin modelo; por ejemplo, una reforma o una autorización de servicio | Lo que no traiga un `.arqexp`, lo introduce el técnico o lo lee de un BC3 o un IFC de terceros |
| **FOTOCADEX** | Alzado levantado de una fachada existente, útil por sí mismo, con la escala, las medidas de partida y el error declarados | No necesita a los demás |

**Reglas para que la independencia no rompa la coordinación:**
1. **El origen va siempre declarado.** Un dato que no viene de su dueño lleva su origen: `usuario`, `medido` (por el propio programa) o `externo` (fichero de otro programa o de un tercero). Nunca se presenta como si lo hubiera calculado el dueño.
2. **Si llega el fichero del dueño, manda el dueño.** Cuando aparece después el `.arqexp`, el IFC directo o el BC3 de su dueño, sus datos sustituyen a los provisionales. Si difieren, el programa enseña la diferencia y no la oculta ni la promedia.
3. **Sin el dueño, el programa calcula con su propio método,** pero con el mismo criterio común (§5): unidades, `null` con motivo y estados. Si el dato exige un cálculo normativo que no es de su especialidad, como el cumplimiento del CTE en MEMORIAS-CTEX, no lo calcula: lo pide al técnico como dato declarado, con su origen.
4. **Módulos que se pueden entregar por separado.** Si una parte de un programa se entrega sola, por ejemplo el módulo de autorizaciones de servicio de MEMORIAS-CTEX para los centros del IJEX, debe funcionar sin los otros programas. Solo usa los contratos si el usuario los aporta.
5. **Las pruebas cubren los dos modos.** Cada programa prueba un encargo completo **sin** ficheros de los otros y otro **con** ellos, y comprueba que con ellos manda el dueño.

## 3. Quién resuelve cada problema

Cada fila tiene un solo dueño. «Lee» significa que lo toma tal cual, sin recalcular.

| Problema | Dueño | ARQBIM-CTEX | MEDICIONES-CTEX | MEMORIAS-CTEX | FOTOCADEX |
|---|---|---|---|---|---|
| Geometría, plantas e identidad de los elementos | ARQBIM | Calcula | Lee (IFC) | Lee (`.arqexp`) | — |
| Superficie útil, construida y computable (criterio normativo) | ARQBIM | Calcula | Lee si la necesita; no la usa como medición de partidas | Lee y redacta | — |
| Cantidad de una partida (m², m³, ud con su criterio de medición) | MEDICIONES | Entrega las cantidades geométricas y el código de partida | Calcula, con su criterio declarado | Lee del BC3 | — |
| Cumplimiento del CTE y habitabilidad | ARQBIM | Calcula | — | Lee y redacta; **nunca** convierte `NO COMPROBADO` ni `PENDIENTE` en cumplimiento | — |
| Zona climática, U, puentes térmicos y sombras | ARQBIM | Calcula | — | Lee | — |
| Calificación energética | Programa oficial | Prepara los datos | — | Lee el informe XML | — |
| Ediciones de la normativa y su revisión | ARQBIM (`normativa_fuentes`) | Registra | — | Cita esas mismas ediciones; si falta una, la pide | — |
| Precios, presupuesto y BC3 | MEDICIONES | Solo BC3 de **mediciones sin valorar** (MEDICIONESARQ, permanente; §6) | Calcula y escribe | Lee; comprueba y avisa, pero escribe la cifra del BC3 | — |
| Residuos, pliego y textos legales | MEMORIAS | — | Aporta las cantidades por partida | Redacta | — |
| Agentes, encargo y datos administrativos | MEMORIAS | — | — | Recoge | — |
| Fachada existente: medidas de huecos y su error, tomadas de la foto | FOTOCADEX | Lee la XDATA `planta/1` con su validador; en cuanto el hueco entra en el modelo, su dueño es ARQBIM | Mide sobre el alzado DXF con su criterio; conserva su rectificación para trabajar solo, pero con alzado de FOTOCADEX manda este | — | Mide y declara el error |

**Si una medición del presupuesto y una superficie normativa no coinciden**, no es un error: miden cosas distintas. Cada una declara su criterio, y ningún programa corrige el dato del otro.

## 4. Contratos entre programas

Los programas **solo se comunican por ficheros con contrato versionado**. Ninguno importa código de otro.

| Contrato | Va de → a | Dueño | Estado |
|---|---|---|---|
| `.arqexp` (`arqbim-ctex.expediente/1`) | ARQBIM → MEMORIAS | ARQBIM | Vigente; documento, ejemplos reproducibles y `validar`. JSON Schema previsto en la v1.49.74 |
| IFC directo (IFC4 DTV) con cantidades y `ARQ_Partidas` | ARQBIM → MEDICIONES (y MEMORIAS) | ARQBIM | Vigente sin partidas; `ARQ_Partidas` en la v1.49.74, con la convención propuesta por MEDICIONES |
| BC3 (FIEBDC-3) | MEDICIONES → MEMORIAS; ARQBIM → MEDICIONES (MEDICIONESARQ, sin valorar) | MEDICIONES | Vigente; falta un documento de perfil común (§5.4) |
| Resumen de presupuesto por capítulos, con el SHA-256 del BC3 | MEDICIONES → MEMORIAS | MEDICIONES | Previsto; lo propone MEDICIONES |
| `.arqbim`/`.igz` y `.arqcambios` | ARQBIM ↔ IngeTrazo | ARQBIM | Vigente |
| Informe XML del certificado energético (formato oficial) | Programas oficiales → MEMORIAS | El MITECO | Vigente; ARQBIM-CTEX no lo emite |
| XDATA `fotocadex planta/1` (APPID `FOTOCADEX`) en las líneas de los huecos del DXF | FOTOCADEX → ARQBIM (`LINEASAMURO`) | FOTOCADEX | Previsto; documento `docs/CONTRATO_FOTOCADEX_PLANTA_v1.md`, ejemplos y validador en FOTOCADEX; lectura en ARQBIM en la versión siguiente a la v1.49.78 |
| Alzado DXF de FOTOCADEX (metros, capas `FC_ALZADO_*`) | FOTOCADEX → MEDICIONES | FOTOCADEX | Previsto; MEDICIONES mide sobre él |
| Solicitudes (`SOLICITUDES_<programa>_v1`) | MEMORIAS o MEDICIONES → ARQBIM, y entre MEMORIAS y MEDICIONES | Quien recibe la solicitud | Vigente entre MEMORIAS y ARQBIM |

**Cada contrato tiene obligatoriamente:**
1. un documento con su versión (`docs/CONTRATO_*.md`) en el repositorio del dueño;
2. ejemplos reproducibles generados por un script del dueño;
3. un validador en el dueño, que no escribe nada que no lo pase;
4. un validador **propio** en cada lector, que rechaza lo que no cumple sin interrumpirse;
5. una prueba de ida y vuelta en la CI del dueño **y** una prueba de lectura de los ejemplos en la CI de cada lector.

**Cambios de un contrato:**
- **Añadir claves** mantiene la versión (`/1`), y el lector ignora las que no conoce.
- **Quitar una clave o cambiar su significado** obliga a subir de versión (`/2`) y a avisar a los lectores antes de publicarla.
- **Los cambios se piden por solicitud,** nunca editando el repositorio del otro.

## 5. Convenciones comunes

Valen igual en todos los programas, para que nadie aborde el mismo problema de otra manera.

### 5.1 Datos

- **Nada se presume.** Lo que falta va `null` con su `motivo`. `0` significa «no hay»; `null` significa «no se sabe».
- **Unidades:** metros, m², m³, kg, W/m²K, grados, y euros en el BC3. El nombre del campo lleva la unidad cuando hace falta (`U_W_m2K`, `descendente_m`).
- **Sin redondeos en los datos.** Se redondea solo al presentar. En el BC3, los decimales los fija el registro `~K` y se leen de él; nunca se suponen 2.
- **Fechas** en ISO 8601. **Texto** en UTF-8.
- **Números no finitos** (NaN, infinito): nunca se escriben; van `null`.

### 5.2 Identidad y versiones del modelo

- **Identidad:** cada elemento se cita por su identidad BIM (32 hexadecimales en el `.arqexp`; GlobalId en el IFC directo, derivado de ella). Nunca se usa el manejador del DXF ni el nombre.
- **El IFC de IngeTrazo** pone sus propios GlobalId: no sirve para enlazar ni para comparar versiones.
- **Huellas:** `huella_modelo` (revisión del dibujo) y `huella_contenido` (resultado exportado). Quien redacta o presupuesta guarda las dos, y también el SHA-256 de cada BC3, IFC o XML que use. Si cambian, sus apartados pasan a «desactualizado»; no se mezclan datos de dos revisiones. El IFC directo llevará `huella_modelo` en un conjunto `ARQ_Origen` de su `IfcProject` (clave nueva, sin cambio de versión).

### 5.3 Estados de cumplimiento

`INCUMPLE`, `PENDIENTE`, `REVISAR`, `CUMPLE`, `NO APLICA` y `NO COMPROBADO`, con el mismo significado en todos.
- **`NO COMPROBADO`** nunca se redacta como cumplimiento.
- **Lo que escribe el usuario** en MEMORIAS-CTEX se marca con su origen (`usuario` o `calculo_externo`) y nunca se presenta como cálculo de ARQBIM-CTEX.

### 5.4 Lectura de ficheros de terceros

- **Topes de tamaño:** se comprueban antes de leer; se descomprime con tope; se rechaza una razón de compresión anómala, el anidamiento excesivo y las claves duplicadas.
- **Errores** al leer: van como mensaje y nunca interrumpen el programa.
- **Lectores de BC3:** hoy hay tres (el de MEDICIONES-CTEX nació copiado del de MEMORIAS-CTEX). Cada programa conserva el suyo, porque debe abrir BC3 de terceros sin los otros dos. Un fallo común se corrige en los tres, cada uno en su código.
- **Juego común de datos de prueba** (31-12-2026): ficheros inventados, cada uno con el resultado que debe dar, que cada programa copia como datos (no como código) y prueba en su CI. Cada parte la mantiene el dueño del formato:
  - **BC3:** MEDICIONES-CTEX (fórmulas heredadas, exponentes, indirectos, niveles, textos y totales);
  - **IFC directo y `.arqexp`:** ARQBIM-CTEX (los ejemplos reproducibles, con nulos, ceros y dibujos en mm y m);
  - **informe XML energético:** MEMORIAS-CTEX (incluidos NaN e infinitos).
  - **alzado DXF y XDATA `planta/1`:** FOTOCADEX (huecos con alturas distintas, sin datos, con ancho que no cuadra y con XDATA dañada).
  Sin proyectos reales en los repositorios. **No hay paquete común de código:** la regla de no importar código de otro programa se mantiene.

### 5.5 Normativa

- **Una sola fuente:** las ediciones y su revisión las registra ARQBIM-CTEX, cotejadas con el PDF oficial cuando el plugin usa sus tablas.
- **Una sola edición por norma:** MEMORIAS-CTEX cita las mismas; si necesita otra norma o edición, la pide.

### 5.6 Código y forma de trabajo

- **Licencia:** GPL-3.0-or-later, con cabecera SPDX y `# Resumen:` en cada fichero.
- **Idioma:** código y textos en español.
- **Sin marcas comerciales en el código;** solo en la documentación.
- **Sin dependencias nuevas** en el núcleo sin autorización.
- **Pruebas:** primero la prueba, que debe fallar antes del cambio. No se regeneran referencias para que pasen.
- **Datos:** ningún dato de terceros ni personal en los repositorios.
- **CI:**
  - los artefactos se guardan de 3 a 7 días;
  - el instalable solo se sube en `main` o en las etiquetas;
  - las versiones definitivas van como publicaciones (Releases).

## 6. Transiciones (decididas el 31-12-2026)

1. **Dueño del BC3:**
   - MEDICIONES-CTEX es el único que escribe BC3 valorados y el dueño del formato.
   - MEDICIONESARQ de ARQBIM-CTEX se **conserva de forma permanente** como exportación de **mediciones sin valorar**, para que ARQBIM-CTEX siga sirviendo solo. El juego común de pruebas vigila que mida lo mismo que MEDICIONES-CTEX con las mismas partidas.
   - MEMORIAS-CTEX lee. Puede comprobar las sumas y avisar, pero escribe siempre la cifra del BC3 o del resumen de MEDICIONES-CTEX. Su lector propio sirve para presupuestos de terceros, con el origen declarado.
2. **Datos administrativos y urbanísticos** (agentes, catastro, urbanismo, documentos aportados): son de MEMORIAS-CTEX y no van en el `.arqexp`. ARQBIM-CTEX solo conserva lo que necesita para calcular (parcela, emplazamiento y zona climática).
3. **Cantidades del `.arqexp` frente al BC3:** el `.arqexp` no lleva mediciones de partidas. El enlace con MEDICIONES-CTEX se hará con su **resumen de presupuesto** (contrato que propone MEDICIONES-CTEX), que lleva el SHA-256 del BC3; no se copian cantidades.
4. **Contraste del IFC del dueño en MEDICIONES-CTEX:** con el IFC directo de ARQBIM-CTEX, MEDICIONES-CTEX toma sus cantidades y aplica su criterio de medición; el contraste con el sólido solo puede dar un aviso. Con un IFC de terceros mantiene su contraste y su criterio.

## 7. Cómo se coordinan

- **Cada programa en su repositorio:** ninguna sesión, de Claude o de Codex, cambia el repositorio de otro programa. Lo que necesita, lo pide.
- **Solicitudes:** un documento por emisor y receptor (`SOLICITUDES_<receptor>_v1.md`). Cada solicitud lleva número, qué se pide, para qué, cómo se comprobará, estado y respuesta. Las respuestas no prometen versiones.
- **Registro de decisiones:** las decisiones que afectan a más de un programa se anotan en el Proyecto de ARQBIM-CTEX (contratos y reparto) y se copian a los otros dos.
- **Avisos de versión:** al publicar un cambio de contrato, el dueño entrega al propietario el contrato, los ejemplos y una nota para los lectores.
- **Auditorías:** las de todos los programas se hacen con el mismo formato y la misma guía del ecosistema.
- **Autorizaciones del propietario:** las necesitan los cambios que afectan a otro programa, a IngeCAD o IngeTrazo, o a terceros.

## 8. Bloques para el «cerebro» de cada programa

Cada bloque está pensado para pegarse **tal cual** en las instrucciones del Proyecto de claude.ai de su programa. Conviene además añadirlo como `AGENTS.md` en la raíz de su repositorio, para que Codex lo lea también. Todos comparten la parte común y difieren en «Lo que haces» y «Lo que no haces».

### 8.1 Bloque común (va en todos)

```text
ECOSISTEMA CTEX: REGLAS COMUNES (v1.3, 01-01-2027)
Formas parte de cuatro programas libres del mismo propietario: ARQBIM-CTEX (modelo BIM y comprobaciones del CTE, plugin de IngeCAD), MEDICIONES-CTEX (medición, partidas, precios y BC3), MEMORIAS-CTEX (redacción de los documentos del proyecto) y FOTOCADEX (levantamiento de fachadas existentes desde fotografías).
1. Un dueño por dato: si tienes el fichero de su dueño, lee el dato de él y no lo recalcules para sustituirlo. Comprobar no es sustituir: puedes comprobar su coherencia (sumas, contraste con la geometría) y avisar de la discrepancia, pero escribes y usas siempre la cifra del dueño. Si un dato que necesitas siempre te falta, pídelo con una solicitud.
2. Funcionas solo cuando el encargo lo pide: sin los otros programas, obtén el dato por tus medios (introducido por el usuario, medido por ti o de un fichero de terceros), declara siempre su origen (usuario, medido o externo) y no calcules lo que exige otra especialidad, como el cumplimiento del CTE fuera de ARQBIM-CTEX. Cuando llegue el fichero del dueño, manda el dueño y enseñas las diferencias.
3. Solo ficheros con contrato versionado: .arqexp (dueño ARQBIM), IFC directo de ARQBIM con ARQ_Partidas (dueño ARQBIM), BC3 y resumen de presupuesto (dueño MEDICIONES), XDATA fotocadex planta/1 con APPID FOTOCADEX y alzado DXF (dueño FOTOCADEX) e informe XML del certificado energético (formato oficial). Nunca importes código de otro programa ni cambies su repositorio; no hay paquete común de código. Lo común son los datos de prueba: cada dueño mantiene los de su formato y cada programa los prueba con su propio lector.
4. Valida todo lo que leas con tu propio lector: topes de tamaño, sin NaN, sin claves duplicadas y sin interrumpirte por un fichero dañado.
5. Nada se presume: lo que falta va null con su motivo; 0 es «no hay». Sin redondeos en los datos: se redondea solo al presentar; los decimales del BC3 salen de su registro ~K.
6. Identidad: los elementos se citan por su identidad BIM o por el GlobalId del IFC directo, nunca por el manejador ni el nombre. El IFC de IngeTrazo no conserva las identidades.
7. Huellas: guarda huella_modelo y huella_contenido, y el SHA-256 de cada BC3, IFC o XML que uses; si cambian, lo que dependía de ellos pasa a «desactualizado».
8. Estados INCUMPLE, PENDIENTE, REVISAR, CUMPLE, NO APLICA y NO COMPROBADO: mismo significado en todos. NO COMPROBADO nunca es cumplimiento.
9. Normativa: las ediciones las registra ARQBIM-CTEX; cita esas.
10. Contratos: añadir claves mantiene la versión; quitar o cambiar significado obliga a /2 con aviso previo. Los cambios se piden, no se hacen en el otro programa.
11. Comunes: GPL-3.0-or-later; español; sin marcas comerciales en el código; pruebas primero; sin datos de terceros ni personales en el repositorio; artefactos de CI de 3 a 7 días y publicaciones (Releases) para las versiones; nada a terceros sin autorización expresa del propietario.
Documento de referencia: PLAN_COORDINACION_ARQBIM_MEDICIONES_MEMORIAS-CTEX (Proyecto de ARQBIM-CTEX).
```

### 8.2 ARQBIM-CTEX

```text
LO QUE HACES (ARQBIM-CTEX): eres el dueño del modelo del edificio y de todo lo que se calcula con su geometría: identidad BIM, plantas, recintos y unidades de uso, superficies normativas, envolvente, transmitancias, sombras, comprobaciones del CTE y habitabilidad, datos de cálculo (evacuación, ACS…) y ediciones de la normativa. Funcionas sin los demás programas. Escribes el .arqexp, el IFC directo (con cantidades y ARQ_Partidas), el .arqbim/.igz para IngeTrazo y los datos para los programas oficiales de certificación energética. Lees con tu propio validador la XDATA fotocadex planta/1 de los huecos (alto y antepecho medidos, con origen externo: FOTOCADEX; si el ancho no cuadra con las líneas, avisas y no la usas) y no conviertes las capas de alzado. Atiendes las solicitudes de MEMORIAS-CTEX, MEDICIONES-CTEX y FOTOCADEX y publicas contrato, ejemplos reproducibles y validador de cada fichero; mantienes los datos comunes de prueba del IFC directo y del .arqexp.
LO QUE NO HACES: no valoras ni presupuestas (el BC3 de MEDICIONESARQ es solo de mediciones sin valorar, permanente para trabajar solo, y debe medir lo mismo que MEDICIONES-CTEX); no redactas documentos del proyecto; no recoges agentes ni datos administrativos; no calculas la calificación energética ni emites su informe XML; no modificas IngeCAD ni IngeTrazo sin autorización.
```

### 8.3 MEDICIONES-CTEX

```text
LO QUE HACES (MEDICIONES-CTEX): eres el dueño de la medición y del presupuesto: criterios de medición, partidas, bases de precios y el fichero BC3. Mides el IFC (prefiere el IFC directo de ARQBIM-CTEX y sus códigos ARQ_Partidas, con PartNN_Codigo, PartNN_Unidad y PartNN_Funcion) o el plano cuando no hay modelo, y demuestras de dónde sale cada cantidad. Entregas el BC3 y el resumen de presupuesto (contrato versionado, con el SHA-256 del BC3) para MEMORIAS-CTEX. Mantienes el juego común de BC3 inventados de prueba para los tres lectores. Con el IFC directo de ARQBIM-CTEX tomas sus cantidades y aplicas tu criterio; el contraste con el sólido solo da avisos. Con el alzado DXF de FOTOCADEX mides sobre él: su geometría de fachada manda sobre tu propia rectificación.
SOLO: mides cualquier IFC, plano, fotografía rectificada o BC3 de terceros sin necesitar a ARQBIM-CTEX ni a FOTOCADEX, con tus criterios y el origen declarado.
LO QUE NO HACES: no recalculas superficies normativas, comprobaciones del CTE ni datos energéticos cuando tienes el fichero de ARQBIM-CTEX (son suyos; si una medición difiere de una superficie normativa, cada una declara su criterio); no redactas memoria ni pliego; no cambias el modelo ni sus identidades; no inventas un código de partida ni una función que el modelo no trae: queda sin medir, con su motivo.
```

### 8.4 MEMORIAS-CTEX

```text
LO QUE HACES (MEMORIAS-CTEX): eres el dueño de la redacción: memoria del proyecto, pliego, estudio de residuos, informe y valoración, suministros, y los datos administrativos del encargo (agentes, encargo, catastro y urbanismo). Redactas a partir del .arqexp de ARQBIM-CTEX, del BC3 de MEDICIONES-CTEX y del informe XML de los programas oficiales de certificación energética. Marcas con su origen lo que escribe el usuario. Mantienes los datos comunes de prueba del informe XML energético.
SOLO: sin .arqexp ni BC3 (reformas, autorizaciones de servicio, valoraciones…) redactas con los datos que introduce el técnico o con ficheros de terceros, siempre con su origen; tus módulos que se entregan por separado funcionan sin los otros programas.
LO QUE NO HACES: no calculas ni corriges el cumplimiento del CTE, superficies, alturas, demandas ni ningún dato del .arqexp; no conviertes NO COMPROBADO ni PENDIENTE en cumplimiento; no calculas mediciones ni precios (los lees del BC3 o del resumen de MEDICIONES-CTEX; puedes comprobar las sumas y avisar, pero escribes su cifra); no citas otra edición de una norma que la registrada por ARQBIM-CTEX. Si te falta un dato, lo pides por solicitud a su dueño.
```

### 8.5 FOTOCADEX

```text
LO QUE HACES (FOTOCADEX): eres el dueño del levantamiento de fachadas existentes a partir de fotografías y de medidas tomadas en obra: la rectificación de la imagen, el alzado levantado y la posición y el tamaño de cada hueco (ancho, alto, antepecho y flecha), siempre con su error estimado y su origen «medido». Entregas un alzado DXF en metros, con las capas FC_ALZADO_* y FC_PLANTA_*, y los datos de cada hueco con el contrato fotocadex planta/1 (XDATA con APPID FOTOCADEX), con su documento, sus ejemplos reproducibles y su validador.
SOLO: sin los otros programas, entregas un alzado útil por sí mismo, con la escala, las medidas de partida y el error declarados.
LO QUE NO HACES: no creas ni modificas el modelo BIM (cuando un hueco entra en el modelo, su dueño es ARQBIM-CTEX); no calculas el CTE; no mides partidas ni asignas criterios de medición (MEDICIONES-CTEX mide sobre tu alzado); no redactas documentos del proyecto; no inventas una medida que la foto no permite obtener: queda null con su motivo; no usas fotografías de terceros ni datos personales en el repositorio.
```

## 9. Cómo aplicarlo, si el propietario lo aprueba

1. **Decisiones de §6:** el propietario decide las tres transiciones, o las deja abiertas.
2. **Proyectos de claude.ai:** se pegan los bloques de §8 en las instrucciones del Proyecto de cada programa.
3. **Repositorios:** cada programa añade su bloque como `AGENTS.md` en su raíz, cada uno en su propio repositorio y desde su propia sesión. Este plan va en `docs/COORDINACION_ECOSISTEMA.md` en todos, idéntico.
4. **CI:** cada lector añade a su CI la prueba de lectura de los ejemplos de los contratos que consume.
5. **Revisión:** en la próxima auditoría de cada programa, el auditor comprueba estas reglas en el código.

## 10. Cuándo aplicarlo

Claude avisará al propietario cuando se cumplan estas tres condiciones:
1. **Contratos con fecha:** la v1.49.74 de ARQBIM-CTEX está integrada. Con ella existen el JSON Schema del `.arqexp` y los códigos `ARQ_Partidas` en el IFC, que los bloques ya citan como vigentes.
2. **Las tres decisiones de §6,** tomadas o dejadas abiertas de forma expresa.
3. **Antes de las auditorías:** los bloques se insertan **antes** de enviar los prompts de auditoría a MEMORIAS-CTEX y MEDICIONES-CTEX, para que los auditores comprueben estas reglas en el código de los tres.

Si el propietario quiere enviar antes los prompts de auditoría, se puede: el plan se aplicaría después, y la auditoría quedaría como punto de partida.

