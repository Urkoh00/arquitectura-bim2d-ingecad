# Manual de Arquitectura para IngeCAD — versión 1.49.22-dev

Versión 1.49.22-dev · 14-12-2026

> Manual generado desde las fuentes de esta entrega.

## Alzados interiores y gestor de vistas (v1.49.22)

1. Ejecute `ALZADOSRECINTO` y designe el contorno o el rótulo de la estancia.
2. En el croquis numerado, marque los lados que desea representar. La lista
   muestra su longitud real por la cara interior. Una estancia en L conserva
   sus seis lados: no se sustituye por una caja ni por cuatro orientaciones.
3. Indique la distancia del observador a la pared y la separación entre dibujos
   (mínimo 2 m para dejar sitio a rótulos). Pulse Aceptar y coloque la serie.

La previsualización acompaña al cursor sin recalcular el edificio en cada
movimiento. La creación completa ocupa un único Deshacer. Cancelar el cuadro
o cancelar antes de colocar no escribe vistas ni cambia el modelo.
`-ALZADOSRECINTO` pide números de tramo separados por `;`, distancia, separación
e inserción. Intro conserva la selección propuesta de caras disponibles.
No abre cuadros ni selectores de archivo.

Las dimensiones salen del contorno real del recinto, limitado por caras
interiores de muros y particiones. La altura y el perfil superior se recortan
con su volumen real: un techo inclinado no se sustituye por su altura máxima.
La línea del límite de aire referencia al recinto, no es otro muro.
Las puertas y ventanas del paramento conservan sus fuentes originales.

Los lados de muro guardan recinto, identidad del muro, lado y tramo. Actualizar
recalcula su misma cara interior; un cambio de espesor no deja la cámara sobre
el eje antiguo. Los bordes libres, de pilar o compartidos conservan extremos explícitos:
si cambian, se pide redefinir la vista. Tampoco se reasigna una vista si cambia
la topología, desaparece su recinto o hay identidades duplicadas.
La elección de planta no sigue la planta activa después de crear la vista.

El alzado vinculado ofrece un agarre de distancia. Su ficha y su paleta
comparten esa edición. Pasar expresamente a «Por línea» elimina el vínculo y
permite cambiar los extremos y la mirada. No arrastre la guía vinculada con
MOVE: el plugin la conserva y explica cómo desvincularla.

Las caras curvas se señalan no disponibles para esta serie; use `ALZADOARQ`
por línea para una proyección ordinaria. No se genera un desarrollo curvo
supuesto. Un recinto manual sin paredes no inventa materia para llenar el alzado.

![Elección de lados sobre las caras interiores de un recinto sintético.](figuras/v14922/eleccion_tramos.png)

`VISTASARQ` reúne secciones, alzados, interiores y perspectivas. Filtre por
nombre, tipo, recinto o estado. Seleccione una fila y use:

- **Seleccionar dibujo** o **Seleccionar guía**: cierra el gestor y selecciona
  el grupo correspondiente en el CAD. Utilice el zoom habitual para encuadrarlo.
- **Editar vista**: abre su ficha existente; en perspectiva abre la cámara.
- **Actualizar**: regenera esa vista desde el modelo en un Deshacer.
- **Eliminar vista**: retira su dibujo y guía, conserva notas independientes
  y permite Deshacer/Rehacer. Pide confirmación en el cuadro.

Una capa bloqueada o una identidad duplicada rechazan los cambios. La vista
no se elige automáticamente al abrir el gestor. `-VISTASARQ` lista las vistas,
pide su número y la acción Actualizar, Eliminar, Dibujo o Guia; Intro cancela.
En la variante textual, escribir Eliminar es la acción expresa de borrado.

![Gestor de vistas con la serie interior del modelo sintético.](figuras/v14922/gestor_vistas.png)

## Editar el modelo desde un alzado o sección (v1.49.21)

Doble clic sobre una pieza del alzado o sección abre la ficha de su elemento
original. `PROPIEDADESARQ` hace lo mismo; `-PROPIEDADESARQ` usa sus preguntas
textuales sin diálogos. Las guías y títulos siguen abriendo la ficha de la
vista. En perspectiva, el doble clic sigue editando la cámara.

La ficha muestra los datos del elemento, no medidas tomadas de la proyección.
Una puerta conserva su ancho de hoja, cerco, manillas, mano y sentido respecto
al eje del muro, aunque la mire desde el lado contrario. Cambiar una propiedad
regenera el mismo alzado o sección en un solo Deshacer, conservando identidad,
inserción y notas independientes. Las demás vistas se señalan desactualizadas
si les afecta el cambio. Si falla la regeneración, se revierte también la fuente.

Para editar desde la paleta, seleccione una representación concreta del elemento.
La selección habitual de un grupo completo mantiene las propiedades de la vista.
Si una línea unificada corresponde a varios elementos, doble clic permite elegir
su propietario; el cuadro y la variante textual muestran nombres, plantas,
coordenadas y sus identificadores. No se escoge automáticamente el primer muro.
Cancelar la elección no cambia el dibujo. En texto, pulse Intro para cancelar.

Actualice una vista desactualizada antes de editar el modelo desde ella. Las
fuentes ausentes o duplicadas y las capas bloqueadas rechazan la operación con
un aviso. Si la fuente ha cambiado mientras estaba abierta su ficha, vuelva a
abrirla; no se sobrescriben datos más recientes con una ficha antigua.

Los dibujos generados son representaciones derivadas. Sus piezas no ofrecen
agarres para deformarlas como líneas sueltas: un desplazamiento 2D no determina
por sí solo un cambio 3D. Use la ficha o la sección Arquitectura de la paleta.
Los campos geométricos nativos del CAD editan el trazo, no el modelo; Actualizar
reconstruye los detalles generados. Las notas independientes se conservan.

Los recintos siguen midiéndose por las caras interiores de muros y particiones.
Cambiar el espesor de un muro desde el alzado usa el mismo cálculo de planta,
superficie útil y volumen; no mide una anchura aparente de la imagen.

Las familias que se editan por texto conservan sus campos y validadores.
Las escaleras comparten los campos de su orden. Para las opciones específicas
de cubiertas se mantiene `-CUBEDIT`; no se convierte un punto del alzado en una
coordenada de planta por suposición. Las piezas sin fuente editable declarada
se presentan con aviso y no se reasignan por el parecido de sus nombres.

![Ficha de la puerta original abierta desde un alzado. Modelo sintético propio.](figuras/v14921/ficha_de_puerta.png)

![Edición del elemento desde la paleta del alzado.](figuras/v14921/paleta_desde_alzado.png)

## Editar y recorrer una cámara existente (v1.49.20)

Doble clic sobre una perspectiva o su guía abre «Editar cámara». Cambie nombre,
planta, observador XY, objetivo XY, alturas sobre el suelo, campo visual,
ancho/alto del dibujo, recorte cercano y alcance. Acepta medidas como «175 cm»;
el ángulo admite grados. Cambiar la planta conserva las alturas relativas a
ese suelo. No reasigna la cámara al activar otra planta.

La previsualización permite entrar visualmente en el edificio y cambiar el
punto de vista. Pulse dentro de ella para darle el foco:

- W/S o la rueda: avanzar y retroceder según el paso indicado, en metros.
- A/D: desplazarse lateralmente, manteniendo la orientación.
- Flechas izquierda/derecha: girar la mirada; arriba/abajo: elevar/bajar el objetivo.
- Arrastre con el botón izquierdo: orientar la mirada.
- «Restablecer cámara inicial»: descartar el recorrido provisional de la ficha.

La vista previa muestra aristas para navegar con rapidez, incluidas las que
quedan detrás. El dibujo definitivo conserva la eliminación de líneas ocultas.
No se reconstruye el contrato durante el recorrido: usa las caras físicas leídas
al abrir. No hay texturas, iluminación fotorrealista ni colisiones de navegación.
El observador puede atravesar un muro; sitúelo en un espacio libre para la vista.

«Aplicar» guarda la nueva cámara y regenera la misma perspectiva en un solo
Deshacer. «Cancelar» conserva lo guardado. Se mantienen identificador,
inserción y notas independientes. El recorrido no mueve muebles ni cambia
muros, niveles, superficies o datos del modelo.

En planta, seleccione la guía de cámara: tres agarres permiten mover el
observador, cambiar el objetivo o trasladar ambos. La guía auxiliar no se
imprime y se mueve por separado del dibujo colocado. La paleta ofrece nombre,
planta, alturas, campo visual y alcance; el doble clic abre la edición completa.
Las referencias ausentes, medidas no finitas y cámaras degeneradas se rechazan
con mensaje. Las posiciones del observador y objetivo deben ser distintas en XY.

![Cámara y recorrido provisional. Modelo sintético propio.](figuras/v14920/recorrido_camara.png)

![Observador situado dentro de la vivienda sintética.](figuras/v14920/recorrido_interior.png)

## Guías editables de secciones y alzados (v1.49.19)

Al crear una vista por línea, se previsualizan su mirada y la profundidad
finita antes de colocarla. Con «Todo» no se dibuja un límite trasero ficticio.
La proyección previa se calcula al confirmar el lado, sin reconstruir el modelo
con cada movimiento del ratón.

Seleccione la línea auxiliar en planta para mostrar cinco agarres:

- Inicio y fin: cambian el ancho y la orientación de la vista.
- Centro: traslada la línea manteniendo el dibujo colocado en su sitio.
- Mirada: arrastre al otro lado de la línea para invertir la observación.
- Profundidad: arrastre su límite; se mide perpendicularmente a la línea.

Doble clic abre la ficha de esa vista. Puede cambiar nombre, extremos, mirada
y profundidad («Todo» o una medida positiva); «Invertir mirada» evita volver
a crearla. La paleta ofrece nombre, mirada y profundidad. `-PROPIEDADESARQ`
ofrece la misma edición por texto sin abrir cuadros. Ninguna de estas acciones
cambia el modelo físico; una edición se deshace y rehace en un solo paso.

La guía y las marcas de planta forman un grupo distinto al dibujo generado.
Mover el dibujo cambia dónde se coloca; mover la guía libre cambia desde dónde
se obtiene. Se admiten desplazamientos, giros, espejos y escalas uniformes de
la guía libre. Las escalas desiguales se rechazan con aviso. Las notas y líneas
independientes se conservan al regenerar. No edite manualmente los detalles
proyectados: se sustituyen al actualizar.

Los alzados por cara mantienen su muro, cara y planta. Sus agarres permiten
invertir la cara y variar la distancia del observador. Para liberar sus extremos,
elija expresamente «Por línea» en la ficha; conserva el recorte vertical resuelto.
Una transformación nativa que desplazaría una guía vinculada se rechaza con aviso.
Las capas bloqueadas impiden la edición.
Para eliminar una vista, seleccione su dibujo generado y borre ese grupo.
Borrar solo su guía se rechaza con aviso; para ocultarla, apague su capa.

`ARQ-VISTA-GUIAS` contiene ayudas de selección y recorte y **no se imprime**.
Las flechas y rótulos de `ARQ-VISTA-MARCAS` sí se imprimen y se escalan según
la escala de documentación. No confunda estas ayudas con un borde físico.

![Guía seleccionada, agarres y paleta en IngeCAD. Modelo sintético propio.](figuras/v14919/guia_y_paleta.png)

La edición de cámaras se añade en la v1.49.20. La edición del modelo desde
un alzado se añade en la v1.49.21.

## Tres modos y escaleras con ficha (v1.49.18)

La primera publicación se aplaza: esta versión sigue siendo de desarrollo.
En **Opciones generales y parámetros iniciales → General → Modo de funcionamiento**
se ofrecen **2D**, **2D+BIM** y **2D+BIM+Normativa**. El modo predeterminado es 2D.
La elección es una preferencia de la aplicación y se aplica al **reiniciar IngeCAD**,
porque los menús se registran al cargar el plugin. Cancelar no la guarda.
Cambiar solo el modo no escribe el dibujo ni añade entradas a Deshacer.
Los tres modos conservan el mismo modelo: bajar de modo no borra información BIM
ni datos normativos. ARQ_PERFIL sigue disponible para las pruebas de desarrollo.

**ESCALERAARQ** abre una ficha para escaleras rectas, en L o en U: anchura,
desnivel, contrahuellas, huella, meseta, ojo, espesor, giro y nombre; muestra
su planta y la contrahuella resultante. Después se designan arranque y dirección.
El aspa roja señala el arranque en la vista previa.
El descuento normativo de escaleras en las superficies útiles sigue siendo manual;
la nueva ficha no modifica ese criterio ni recalcula una deducción no implementada. El doble clic o PROPIEDADESARQ
edita la escalera existente, con su identidad y un solo Deshacer/Rehacer.
Use la ficha para cambiar sus medidas: ESCALA de CAD no cambia automáticamente
la geometría paramétrica de sus peldaños. Un marco inclinado se rechaza al editar.
**-ESCALERAARQ** trabaja por texto y no abre diálogos, tampoco en sus opciones.
Las comprobaciones parciales del DB-SUA se ofrecen en el modo con Normativa;
no certifican el cumplimiento completo de una escalera ni de un edificio.

Con **IngeTrazo 0.6.5.1**, los muebles y equipos con clase concreta admitida
viajan con esa clase (por ejemplo IfcFurniture, IfcSanitaryTerminal e
IfcElectricAppliance), conservando geometría, planta e identidad. Una clase
abstracta permanece como proxy y conserva su declaración para revisión.
El USDZ vuelve a admitir jerarquías con elementos ocultos: el escritor oficial
los omite. La extensión no aplana ni altera el modelo y conserva el archivo
anterior si falla la escritura.

Verificación histórica de la base v1.49.18: **4.896 pruebas correctas, 6 omitidas y ningún fallo**.
Véanse el alcance y las reservas de auditoría en `docs/AUDITORIA_v1.49.18.md`
y la preparación de la futura integración normativa en `docs/INTEGRACION_NORMATIVA.md`.

## Integración revisada (v1.49.17)

Se han contrastado las sumas, el dosier, los dos ZIP y el parche aportados.
Esta versión integra las tres correcciones de v1.49.16 y añade pruebas independientes
que reproducen sus fallos en v1.49.15. Los resultados propios, los anfitriones
utilizados y las limitaciones se recogen en `docs/REVISION_v1.49.17.md`.
Verificación propia: **4.875 pruebas correctas, 6 omitidas y ningún fallo**,
con los anfitriones actuales indicados en la revisión.
La adaptación funcional a las nuevas prestaciones de IngeTrazo se decidirá después
de esta entrega.

## Correcciones de la auditoría con el anfitrión real (v1.49.16)

- **Deshacer `COTAMUROS`** ya no falla en un dibujo con muros: la comprobación de estilos de cota en uso solo consulta las entidades que admiten ese atributo.
- **Elementos con un nivel que no está en el catálogo** (por ejemplo, traídos de otro dibujo) se crean sin abortar la operación cuando las capas se gestionan por nivel.
- **Cubiertas planas:** el espesor y el vuelo de la cubierta plana quedan clasificados como longitudes, de modo que una exportación escalada desde milímetros los convierte como el resto de magnitudes.
- El informe recibido de v1.49.16 declara una batería con IngeCAD 0.8.0 e IngeTrazo 0.6.4.2: 4.866 correctas, 9 omitidas y 0 fallos. Este es el resultado comunicado por su autor; los resultados propios de v1.49.17 figuran en la revisión de esta entrega. Se han actualizado las pruebas que seguían describiendo comportamientos anteriores.

## Forjados del IVE contrastados con HULC (v1.49.15)

- `CATALOGOEC tipo FJ…` convierte un forjado del catálogo del IVE en una **tipología de forjado** del dibujo; `CATALOGOEC forjados` los lleva todos (un solo Deshacer) y `CATALOGOEC forjados biblioteca`, a la biblioteca de tipologías del usuario.
- Cada capa lleva el **material de la biblioteca del Ministerio (HULC)**, que prevalece: por nombre, por notación o por una equivalencia escrita con su motivo. Los cantos que HULC no tiene (270 mm) se interpolan; los materiales que faltan se añaden a la biblioteca térmica del usuario.
- `CATALOGOEC ver` da la U del forjado en las tres condiciones del IVE frente a la declarada.
- `BIBLIOTECAHE complementar LibreriaMatCALENERGT.bdc` añade los materiales genéricos de CALENER-GT que falten (p. ej. la lana mineral de impacto 0,032).

## Utilidades: hoja a escala y solar (v1.49.14)

- El submenú «Parcela y terreno» pasa a llamarse **Utilidades** y suma dos órdenes traducidas de rutinas LISP de uso habitual en urbanismo y en levantamientos:
- **FORMATO** (alias `FP`) dibuja una **hoja DIN** (A4 a A0, o de medidas libres) **a escala** en el plano, con el recuadro de márgenes y un rótulo; sirve para encuadrar o recortar planos topográficos y catastrales.
- **SOLAR** (alias `SL`) levanta plantas y solares por **triangulación con cinta métrica**: dos distancias desde los extremos de un lado conocido dan el nuevo vértice; rotula medidas y superficies, avisa de los triángulos poco fiables y comprueba medidas de control.
- La fase de reforma llega al IFC (`Status`) también en ventanas, forjados y escaleras.

## Menús, niveles, mobiliario, parcela y terreno (v1.49.13)

- **Menú.** Todo lo de forjados y cubiertas está en el desplegable **Forjados y cubiertas**. **CARPINTERIA** es la única orden de carpintería, en el desplegable **Carpinterías y armarios**: puerta, ventana, hueco o armario se eligen en su ficha (el tipo *Armario*, o la opción `AR`, abre ARMARIOBIM). PUERTAARQ, VENTANAARQ y HUECOARQ eran la misma CARPINTERIA con el tipo ya elegido; dejan el menú y la barra, pero se pueden seguir escribiendo.
- **NIVELES.** Sin un forjado real seleccionado, el campo de espesor fija el **espesor genérico del forjado** de la planta: la figura acota con él y FORJADO lo propone en esa planta.
- **Biblioteca.** Plantas corregidas de camas, cama con arcón, litera, cuna, sillón, sofás, silla, mesas, banco, consola, escritorio, tocador con espejo y puf.
- **VERTPOLY** es la herramienta de **parcelario**, con ficha: vértices editables, cuadro de coordenadas, validación gráfica frente a la parcela catastral y las colindantes, e importación y exportación del GML de Catastro.
- **CURVAS3D** tiene ficha: cotas de las curvas y **perspectiva del terreno** dibujada en 2D junto al plano, como un alzado.

## Fases de reforma (v1.49.12)

- **FASEARQ** marca la selección como **Existente**, **A demoler** o **Nuevo** (o le quita la fase). Lo que se demuele se dibuja en amarillo y a trazos (capa `ARQ-FASE-DEMOLER`) y lo nuevo en rojo (`ARQ-FASE-NUEVO`); lo existente sigue en su capa. Una puerta o ventana sin fase propia sigue la de su muro.
- **VISTAFASESARQ** cambia la vista: **Comparativa** (todo), **Estado actual** (oculta lo nuevo) o **Estado reformado** (oculta lo que se demuele).
- La fase se exporta a IngeTrazo e IFC como el **Status** del juego de propiedades común (EXISTING, DEMOLISH, NEW). ARQVALIDAR no da como interferencia lo que se demuele con lo nuevo que ocupa su sitio.

## Interferencias y validación del IFC (v1.49.11)

- **ARQVALIDAR** avisa de las **interferencias**: pilares que invaden puertas, ventanas o huecos, muebles dentro de muros o sobre escaleras, y escaleras o huecos que atraviesan un forjado. Con `ARQVALIDAR N` se seleccionan los dos elementos.
- **Validación del IFC**: `scripts/validar_ifc.py` comprueba con IfcOpenShell el IFC que sale de IngeTrazo: esquema, plantas, geometría, volúmenes y que estén todos los elementos del modelo.

## Escaleras BIM (v1.49.10)

- **ESCALERAARQ** dibuja una escalera BIM **recta**, **en L** o **en U**:
  se indica el arranque (centro del primer peldaño) y la dirección de
  subida. Antes del primer punto, las opciones `Tipo`, `Anchura`,
  `Desnivel`, `Peldaños`, `Huella`, `Uso` y `Giro` la ajustan.
- Al insertarla se comprueba el **DB-SUA 1, 4** (huella, contrahuella,
  2C + H, tramos, anchura y meseta) y **CUMPLIMIENTOCTE** la incluye en la
  fila «SUA 1 · Escaleras».
- Se exporta a IngeTrazo e IFC como **IfcStair**.

## Informe del CTE y planos antiguos (v1.49.09)

- **Informe de justificación del CTE**: en el panel **CUMPLIMIENTOCTE**, el
  botón **Exportar informe…** guarda la justificación en **HTML** (se
  imprime a PDF desde el navegador y se abre en Word o LibreOffice) o en
  **CSV** (una línea por elemento, para la hoja de cálculo). En
  `-CUMPLIMIENTOCTE`, la opción `Informe` pide la ruta; Intro la guarda junto
  al dibujo como `<dibujo>_justificacion_CTE.html`.
- **LINEASAMURO con dibujos antiguos**: lee la polilínea «pesada»
  (POLYLINE) de los dibujos R12 y anteriores, la que usan los planos de los
  años ochenta y noventa: tramos rectos, arcos y pilares de contorno
  cerrado. Si el plano está en centímetros o milímetros, el aviso lo dice y
  da el factor de `ESCALA`.
- **CAMARA y SUPERFICIE** se han retirado. La superficie útil de los
  recintos la da **SUPERFICIES**.

## Capas de nivel legibles y carpetas renombradas (v1.49.08)

- **Capas de nivel con código legible**: las capas de cada nivel se llaman
  ahora `ARQ-MUROS@P00`, `ARQ-CARPINTERIA@P01`… P00 es el nivel de
  referencia (el más próximo a la cota 0); P01, P02… los superiores y S01,
  S02… los inferiores. El código se asigna una vez y no cambia al renombrar
  el nivel ni al mover su cota.
- **Dibujos con capas antiguas** (`ARQ-MUROS@e4896f870abf`): se renombran
  solas, conservando color, tipo de línea y estado, al primer cambio del
  modelo o al aceptar `NIVELES`. Un `Deshacer` las devuelve como estaban.
- **Carpetas de fuentes renombradas**: `arquitectura_ingecad` (IngeCAD) y
  `arquitectura_ingetrazo` (IngeTrazo), como las del ZIP instalable. Al
  actualizar, retire las carpetas antiguas `arquitectura` e `ingetrazo_ext`
  de las carpetas de plugins si las tuviera, para no cargar el complemento
  dos veces.

## Cubiertas grandes y órdenes retiradas (v1.49.07)

- **Cubiertas con estructura**: una cubierta con correas, pares y limas ya no
  se rechaza por «datos demasiado grandes». La parte de sus datos que no cabe
  en el XDATA de la polilínea se guarda en un registro de la propia entidad
  (diccionario de extensión), que viaja con ella al guardar, copiar y deshacer.
- **ARQMIGRAR** se ha retirado. Los muros de versiones muy antiguas se siguen
  leyendo; si ARQVALIDAR los señala, redibújelos con MURO.
- **PUERTA, VENTANA, ESCALERA y TRAMA** (legado sin datos BIM) se han retirado.
  Use **PUERTAARQ**, **VENTANAARQ** o **CARPINTERIA** para las carpinterías y
  el HATCH de IngeCAD para las tramas. La escalera BIM llegará como objeto
  propio.

## Correcciones con IngeCAD real (v1.49.06)

Esta versión se ha probado con las fuentes de IngeCAD 0.8.0 e IngeTrazo:

- **TIPOLOGIAS**: *Desde* y *Asignar* usan los objetos ya seleccionados; si no
  hay ninguno, piden «designe» y continúan al designar.
- **CUMPLIMIENTOCTE**: el doble clic en una fila de detalle (o su número en
  `-CUMPLIMIENTOCTE`) vuelve a seleccionar y encuadrar los elementos.
- **ARQVALIDAR**: «cara exterior indeterminada» solo aparece en muros con capas
  que colocar (véase *Cara exterior*).

## Panel de cumplimiento del CTE (v1.49.05)

**CUMPLIMIENTOCTE** (menú *Cumplimiento CTE*, perfil Térmico) reúne en una
ventana todas las comprobaciones del CTE que hace el plugin, con una fila por
exigencia:

- **Semáforo**: rojo, incumple; ámbar, falta un dato o hay que revisarlo;
  verde, cumple; gris, no aplica o el plugin todavía no lo comprueba.
- **Valor y límite**: el caso más desfavorable (por ejemplo, la U más alta
  frente a su Ulim) y el número de elementos revisados.
- **Apartado** del CTE y, al pasar el ratón, el **alcance** de la
  comprobación (qué incluye y qué no).

Filas: datos de partida; HE 1 (transmitancia de muros, cubiertas y huecos,
permeabilidad al aire, factor solar por hueco como ayuda, condensaciones, K y
qsol,jul); SUA 1 (altura de barreras de protección); HS 5 (pluviales de
cubierta); y, en gris, DB-SI, HS 3 y SUA 9, que aún no se comprueban.

Cada fila se despliega con los elementos que fallan o a los que les falta un
dato. Un **doble clic** en uno lo selecciona y lo encuadra en el dibujo. La
ventana no bloquea el dibujo: corrija el elemento y pulse **Actualizar**.

El estado global es el peor de las exigencias (la fila de ayuda no cuenta).
Las filas grises no se dan por cumplidas: el panel ayuda a revisar, no
certifica el proyecto.

**-CUMPLIMIENTOCTE** escribe lo mismo en la línea de órdenes y numera los
elementos; escriba el número para ir a uno, o `Actualizar`.

**Informe de justificación (desde la 1.49.09).** **Exportar informe…** guarda
lo que muestra el panel como documento para la memoria del proyecto:

- **HTML**: cabecera con el dibujo, el emplazamiento, la zona climática, los
  usos, la fecha y la versión del plugin; el estado global; una tabla por
  documento del CTE (CTE, DB-HE, DB-HS, DB-SUA) con apartado, estado,
  valor, límite, alcance y los elementos de cada fila; y aparte las
  exigencias que el plugin no comprueba, que deben justificarse por otros
  medios. Se imprime a PDF desde el navegador y se abre en Word o
  LibreOffice para completarlo.
- **CSV** con punto y coma: una línea por elemento, para filtrar en la hoja
  de cálculo.

El informe transcribe las comprobaciones del plugin y lo dice: no certifica
el proyecto. En `-CUMPLIMIENTOCTE`, la opción `Informe` pide la ruta (.html o
.csv); una ruta sin carpeta se guarda junto al dibujo.

## Tipologías de elementos constructivos (v1.49.04)

**TIPOLOGIAS** (menú *Tipologías de muros, huecos, pilares, forjados y
cubiertas*) permite definir, antes de empezar a dibujar, los elementos
constructivos que se van a usar en el proyecto, y reutilizarlos en el
siguiente:

- **Muros**: categoría y capas desde la cara exterior (los mismos tipos que
  TIPOSMURO).
- **Puertas y ventanas**: clase, medidas, marco, vidrio y Uh.
- **Pilares**: sección, medidas, material, recubrimiento y aislamiento.
- **Forjados y soleras**: clase y capas de arriba abajo, o espesor y material.
- **Cubiertas**: capas (estratos) o espesor y material.

La ficha muestra, por familia, cada tipología con su resumen, cuántos elementos
la usan y cuántos se han retocado a mano. Botones: *Nueva*, *Editar*,
*Duplicar*, *Eliminar*, *Desde la selección* (copia un elemento seleccionado y
lo vincula), *Asignar a la selección*, *Importar de mi biblioteca* y *Exportar
a mi biblioteca*.

Al aceptar, si se ha cambiado una tipología, sus elementos se actualizan en un
solo Deshacer. Los elementos retocados a mano se respetan, salvo que se marque
*Incluir los elementos retocados a mano*. Un forjado conserva la cota de su
cara superior. Eliminar una tipología no cambia sus elementos: conservan sus
valores y el informe los cuenta como «con tipología borrada».

La biblioteca de usuario es un fichero `tipologias.json` en la carpeta de
configuración de IngeCAD (o el que indique la variable
`ARQ_BIBLIOTECA_TIPOLOGIAS`). *Exportar* guarda en ella las tipologías del
dibujo (sustituye las del mismo nombre); *Importar* trae las que faltan en el
dibujo y conserva las que ya existen.

**-TIPOLOGIAS** ofrece lo mismo por línea de órdenes: `Lista`, `Nueva`,
`Editar`, `Borrar`, `Desde` y `Asignar` (sobre la selección previa),
`Actualizar`, `Importar` y `Exportar`. Las capas se escriben como
`0,115 Ladrillo; 6 cm XPS`.

## K y qsol,jul del edificio, con puentes térmicos (v1.49.03)

**HEGLOBAL** (menú *K y qsol,jul del edificio*) comprueba la envolvente térmica
del edificio completo, no elemento a elemento:

- **K**, coeficiente global de transmisión de calor: Σ A·U más Σ ψ·L, dividido
  entre el área de intercambio. Se compara con el **Klim** de la tabla 3.1.1.b
  (residencial privado) o 3.1.1.c (otros usos), interpolado según la
  compacidad **V/A**.
- **qsol,jul**, control solar: ganancias de julio de los huecos con la
  protección móvil activada, entre la superficie útil. Se compara con 2,00
  (residencial privado) o 4,00 kWh/m²·mes (otros usos).

La envolvente se mide por la **cara interior de los recintos interiores**:
cada tramo de contorno que no da a otro recinto interior es envolvente. Las
medianeras no cuentan (btr = 0); los muros de sótano dan al terreno. El suelo
del nivel más bajo está en contacto con el terreno; un suelo sin recinto
debajo, con el aire; un techo sin recinto encima es cubierta.

Las U salen de las capas de muros y cubiertas (biblioteca térmica) y de la Uh
declarada de cada hueco. Los suelos, y la cubierta si no hay una cubierta con
capas sobre el recinto, se declaran en `Datos`.

Los **puentes térmicos** se miden en el modelo (jambas, dinteles o
capialzados, alféizares, pilares en fachada, esquinas, frentes de forjado,
encuentro con la cubierta y con el suelo) y toman el **Ψi** del atlas del
DA DB-HE/3, interpolado según la U del muro y la del marco, cubierta, suelo o
espesor del forjado. En `Datos` se elige el **grupo** de cada familia (con o
sin continuidad del aislamiento…). Mientras no se elija, se supone el más
desfavorable y el informe lo indica.

El informe escribe K, Klim, qsol,jul, su límite, V/A, áreas, la suma por
familia de encuentros y la lista de datos que faltan; un dato ausente deja la
comprobación *PENDIENTE*, nunca la da por cumplida. No incluye umbrales de
puertas ni puentes puntuales, y no certifica el proyecto.

## Datos de partida y cara exterior de los muros (v1.49.02)

**PROYECTOARQ** (menú *Datos de partida del proyecto*) reúne en una ficha lo que
el resto de comprobaciones del Código Técnico da por supuesto:

- **Emplazamiento**: provincia, municipio y altitud en metros. La zona climática
  de invierno y la severidad de verano salen de la tabla B.1 del Anejo B del
  DB-HE y se muestran al momento. Si la comunidad autónoma publica una zona
  distinta para el municipio, marque *Zona fijada a mano* y elíjala; el proyecto
  recuerda que la zona es manual.
- **Norte** del dibujo y **usos** del edificio para el certificado energético,
  el DB-HE y el DB-SI.

Al aceptar, la línea de órdenes resume el emplazamiento, la zona y su origen, y
lista lo que falta: zona sin fijar, emplazamiento sin indicar, norte y usos sin
revisar, y el número de muros con cara exterior sin resolver. `-PROYECTOARQ`
pregunta lo mismo por texto. Si después se cambia la zona en PARAMETROSARQ,
ZONACTE o VERANOCTE, deja de constar como «de la tabla».

La **cara exterior** de cada muro de envolvente (fachada, medianera, sótano o
con capas exterior-interior) decide dónde van sus capas y su orientación en el
DB-HE. Se resuelve así:

1. la fijada en la ficha del muro (*Cara exterior*);
2. la que da al exterior del contorno del edificio;
3. si el muro no toca el contorno, la que no da a un recinto, cuando la otra sí.

Si nada de eso la decide, **ARQVALIDAR** avisa «cara exterior indeterminada» con
el motivo (las dos caras al exterior, las dos a recintos —quizá es una
partición—, ningún lado reconocible o una cara distinta según la planta) y no se
colocan capas en ese muro. El aviso solo sale en los muros con capas que
colocar; **CARAEXTERIOR** y **PROYECTOARQ** siguen contando todos los muros de
envolvente sin resolver, tengan capas o no.

**CARAEXTERIOR** lista los muros sin resolver. Designe un muro y pulse en su lado
exterior para fijarla; `Auto` la devuelve a automática; `Lista` repite la lista;
`Fijar` convierte en fijadas todas las caras resueltas automáticamente, con un
solo Deshacer, para que no cambien si se modifica el contorno.

## Muros paralelos, ventanas, forjados y cubiertas (v1.49.01)

**MUROPARALELO** abre la ficha **Muros paralelos** antes de designar la línea
base. En ella se elige el tipo de muro del catálogo (o *Genérico* con su
espesor), la **distancia** a la línea base, el **número de muros**, la altura y
la cota base. Con varios muros, cada uno queda a la distancia indicada de la cara
del anterior; la ficha muestra el ancho total de la franja. Después se designa
la línea base (cara, eje, línea o arco), el lado y el lado del espesor. Por
texto, `Número` fija cuántos muros se crean y `Ficha` vuelve a abrir la ficha.
Sobre una base curva se crea un solo muro por designación.

Las **ventanas** nuevas se dibujan **cerradas**, con la **manilla hacia el
interior del recinto**, es decir, en la cara hacia la que abre la hoja. Si el
muro tiene fijada su *Cara exterior* (izquierda o derecha), la ventana abre
siempre hacia el interior, sin importar el lado en que se pulse. Al abrirla
(ángulo mayor que 0), la hoja se dibuja en planta con su **espesor**, como en
las puertas.

**PARAMETROSARQ** incluye dos pestañas nuevas, también disponibles en
`-PARAMETROSARQ`:

- **Forjados**: espesor, cara superior sobre el nivel, clase (forjado, solera o
  cubierta plana), nombre y material. FORJADO abre su ficha con estos valores.
- **Cubiertas**: tipo por defecto (**inclinada** o **plana**), cota de los aleros
  sobre el nivel, nombre y material. Para la inclinada, pendiente (tanto por
  uno: 0,50 = 50 %), vuelo y espesor; para la plana, espesor y vuelo.
  CUBIERTAARQ crea la cubierta con estos valores, y después se ajusta en su ficha.

Todas las medidas de cubiertas, forjados y muros están en **metros**. Si el
dibujo usa otra unidad, las órdenes de cubierta, pluviales y estructura se
detienen y lo explican. El doble clic sobre un forjado o una cubierta abre su
ficha propia, como en los muros.

Los **alzados** (ALZADOARQ) dibujan las aristas verticales en las esquinas
exteriores e interiores y en los escalonamientos de fachada. En las tarjetas
de MEMORIACARP, la altura de la manilla es la del eje de giro, la misma que en
la memoria.

## Muebles ajustados a paredes y herrajes (v1.48.90)

En **BLOQUE**, elija la pieza en la biblioteca y seleccione **Ajustar trasera a una
cara de pared**. Acepte la ficha, señale una cara longitudinal visible y después
el punto de colocación. La trasera se apoya en esa cara, no en el eje del muro;
el frontal queda hacia el espacio designado. Puede indicar una separación en
metros, por ejemplo 0,02 m para un rodapié. El aspa roja sigue señalando la esquina
de inserción elegida en el suelo local del objeto.

En **-BLOQUE**, el mismo recorrido se hace con `Cara`, el clic en la cara y el
punto. `Separacion 2cm` establece el margen. `Libre` recupera el giro manual;
`Cara` permite elegir otra pared. `Repetir` mantiene la ayuda entre inserciones:
cada pieza tiene identidad propia y su propio Deshacer. Se conservan la planta
y la altura de montaje. La ayuda no crea una unión permanente con el muro.

La previsualización desaparece si la pieza no cabe en el tramo libre entre un
hueco y un encuentro o si invade otra pared o pilar a su altura; al confirmar se
explica el motivo y no se cambia el dibujo. No se recorta ni desplaza la pieza.
El ajuste admite caras rectas de propietario único; en paredes curvas, testas,
ejes y encuentros compartidos use colocación libre. Una capa de referencia
bloqueada se puede consultar, mientras la capa de destino debe ser editable.
Si cambia el dibujo, vuelva a designar la cara. La comprobación de otras paredes
es conservadora: no aprovecha sus vanos como espacio para meter un mueble.
No se certifican distancias de uso ni accesibilidad.

Las **manillas** mantienen su L de **5 cm y 12 cm**. Las de puerta apuntan hacia
el interior de la hoja, perpendiculares a su canto libre; las dos caras son
simétricas. Las ventanas nuevas se representan **cerradas (0°)**. La palanca queda
vertical en 3D y alzado; en planta se ve su proyección, sin dibujar un brazo de
12 cm que no existe en ese plano. Al abrir la ventana, la palanca queda como la
de puerta y su símbolo gira con la hoja. El ángulo se edita en ficha y variante
textual. El sólido de referencia de la carpintería conserva la hoja cerrada para
medirla; el ángulo indica su apertura en planta y la posición del herraje.

Los armarios y sus maleteros llevan **tiradores de barra con dos apoyos**, no
manillas: verticales en el frente inferior y horizontales en el maletero. Planta,
alzado, sección y contrato salen de esas piezas. MEMORIACARP pasa a representación
**v6**; ARQVALIDAR avisa si una memoria previa necesita Actualizar. Una ventana
abierta y una cerrada se distinguen en la igualdad de tipos por su herraje.

## Cotas editables de muros (v1.48.89)

Al seleccionar un único muro recto aparecen **Longitud de referencia** y
**Espesor**. Pulse la etiqueta, escriba metros o centímetros y confirme con
Enter. Esc o salir del campo cancela. Conservan el aspecto de las cotas de
puertas y ventanas, inspirado en IngeTrazo.

La longitud se mide entre los extremos **a → b de la línea de referencia**.
No representa la longitud libre de una cara terminada. Al cambiarla, **a queda
fijo** y se mueve b; las esquinas coincidentes siguen unidas mediante la misma
operación de los agarres. Las carpinterías conservan sus identificadores y la
distancia al extremo fijo. Si una esquina vecina gira, sus huecos siguen la
misma regla respecto a su extremo fijo. Un cambio que dejara un hueco fuera o
desconectara una T o un cruce se rechaza; no se desplaza el ramal en silencio.
En muros que atraviesan plantas se comprueban también los encuentros de las
plantas superiores, según su solape real de altura.

El espesor se mide entre dos caras enfrentadas en un tramo físico del muro,
fuera de puertas y ventanas. Conserva la referencia de dibujo: eje, cuerpo a
la izquierda o cuerpo a la derecha. Si no existe un tramo físico adecuado,
no se dibuja esa cota. **En tipos con capas, el espesor es informativo**:
cambie el tipo desde su ficha o paleta para conservar su definición.

Cada cambio aceptado tiene un solo Deshacer/Rehacer y regenera el muro, sus
encuentros, carpinterías y recintos. Las superficies útiles siguen las **caras
interiores**. No se ofrecen estas cotas para curvas ni para varios muros a la
vez. Continúan disponibles sus órdenes y paletas actuales.

Véase [alcance y pruebas](USABILIDAD_COTAS_MUROS.md).

## Cotas editables al seleccionar (v1.48.88)

Al seleccionar una puerta o ventana de un muro recto aparecen cotas temporales:
**Libre inicio**, **Libre fin** y **Hueco**. Las distancias libres se miden sobre
la cara de apertura del muro hasta la esquina o jamba vecina real. Inicio y fin
siguen el eje dirigido del muro; no significan izquierda y derecha de pantalla.

Pulse el número que quiera cambiar, escriba la medida y pulse **Enter**.
Admite coma o punto decimal, metros y sufijo `cm` (por ejemplo, `88,5cm`).
**Esc** o salir del campo cancela. El valor íntegro se conserva en el editor,
aunque la etiqueta muestre los decimales configurados para el dibujo.

En puertas, **Hueco** es informativo e incluye el cerco. **Hoja principal** es
el ancho nominal de la hoja; al editarlo se recalcula el hueco con la regla de
la ficha. En ventanas, se edita directamente **Hueco**. Los cambios de ancho
conservan la **jamba inicial**; Libre inicio y Libre fin desplazan el hueco
completo sin cambiar su ancho. Se rechazan solapes y encuentros invadidos en
cualquiera de las dos caras. Cada cambio aceptado tiene un solo Deshacer y
Rehacer. Seleccionar o cancelar no añade nada al historial ni al DXF.

Las cotas se ocultan al deseleccionar, ejecutar otra orden, cambiar de dibujo o
entrar en papel. No se ofrecen para armarios, muros curvos, selecciones mixtas
o elementos no disponibles. Esos casos conservan la paleta y las fichas.
Las superficies de recintos se siguen midiendo por las **caras interiores**.
La apariencia toma como referencia las etiquetas de medida de IngeTrazo:
línea fina, texto destacado con fondo claro y tono cálido al editar.

Véase [alcance y pruebas](USABILIDAD_COTAS_SELECCION.md).

## Datos incompletos y manillas en v1.48.85

La sección Arquitectura de la paleta identifica los registros incompletos y
muestra un aviso de lectura con el campo y la entidad. La ficha, el doble clic,
la edición textual y Crear similar comprueban los campos obligatorios antes de
interpretar sus medidas. Un dato ausente no se rellena con las medidas de una
pieza nueva. ARQVALIDAR localiza también muebles y vistas incompletos.

Las manillas tienen forma de L, con **brazo corto de 5 cm y largo de 12 cm**.
Se comparten entre planta, vistas y sólido; en puertas siguen reflejadas entre
las dos caras y sobre hojas curvas conservan la forma rígida. La memoria pasa
a representación 5 y los planos anteriores requieren Actualizar.
Véanse [alcance y comprobaciones](USABILIDAD_ETAPA3.md).

## Paleta de selección y edición en v1.48.84

La sección **Arquitectura · selección** de la paleta nativa acompaña a los muros,
puertas, ventanas y muebles seleccionados. Cambia las propiedades frecuentes sin
abrir una ficha. **Doble clic abre la ficha de edición**; **Crear similar** es
una acción separada en menú, barra y orden `CREARSIMILARARQ`.
Véanse [alcance y comprobaciones](USABILIDAD_ETAPA2.md).

## Carga de auxiliares en v1.48.83

En IngeTrazo se reutiliza el código de los auxiliares de Arquitectura. Cada
ventana mantiene su escena, panel, observadores e historial; el modelo no se
comparte por activar esta mejora. Una carga fallida puede reintentarse y no
se conserva un módulo incompleto. Tras sustituir los archivos de la extensión,
reinicie IngeTrazo para cargar la versión nueva. La medición de esta entrega
corresponde a la carga de código auxiliar y no al arranque completo.
Véanse [medidas y comprobaciones](AUDITORIA78_FASE4.md).

## Diagnóstico de datos y documentación en v1.48.82

El amueblado de baño rechaza un pilar incompleto o inválido e indica su identidad
antes de proponer muebles. La memoria identifica la carpintería si faltan piezas
de manilla o su geometría no es válida; no asigna una altura cero ni guarda
marcas, catálogos o planos parciales. Los huecos y las ventanas fijas no necesitan
manillas. Una vez corregida la fuente, se utilizan las mismas órdenes y el
mismo Deshacer/Rehacer. Véase [alcance y pruebas](AUDITORIA78_FASE3.md).

## Correcciones de comandos y ventanas en v1.48.81

`CUBCSV` y `-CUBCSV` vuelven a pedir la ruta si es incorrecta o no se puede
guardar el archivo, conservando la cubierta y el CSV anterior. El cuadro de
pluviales permite corregir un punto rechazado e informa los fallos de datos
o de restauración. Las ventanas nuevas toman ancho, altura y antepecho de
`PARAMETROSARQ`; los modelos y elementos ya dibujados mantienen sus medidas.

## Corrección de capas en v1.48.80

`UNIONESARQ` registra las capas que necesitan los contornos de recubrimiento de
pilares, también cuando el dibujo solo contenía sus portadores. Deshacer y
Rehacer conservan las identidades de capas y entidades; las capas preexistentes
conservan sus propiedades. Un pilar sin aislamiento no crea `ARQ-AISLAMIENTOS`.
Los agarres y la paleta de la versión anterior se mantienen.

## Qué es

Arquitectura es un plugin de IngeCAD para dibujar plantas en 2D en las que cada muro, pilar, puerta, ventana y recinto es desde el principio un objeto BIM, que se lleva a IngeTrazo y se exporta a IFC sin redibujar nada. Este manual corresponde a la versión **1.49.22-dev** y se actualiza con cada versión.

## Perfiles de trabajo

El plugin se adapta a lo que se quiere obtener de él mediante tres perfiles, que se añaden uno sobre otro:

- **Planos 2D** (por defecto): planta acotada, recintos y cuadro de superficies, secciones, alzados y plano de carpintería. Todo el trabajo queda en IngeCAD.
- **Modelo BIM**: añade la exportación del modelo a IngeTrazo y a IFC, con su geometría, y la sincronización de cambios.
- **Modelo Térmico**: añade los datos para el cálculo energético, es decir, los catálogos térmicos y constructivos, los usos del edificio, la clasificación normativa de los recintos, y la cara exterior y el orden de capas de los muros.

El perfil decide qué órdenes aparecen en el menú y en la barra, qué campos muestran las fichas y de qué avisa `ARQVALIDAR`. **No cambia lo que se dibuja:** en los tres perfiles, un muro es el mismo objeto BIM, con su identidad, su altura y su nivel. Por eso, si más adelante se necesita el modelo, basta con cambiar de perfil: no hay que redibujar nada. Una orden de otro perfil que se escriba no se ejecuta, y explica a qué perfil pertenece.

**Modo inicial: 2D.** En Opciones generales puede elegir 2D, 2D+BIM o 2D+BIM+Normativa; el cambio se aplica al reiniciar. Todos conservan el mismo modelo. IFC y normativa continúan en desarrollo. `ARQDIAG` muestra el modo activo.

Cada elemento guarda su identidad persistente, su clase IFC, su geometría editable en planta, sus parámetros 3D (altura, espesor, cota), sus propiedades constructivas (tipo, material, capas) y su nivel. Las carpinterías conocen su muro y los recintos siguen a los muros que los cierran.

```
IngeCAD + plugin  ──EXPORTARBIM──▶  .arqbim  ──Importar .arqbim──▶  IngeTrazo (IGZ)  ──Exportar IFC──▶  IFC
 (planta 2D BIM)                 (sólidos 3D, datos)              (grupos BIM)
```

El plugin calcula una sola vez la huella final de cada elemento, con los encuentros resueltos y sin solapes; de ella salen el contorno en planta, los recintos, el sólido 3D y las cantidades. Es software libre (GPL-3.0) y experimental.

**Documentación para el cálculo energético.** Otro objetivo del plugin es generar, desde el mismo dibujo, la documentación —fundamentalmente gráfica— que necesitan los programas reconocidos para verificar el DB-HE y certificar la eficiencia energética (la Herramienta Unificada LIDER-CALENER, CE3X, CERMA y los demás programas reconocidos): plantas con recintos, orientación y norte; cerramientos clasificados (fachada, medianera, cubierta, solera, contacto con el terreno) con sus superficies por orientación; huecos de cada cerramiento; y longitudes de los puentes térmicos por tipo. Los programas que leen IFC lo reciben a través de IngeTrazo; para los que se introducen a mano, el plugin dará los planos y las tablas listos para transcribir. Está en desarrollo: desde la 1.34 el modelo ya lleva el norte, la clase de cada forjado y el tipo de cada muro y recinto.

## Instalación

Cada programa recibe una sola carpeta del ZIP instalable: `arquitectura_ingecad` para IngeCAD y `arquitectura_ingetrazo` para IngeTrazo. No hace falta instalar Python aparte.

**Requisitos.** La última versión publicada de IngeCAD y de IngeTrazo; a fecha de esta entrega, IngeCAD 0.8.0 e IngeTrazo 0.6.5.1. El entorno exacto verificado figura en `docs/REVISION_v1.49.17.md`. Los dos programas publican versiones nuevas casi cada semana, con muchos cambios en cada una, así que el plugin solo se desarrolla y se prueba con la última de cada uno: no use versiones anteriores.

**En IngeCAD**

1. Descomprima el ZIP de la versión, por ejemplo `Arquitectura_Ingecad_v1.49.17-dev.zip`.
2. Copie la carpeta `arquitectura_ingecad` en la carpeta de plugins de IngeCAD.
3. Reinicie IngeCAD y active *Arquitectura* en el gestor de complementos. Active también su barra si desea mostrarla. El identificador de instalación es `arquitectura_ingecad`.
4. Escriba `ARQDIAG` en la línea de órdenes para comprobar que la versión cargada es la que acaba de copiar.

**En IngeTrazo**

1. Abra *Extensiones > Abrir carpeta de plugins*.
2. Copie en ella la carpeta **`arquitectura_ingetrazo`** del ZIP: **una sola carpeta**, con `arquitectura_bim.py`, los módulos `_arq_*` y la subcarpeta `arq_shared` dentro (desde la 1.48.53 la instalación es de una sola carpeta, como el plugin de IngeCAD). Si falta algo, la importación se detiene y avisa. No la descomprima dentro de otra subcarpeta: debe quedar `…/plugins/arquitectura_ingetrazo/__init__.py`.
3. Reinicie IngeTrazo. Aparece la orden *Importar arquitectura IngeCAD (.arqbim)…*.

**Para actualizar**, cierre los programas y sustituya sus carpetas instaladas. Retire las copias anteriores del mismo complemento (`arquitectura` o `ingetrazo_ext`, si las había instalado), para no cargarlo dos veces. Conserve los dibujos y las bibliotecas personales. El ZIP de fuentes conserva las rutas internas del repositorio para desarrollar; no se instala como complemento. Mientras el plugin esté en desarrollo no se garantiza que los dibujos hechos con versiones anteriores del plugin se lean igual: guarde antes una copia y, si alguno se ve desactualizado, ejecute `UNIONESARQ`.

El plugin es experimental: no lo use todavía en proyectos reales sin guardar antes una copia.

## Conceptos básicos

Cada elemento es un objeto BIM con identidad propia; las líneas que se ven en planta se calculan a partir de él y no se editan a mano.

**El objeto y su dibujo.** Un muro se guarda como su línea de referencia (un eje CAD oculto) más sus datos: espesor, altura, cota, referencia, tipo, material, nivel e identificador. El contorno visible, con los encuentros resueltos, se deriva de esos datos. Lo mismo ocurre con pilares, carpinterías y recintos.

**Referencia del muro.** La línea que se dibuja puede ser el *eje* o una de las caras. Con *izquierda*, el cuerpo queda a la izquierda del sentido de dibujo; con *derecha*, a la derecha. `F5` o la opción `I` invierten la cara mientras se dibuja.

**Capas.**

| Capa | Contiene | Visible |
| --- | --- | --- |
| ARQ-MUROS | Contorno de muros calculado (líneas y arcos) | Sí |
| ARQ-MUROS3D | Ejes de los muros con sus datos BIM | No, se apaga sola |
| ARQ-PILARES | Pilares | Sí |
| ARQ-HUECOS3D | Portadores de las carpinterías con sus datos | No, se apaga sola |
| ARQ-CARPINTERIA | Símbolos de puertas y ventanas | Sí |
| ARQ-RECINTOS | Contornos y rótulos de los recintos | Sí |
| ARQ-PLANO-ORIGEN | Líneas de un plano convertido con LINEASAMURO | No |

**Regeneración.** Cada orden del plugin recalcula los encuentros y el contorno en el mismo paso, y se deshace con un solo `Deshacer`. Tras editar con órdenes genéricas de IngeCAD (desplazar, copiar, simetría, estirar el eje), ejecute `UNIONESARQ`: lee el dibujo, actualiza los datos y regenera.

**El dibujo manda, y las órdenes de IngeCAD valen.** Los elementos BIM se pueden desplazar, girar, escalar, reflejar y copiar con las órdenes de IngeCAD. Cada elemento lleva un marco de referencia invisible que IngeCAD transforma con él. Al regenerar (cualquier orden del plugin o `UNIONESARQ`) o al exportar, el plugin lee la transformación y ajusta los datos BIM:

- espesores y capas al escalar;
- sección de los pilares;
- lado del muro y cara hacia la que abre la puerta en una simetría;
- punto interior de los recintos.

Las transformaciones válidas se conservan. Si algo no se puede representar exactamente, se avisa: por ejemplo, un perfil metálico escalado pasa a sección rectangular genérica. Una copia recibe un identificador nuevo y el original conserva el suyo.

**El ajuste es inmediato.** Tras la orden de IngeCAD, el plugin regenera el plano en el mismo paso de deshacer, sin necesidad de `UNIONESARQ`, y un solo `Deshacer` lo devuelve todo a como estaba.

**Doble clic para editar.** Abre la ficha del elemento designado: muro, pilar,
puerta o ventana, mueble, recinto, defensa, forjado o armario. El mueble abre
una ficha breve con sus dimensiones y parámetros, sin cargar la galería.
Cancelar conserva el dibujo y aceptar aplica las mismas validaciones que
`PROPIEDADESARQ`, con un solo Deshacer. El armario conserva su ficha propia.

**Crear similar.** Use el botón del menú o la barra, o escriba
`CREARSIMILARARQ`, y designe un solo muro, pilar, puerta, ventana o mueble.
Puede seleccionarlo antes. Se inicia su herramienta de creación con la misma
definición; el original conserva su identidad y el nuevo elemento recibe otra
al colocarlo. En muros curvos se pide la nueva geometría. No aparece una ficha
ni un selector de archivos: la definición ya está elegida. Esc cancela la nueva
inserción. Armarios, recintos, forjados, cubiertas y vistas utilizan sus órdenes
propias; esta acción informa de las familias que admite.

**Paleta de propiedades.** Seleccione el objeto o una línea de su representación:
la sección Arquitectura resuelve su propietario y evita editarlo varias veces.

| Elemento | Propiedades frecuentes |
| --- | --- |
| Muro | Planta, tipo, espesor, longitud, altura y cara de referencia; centro X/Y en un muro recto. |
| Puerta | Ancho de la hoja principal, posición en el muro, altura, antepecho, mano y apertura. |
| Ventana | Ancho, altura, antepecho y posición en el muro. |
| Mueble | Ancho, fondo, alto, giro, planta y altura sobre el suelo. |

El ancho de puerta es **el de su hoja**, no el hueco con cerco. La mano izquierda
sitúa la bisagra en la jamba inicial del eje dirigido del muro; la derecha, en
la final. Hacia dentro significa hacia la izquierda del eje y hacia fuera,
hacia su derecha, tanto en fachada como en partición.

Cambiar la planta conserva el desfase del muro respecto a su nivel y la altura
del mueble sobre el suelo. Un tipo de muro con capas muestra su espesor en solo
lectura; elija **Genérico · espesor libre** para quitar ese tipo y fijar otro
espesor. La altura derivada de un nivel o cubierta permanece en solo lectura.
La longitud y el centro de un muro curvo o de una selección de varios muros
son de lectura: sus geometrías se editan por sus herramientas. Los campos
comunes sí permiten editar varios propietarios en un solo Deshacer. La selección
mezclada de puertas y ventanas conserva la paleta general de IngeCAD y no
ofrece campos comunes de carpintería ambiguos. Un dato rechazado no cambia
ninguno de los elementos; aceptar el mismo valor no añade historial.

`-PROPIEDADESARQ` permite editar los mismos parámetros del mueble por texto,
sin cuadros de diálogo. Las ayudas de dibujo solo 2D no ofrecen altura física.

**Selección.** Cada muro forma un grupo con su eje y sus líneas de contorno: al designar cualquiera de sus líneas se designa el muro entero. No borre ni mueva solo las líneas del contorno; `ARQVALIDAR` avisa si quedan líneas sin muro.

**Una sola geometría.** La planta, los recintos, el sólido 3D y el IFC salen de la misma huella calculada. Un encuentro correcto en planta es también correcto en 3D.

## Qué hacer ante datos incompletos

Seleccione el elemento y lea el aviso de la sección Arquitectura, o ejecute
`ARQVALIDAR` y designe su incidencia numerada. El aviso identifica el campo y
el manejador de la entidad. Si una carpintería apunta a un muro incompleto, revise primero los datos del
muro: su vínculo no ha desaparecido. El diagnóstico no modifica la fuente ni añade
Deshacer. La paleta general de IngeCAD conserva sus propiedades CAD.

| Campo del aviso | Significado |
| --- | --- |
| `id` | Identidad BIM; no se escribe otra al editar. |
| `height` / `base` | Altura / cota base. |
| `width` / `depth` / `thickness` | Ancho / fondo / espesor. |
| `a`, `b`, `center`, `seed` | Extremos del muro, centro del pilar o punto del recinto. |
| `wall_id` | Muro al que pertenece una carpintería. |
| `outer` | Contorno de forjado o cubierta. |
| `p`, `q`, `lado` | Línea y lado de observación de una vista. |

Un campo obligatorio ausente, nulo, no numérico o no finito impide abrir la
ficha con valores supuestos. Restaure los datos desde una copia correcta o
vuelva a crear el elemento con su orden. `UNIONESARQ` regenera representaciones;
no reconstruye una altura manual que se haya perdido. Los campos opcionales
conservan las reglas de sus motores, y las comprobaciones físicas de medidas,
encuentros y solapes siguen siendo las mismas de las fichas. Un aviso no es
una reparación automática ni una comprobación normativa.

## Órdenes sin cuadros de diálogo (-ORDEN)

Las órdenes que abren una ficha tienen también una variante con un guion delante del nombre, que es **la misma orden sin cuadros de diálogo**: pregunta todo por la línea de órdenes. Sirve para trabajar solo con el teclado, para repetir una secuencia y para las órdenes que necesitan argumentos con espacios. Una entrada de campo inválida permite corregir ese campo. En `CUBCSV`, una ruta incorrecta o un fallo de escritura permiten volver a escribir la ruta, conservando las respuestas y el CSV anterior. Una fuente incoherente o modificada durante la verificación se diagnostica y termina la orden; hay que corregirla o reiniciar sobre el estado actual. Si falla la restauración de una operación, se avisa de revisar el dibujo. La tabla de «Referencia rápida de órdenes» se genera desde el plugin cargado:
allí se enumeran las variantes realmente disponibles en cada perfil, incluida
`-ARQDIAG`. `MUROCURVO` y `DEFENSA` ya trabajan por la línea de órdenes.

**Cómo se responde.** Cada pregunta muestra el valor actual entre `<>`, e `Intro` lo acepta. `Anterior` vuelve a la pregunta previa y `Esc` cancela la orden. Las longitudes admiten coma o punto y `m`, `cm` o `mm`; los ángulos van en grados. Si dos opciones se llaman igual, escriba `#` y el número que se muestra. Un texto que coincida con la palabra `Anterior` se escribe entre comillas, y `""` lo deja vacío. Las preguntas que dependen de otra solo aparecen cuando hacen falta, y la identidad BIM de un elemento no se puede cambiar.

**Después de las preguntas** la orden sigue como la normal: puntos, opciones, cotas temporales, `Tab`, `F4`, `F5` y `F6`. El resultado es el mismo que con la ficha, porque las dos usan las mismas comprobaciones y las mismas operaciones, y se deshace igual.

**Órdenes con archivos.** `-SINCRONIZARARQ` pide la ruta del fichero `.arqcambios` escrita y no abre ningún selector. De cada conflicto muestra el origen, lo dibujado y la propuesta; por defecto conserva el dibujo y pregunta si se aplica la propuesta. `-EXPORTARBIM` pide la ruta y, si hay incidencias, si se exporta igualmente. `-BIBLIOTECAHE` ofrece Estado, Importar (con la ruta del catálogo escrita), Buscar y U. `-TIPOSMURO` lista, crea, edita, duplica y elimina tipos, e importa o exporta el CSV escribiendo la ruta.

**Argumentos con espacios.** En IngeCAD, como en otros programas CAD, la barra espaciadora equivale a `Intro`: escribir `BIBLIOTECAHE importar` ejecuta `BIBLIOTECAHE` al llegar al espacio. Para dar argumentos, use la variante con guion, que los pregunta uno a uno.

## Abreviaturas de orden

Las órdenes más usadas tienen una **abreviatura corta**, para escribirlas sin teclear el nombre entero y **sin combinaciones de teclas**. Se usa la misma mesa de alias de IngeCAD (el fichero `acad.pgp`, como en AutoCAD): escriba la abreviatura y pulse Intro. Las que trae el plugin por defecto, elegidas para que **no choquen** con las de IngeCAD, son:

Las abreviaturas vigentes figuran junto a cada orden en el inventario generado
de «Referencia rápida de órdenes». Se obtienen de la especificación del plugin,
con los mismos filtros de perfil que aplica IngeCAD.

**Personalizarlas.** No todas las órdenes necesitan abreviatura: solo las habituales. Puede **añadir las suyas o cambiar estas** en su fichero PGP de usuario, `~/.config/IngeCAD/acad.pgp` (en Windows, bajo su carpeta de configuración de IngeCAD), con la misma sintaxis de AutoCAD, una línea por abreviatura:

```
; abreviatura,  *ORDEN
MU,  *MURO
TM,  *TIPOSMURO
```

Lo que escriba en su PGP **manda** sobre las abreviaturas por defecto del plugin y de IngeCAD, así que puede adaptarlas a su gusto. El `*` indica que es un nombre de orden. Las abreviaturas valen para cualquier orden —del plugin o de IngeCAD—, porque IngeCAD resuelve el alias al nombre de la orden y la ejecuta.

## Parámetros, tipos de muro y usos del edificio

Los valores por defecto, el catálogo de tipos de muro y los usos se guardan dentro del propio DXF; cambiarlos no modifica los elementos ya dibujados.

**PARAMETROSARQ** abre la ficha de valores de partida de muros, pilares,
puertas, ventanas, forjados y cubiertas (planas e inclinadas). Los valores numéricos de carpintería se generan en la
referencia rápida desde los parámetros del programa. Los cambios se guardan
en el dibujo y se deshacen; no modifican por sí solos elementos existentes.

**Opciones generales.** La pestaña *General* de la misma ficha elige la forma de trabajar con el dibujo:

- **Trabajar con usos de recinto.** Si se activa, la ficha de recinto pide el uso y es el uso el que decide la clasificación; el nombre es libre y no la cambia. Si no se activa, la decide el nombre y la ficha no pide el uso. La clasificación determina, por ejemplo, la altura habitable de 2,20 m en baños y pasillos.
- **Cota mínima.** `COTAMUROS` no acota distancias menores que esta y las suma a la siguiente.
- **Norte (desde la 1.34).** Dirección del norte geográfico, en grados en sentido horario desde el eje +Y del dibujo (0 = norte arriba), la misma convención que Herramientas ▸ Norte de IngeTrazo. Viaja en la exportación: IngeTrazo lo recibe como norte de la escena y lo necesitan los programas de cálculo energético para orientar las fachadas.

Aquí se guardan también las capas y la tolerancia que usa `LINEASAMURO`.

**TIPOSMURO** gestiona el catálogo. Sin argumentos abre una ficha con la lista de tipos y las capas de cada uno, donde se crean, duplican y eliminan tipos y se añaden, quitan y ordenan capas. Las formas de la tabla sirven desde la línea de órdenes. Cada tipo es una lista de capas, contadas desde la cara dibujada hacia el cuerpo del muro; su espesor total es la suma de las capas. En los tipos nuevos de envolvente (fachada, medianera, sótano), desde la 1.48.17, las capas se cuentan de exterior a interior; los de partición conservan el orden desde la cara dibujada.

**Orden de capas y cara exterior (desde la 1.48.17).** `TIPOSMURO` permite revisar el orden de capas de cada tipo. Los tipos anteriores, que no tienen ese dato, se conservan tal como están: un tipo nunca se voltea por leerlo. `ARQVALIDAR` los señala, una vez por tipo, para que se revisen.

`MURO` y `-MURO` permiten elegir la **cara exterior**: Automática, Izquierda o Derecha, según el sentido de dibujo. En Automática manda la geometría: es exterior la cara que da al contorno exterior del edificio. Los patios se declaran como recintos «exterior descubierto» y los porches como «exterior cubierto»; el nombre de un recinto no basta para hacerlo exterior. Si un muro no tiene un único lado exterior, por ejemplo una medianera o un edificio todavía abierto, `ARQVALIDAR` pide indicarlo: no se adivina.

La exportación conserva el lado exterior y la posición de cada capa en el espesor del muro. Esto no garantiza que el IFC que escribe IngeTrazo represente ya todas esas relaciones de material: la exportación IFC sigue siendo experimental.

| Escriba | Hace |
| --- | --- |
| `TIPOSMURO` | Lista los tipos, agrupados por espesor total |
| `TIPOSMURO 0,24` | Muestra los tipos de 0,24 m con sus capas |
| `TIPOSMURO Nombre 0,12 material` | Añade o cambia un tipo de una capa |
| `TIPOSMURO Nombre = 0,015 Yeso + 0,07 LHD` | Añade o cambia un tipo multicapa |
| `TIPOSMURO -Nombre` | Quita un tipo |
| `TIPOSMURO importar ruta.csv` | Lee líneas `Nombre;capas` o `Nombre;espesor;material` |
| `TIPOSMURO exportar ruta.csv` | Guarda el catálogo |

El catálogo inicial trae particiones de placa de yeso laminado y fábricas de termoarcilla. Al dibujar un muro, escriba primero el espesor total: si hay un solo tipo con ese espesor se aplica; si hay varios, se elige de una lista.

**USOSARQ** guarda tres clasificaciones independientes del edificio, que nunca se deducen unas de otras:

| Clasificación | Orden | Valores |
| --- | --- | --- |
| Tipo de edificio del certificado energético | `USOSARQ edificio <tipo>` | ViviendaUnifamiliar, BloqueDeViviendaCompleto, ViviendaIndividualEnBloque, EdificioUsoTerciario, LocalUsoTerciario |
| Uso DB-HE | `USOSARQ dbhe residencial` o `USOSARQ dbhe otros <carga> <horas>` | carga baja, media o alta; 8, 12, 16 o 24 horas |
| Uso DB-SI / DB-SUA | `USOSARQ dbsi <uso>` | texto libre: Residencial Vivienda, Docente, Administrativo… |

`USOSARQ` sin más abre una ficha con las tres clasificaciones (en «otros usos» del DB-HE, con su carga y su horario); con argumentos las cambia desde la línea de órdenes. Las tres clasificaciones se exportan al proyecto IFC y a cada espacio.

**BIBLIOTECAHE** guarda la biblioteca térmica del usuario: materiales (λ, densidad, calor específico, difusión de vapor o resistencia), composiciones por capas, vidrios (U y g⊥), marcos y huecos. El plugin **no distribuye** el catálogo de la Herramienta Unificada LIDER-CALENER: cada usuario lo importa una vez desde su instalación, como hacen otros programas de cálculo.

| Orden | Qué hace |
| --- | --- |
| `BIBLIOTECAHE importar` | Importa el `BDCatalogo.bdc` de la instalación (si hay uno en `C:\ProgramasCTEyCEE`) o el que se elija; también acepta el `.bdc.utf8.gz` del IETcc o un ZIP |
| `BIBLIOTECAHE importar <ruta>` | Importa ese fichero |
| `BIBLIOTECAHE complementar <ruta>` | Añade los materiales de otro `.bdc` que falten en el catálogo importado, p. ej. la librería genérica `LibreriaMatCALENERGT.bdc` de CALENER-GT. El catálogo importado prevalece: un material del mismo nombre no se toca. Vuelva a complementar después de cada `importar`, que sustituye la biblioteca entera |
| `BIBLIOTECAHE buscar <texto>` | Materiales que contienen el texto, sin distinguir tildes ni mayúsculas |
| `BIBLIOTECAHE u <composición>` | U de una composición del catálogo como muro; con `/ techo` o `/ suelo`, como cubierta o como suelo sobre el exterior (resistencias superficiales del DA DB-HE/1) |
| `BIBLIOTECAHE zona <X>` | Fija la zona climática de invierno (α, A, B, C, D, E) **guardada en el dibujo** (viaja con el DXF, como el norte). Sin fijarla, la comprobación DB-HE 1 de la ficha de muro avisa en vez de suponer una zona |
| `BIBLIOTECAHE verano <1…4> [g_objetivo]` | En Modelo Térmico, fija la severidad de verano y un objetivo solar del proyecto. No supone un g límite reglamentario. `sin_fijar` retira el dato |
| `BIBLIOTECAHE envolvente <ruta.csv>` | En Modelo Térmico, exporta U de muros y cubiertas y los tres criterios de huecos, incluidos pendientes y motivos. Ruta escrita, sin selector |
| `BIBLIOTECAHE` | Muestra el fichero, el catálogo de origen y los recuentos |

En **Modelo Térmico**, la ficha habitual de carpintería incorpora la pestaña
**DB-HE 1**: pertenencia a la envolvente, Uh declarada del conjunto, clase de aire,
g y protección solar. Zona de invierno, severidad de verano y objetivo también
se configuran en `PARAMETROSARQ`. Los datos desconocidos producen un aviso,
nunca un cumplimiento supuesto. En Planos 2D estos controles no se ofrecen
y los datos guardados se conservan.

El control solar del hueco informa del **objetivo del proyecto**; no certifica
el qsol,jul global del edificio. Las clases mínimas reglamentarias de aire son
2 en α/A/B y 3 en C/D/E. El retranqueo se obtiene del vidrio y exterior reales;
las protecciones móviles necesitan una prestación conjunta declarada.
Véase [Uso y fuentes de R47](R47_HUECOS_DBHE.md).

**CATALOGOEC** guarda el catálogo de elementos constructivos del usuario: soluciones de fachada (FC), partición (PT), forjado (FJ) y cubierta (QB), con sus capas, materiales y prestaciones (masa, aislamiento acústico, resistencia al fuego, U declarada). El plugin **no distribuye** el catálogo: exporte en IFC las soluciones que necesite desde la aplicación web del catálogo e impórtelas; se guardan en su carpeta de configuración, para todos los proyectos, nunca en el dibujo.

Al importar se corrigen los defectos conocidos de esos IFC: identificadores repetidos entre ficheros, un desplazamiento de −140 m, números escritos con coma y ceros que significan «sin dato». Puede importar varios ficheros, un ZIP o una carpeta; las soluciones se acumulan por su código.

**Prevalece la biblioteca del Ministerio.** La biblioteca térmica de BIBLIOTECAHE tiene rango superior y no puede haber contradicciones. Por eso un tipo de muro creado desde el catálogo solo copia los nombres de los materiales y sus espesores: las propiedades térmicas se toman siempre de la biblioteca del Ministerio. `CATALOGOEC ver` busca para cada material el del Ministerio **de nombre idéntico** (sin contar tildes, mayúsculas ni espacios repetidos), **de la misma denominación con otra notación** («menor que» por «<», «kg/m3», «-Canto») o por una **equivalencia escrita** en el plugin con su motivo, que se muestra (por ejemplo, «Pavimento baldosa terrazo» → «Piedra artificial», mismos λ, ρ y μ). Avisa de cada diferencia y da la U calculada con el Ministerio, que prevalece sobre la declarada por el catálogo. No se presupone ninguna otra equivalencia, y las referencias al catálogo estatal solo se muestran si el fichero las declara.

| Orden | Qué hace |
| --- | --- |
| `CATALOGOEC importar <ruta> [<ruta>…]` | Añade las soluciones de los IFC, ZIP o carpetas indicados |
| `CATALOGOEC buscar <texto>` | Soluciones cuyo código, nombre o materiales contienen el texto |
| `CATALOGOEC ver <código>` | Capas, prestaciones del catálogo (informativas) y contraste con el Ministerio |
| `CATALOGOEC tipo <código> [nombre]` | Crea o actualiza un tipo de muro desde una fachada o una partición, o una tipología de forjado desde un forjado (FJ); se deshace |
| `CATALOGOEC forjados` | Todos los forjados del catálogo como tipologías de forjado del dibujo, con un solo Deshacer |
| `CATALOGOEC forjados biblioteca` | … en la biblioteca de tipologías del usuario; los del mismo nombre se sustituyen |
| `CATALOGOEC vaciar` | Borra el catálogo del usuario |
| `CATALOGOEC` | Estado: fichero, orígenes y recuentos |

Las capas del tipo siguen el orden del catálogo: en las fachadas, de la cara exterior a la interior. MURO puede invertirlas al dibujar. Las cubiertas se guardan y se consultan, pero todavía no se asignan a cubiertas del dibujo.

**Forjados (FJ).** La tipología de forjado lleva las capas de arriba (pavimento) abajo (techo), con el material de cada una en la biblioteca del Ministerio; el material principal es el forjado estructural. Masa, RA, Lnw, entrevigado, canto, resistencia al fuego y las U declaradas por el catálogo se guardan como datos informativos. `CATALOGOEC ver` da la U del forjado calculada con el Ministerio en las tres condiciones del catálogo:

| Condición | Rsi + Rse (m²K/W) |
| --- | --- |
| Sobre el exterior, flujo descendente | 0,17 + 0,04 |
| Sobre un espacio no habitable, flujo ascendente | 0,10 + 0,10 |
| Sobre un espacio no habitable, flujo descendente | 0,17 + 0,17 |

Si el Ministerio no tiene el canto del forjado (por ejemplo, 270 mm), su resistencia se **interpola** entre los dos cantos vecinos del mismo forjado y entrevigado, nunca se extrapola, y el material se llama «… -Canto 270 mm (interpolado)». Los materiales que faltan (interpolados o, si no hay equivalente, con la conductividad del catálogo) se añaden a la biblioteca térmica del usuario, en el grupo «Añadidos (catálogo IVE)», sin sustituir ninguno. Si un material no tiene datos térmicos en ninguna fuente, la U no se calcula y se avisa.

**Contraste con los forjados del IVE.** Con el BDCatalogo de la Herramienta Unificada y la librería de CALENER-GT, la U coincide con la declarada (±0,005 W/m²K) en los forjados unidireccionales, reticulares y de losa maciza. Difiere en las losas alveolares (el IVE usa su propia resistencia tabulada, entre un 0,2 % y un 3 %), en FJ0130CE (el IVE calcula el entrevigado cerámico con λ 0,95, la del «Forjado cerámico» genérico) y en FJ0235OE (el IVE calcula el EPS moldeado enrasado de 350 mm con la λ del entrevigado de hormigón de 300 mm). El reticular de picón y el recuperable de 400 mm no tienen datos térmicos en ninguna de las tres fuentes.

La biblioteca se guarda en la carpeta de configuración del usuario (en Windows, `%APPDATA%\IngeCAD\arquitectura\biblioteca_termica.json`) y sirve para todos los proyectos; no se copia al dibujo. Las referencias rotas del propio catálogo se avisan al importar. La U que calcula sirve para tantear tipos de muro mientras se dibuja; no sustituye a los programas reconocidos.

## Muros rectos

`MURO` dibuja muros encadenados como una polilínea; cada tramo es un muro BIM (IfcWall) con sus encuentros ya resueltos.

**MURO.** Antes del primer punto, un número se lee como el **espesor total** y el programa ofrece los tipos de muro que lo tienen. Después, un número es la longitud del tramo en la dirección del cursor. `Intro` empieza un tramo nuevo; otro `Intro` termina. Al empezar, la ficha de muro permite elegir un tipo del catálogo: muestra sus capas y fija el espesor; «Genérico» deja el espesor libre.

**Escribir el espesor.** En IngeCAD, `x,y` es un punto y los decimales llevan punto. El plugin acepta también la coma decimal para el espesor (`0,25`), pero solo cuando el valor es un espesor razonable, hasta 1,5 m. Si no lo es, se toma como punto: `3,4` empieza el muro en el punto (3, 4). Un número sin coma mayor de 1,5 se entiende en **centímetros** hasta 100 (`25` = 0,25 m) y en **milímetros** hasta 1500 (`250` = 0,25 m), y el programa dice cómo lo ha leído. Un valor fuera de esos márgenes se rechaza con un aviso. Lo mismo vale en `MUROPARALELO` y `MUROCURVO`.

**DEFENSA (desde la 1.29).** Dibuja barandillas, balaustradas y antepechos (petos) igual que un muro: por puntos, por una cara o por el eje. Forma encuentros con los muros y **cierra recintos**, por ejemplo una terraza limitada por su barandilla. Empieza como barandilla de 0,05 m de espesor y 1,10 m de altura. Opciones:

- `Barandilla`, `baLaustrada` y `antePecho` cambian el tipo y sus valores de partida. El antepecho es macizo, de 0,15 m.
- `Huecos` fija la proporción de huecos del alzado, en %. En 3D, la barandilla se construye con pasamanos y montantes dentro de la misma huella que se ve en planta.
- `Altura`, `Espesor`, `Cota` y `Referencia` funcionan como en MURO. Si la altura no llega a 1,10 m, avisa de lo que pide el DB-SUA 1: 0,90 m si el desnivel no supera 6 m, y 1,10 m en los demás casos.

Una defensa va en la capa `ARQ-DEFENSAS` y no admite carpinterías. Es un muro con la categoría «Defensa», así que se edita con las mismas órdenes que un muro. Se exporta como `IfcRailing` (GUARDRAIL o BALUSTRADE); el antepecho, como `IfcWall` PARAPET.

| Opción | Efecto |
| --- | --- |
| `T` | Elige un tipo del catálogo (ver TIPOSMURO) |
| `E` / `A` / `C` | Espesor, altura y cota de la base |
| `R` | Referencia: eje, izquierda o derecha |
| `I` o `F5` | Invierte la cara por la que se dibuja |
| `G` | Toma espesor, altura, tipo y material de otro muro que se designa |

**Cotas temporales al dibujar.** Tras el primer punto, `MURO` muestra junto al tramo su longitud y su ángulo (`2,24 y un arco con 0,0°`), en naranja, y en azul la distancia desde el extremo del tramo hasta la cara paralela más cercana de otro muro a cada lado. Escribir un número da la longitud del tramo en la dirección del cursor (la distancia directa de IngeCAD). Las cotas tienen el mismo tamaño en pantalla con cualquier zoom y no se dibujan.

**Fijar cotas con Tab.** Tras el primer punto, `Tab` activa la longitud del tramo y, pulsado otra vez, el ángulo (`Mayús+Tab` vuelve a la anterior). La cota activa va en naranja. Si escribe un valor antes de pulsar `Tab` (`5`, `3,60`, `360cm`; el ángulo en grados, `90` o `<90`), esa cota queda **fijada**: se muestra en verde y entre corchetes y se activa la siguiente. Lo que no está fijado sigue al cursor: con la longitud fijada, el tramo apunta hacia el cursor; con el ángulo fijado, su longitud es la proyección del cursor sobre esa dirección. `Intro`, un valor e `Intro`, o un clic colocan el tramo con lo fijado, y el tramo siguiente empieza sin nada fijado. Ejemplo: `5` `Tab` `90` `Intro` dibuja un tramo de 5 m hacia arriba. Sin pulsar `Tab`, un número sigue siendo la distancia directa de IngeCAD.

**Encuentros al dibujar.** Si un muro termina en la cara **cercana** de otro, se forma una **T**. Si termina en la cara **alejada**, se forma una **L**: el otro muro se recorta y conserva su parte más larga. Al empezar un muro en una cara o en una esquina interior, el programa elige la cara que no invade el muro existente; `F5` lo corrige.

**Órdenes de edición.** Todas conservan la identidad BIM del muro y sus carpinterías, y se deshacen en un paso.

| Orden | Qué hace |
| --- | --- |
| `MUROPARALELO` | Muro paralelo a una cara, una línea o un arco: distancia, línea base, lado de la paralela y lado del espesor. Sobre un muro curvo, un ARC o un CIRCLE crea un muro concéntrico (un círculo da dos medias circunferencias), y sus extremos llegan a las caras de los muros vecinos, rectos o curvos. Un clic en vacío encadena otro paralelo desde la cara alejada del último. Desde la 1.49.01 abre la ficha «Muros paralelos» (tipo, espesor, distancia, número de muros, altura y cota base); por texto, `Número` y `Ficha` |
| `ESTIRAMURO` | Alarga o acorta el extremo designado hasta un punto, una línea o la cara de otro muro (T o L) |
| `PIVOTAMURO` | Mueve un extremo; el otro queda fijo |
| `DIVIDEMURO` | Divide el espacio entre dos puntos en N partes iguales con muros perpendiculares (radiales, si los dos puntos están en la misma cara o eje de un muro curvo); con `L` fija su longitud, sin ella llegan al muro de enfrente |
| `BORRATRAMO` | Borra el tramo de muro entre dos cruces (o entre un cruce y el extremo) |
| `PARTEMURO` | Abre un vano a toda altura entre dos puntos: el muro queda en dos |
| `UNIRMURO` | Une dos muros alineados del mismo espesor; el primero conserva su identidad y recibe las carpinterías del segundo |

Si una edición dejaría una carpintería fuera del muro, la orden se detiene y no cambia nada.

**Propiedades.** `PROPIEDADESARQ` abre la ficha BIM del muro, pilar, carpintería o recinto designado; se designa por su contorno, su símbolo o su rótulo. Los cambios conservan la identidad del elemento y se deshacen en un paso. `EDITARARQ` hace lo mismo y, sin ficha disponible, edita los datos del muro por la línea de órdenes.

## Muros curvos

Un muro curvo es el mismo muro BIM que uno recto: sus caras son arcos concéntricos y admite las mismas órdenes, carpinterías y recintos. Un muro curvo puede abarcar hasta 350°; un muro redondo son dos o más muros.

**MUROCURVO.**

1. Indique el punto inicial y el punto final del muro.
2. Indique un punto de paso de la curva, o escriba la flecha en metros (positiva a la izquierda del sentido de dibujo).
3. El siguiente muro curvo empieza donde acabó el anterior; `Intro` deja de encadenar. El ORTO no afecta al punto de paso; sí a los extremos.

`E`, `A`, `C` y `R` funcionan como en MURO. Al crear el muro se indican su radio y su desarrollo.

**Muro circular.** En MUROCURVO, escriba `O`, indique el centro y después un punto de la línea de referencia (o escriba el radio). Se crean dos medias circunferencias unidas por sus extremos.

**CURVAMURO** curva un muro existente. Designélo y haga clic en un punto de paso, o escriba la flecha. Con `0` se endereza. Los extremos no se mueven, así que sus encuentros se conservan. Sus carpinterías mantienen su ancho real y su posición relativa en el muro; si alguna deja de caber, la orden no se aplica.

**Edición de muros curvos.**

| Orden | En un muro curvo |
| --- | --- |
| `ESTIRAMURO` | Lo alarga o acorta siguiendo su circunferencia, hasta un punto o hasta el corte con una línea |
| `PIVOTAMURO` | Mueve un extremo y conserva el ángulo de arco |
| `BORRATRAMO` | Borra el tramo entre cruces con otros muros, rectos o curvos |
| `PARTEMURO` | Abre un vano; quedan dos muros curvos sobre la misma circunferencia |
| `UNIRMURO` | Une dos muros curvos de la misma circunferencia y espesor, si el resultado no pasa de 350° |

**Precisión.** En planta las caras se dibujan como arcos verdaderos. Para los recintos, el 3D y el IFC se sustituyen por cuerdas que se separan del arco 1 mm como máximo.

## Convertir un plano de líneas: LINEASAMURO

`LINEASAMURO` convierte un plano antiguo dibujado con líneas en muros, puertas, ventanas y vanos BIM, con un solo `Deshacer`.

**Cuadro de clasificación (desde la 1.20).** Al lanzar `LINEASAMURO` se abre un cuadro con las capas del plano. Asigne cada capa a muros, medianeras, particiones, pilares, puertas, ventanas, vanos, rejas, barandillas o escaleras, o déjela sin convertir. Con «Designar gráficamente en el plano» puede asignar objetos sueltos con clics (pulse Intro para volver al cuadro); esas asignaciones prevalecen sobre la capa. Después enmarque la zona: verá los ejes previstos y el recuento de muros, huecos y pilares sin que el dibujo cambie. Intro o «Confirmar» aplica la conversión; «Cancelar» la descarta. También se leen rellenos y rayados simples y la geometría de los bloques, sin explotarlos. Rejas, barandillas y escaleras se clasifican pero todavía no se convierten. La opción «Diálogo» vuelve a abrir el cuadro.

**Carpintería en una sola capa (desde la 1.20.1).** Si puertas y ventanas están en la misma capa, asígnela a **«Carpintería (puerta o ventana según el dibujo)»**: cada hueco se lee por lo que tiene dibujado. Un giro (arco o polilínea con curva) hace una puerta, de una o dos hojas, con su mano y su cara de apertura; las líneas de marco y vidrio dentro del espesor del muro hacen una ventana; sin nada dibujado, es un vano. No hace falta separar puertas y ventanas en capas. Asignar la capa a «Puertas» o a «Ventanas» es una orden: convierte **todos** sus huecos en ese tipo. Las excepciones que el dibujo no distingue (puertas correderas o balconeras sin arco, que se leerían como ventanas) se corrigen con «Designar gráficamente», asignando esas líneas a «Puertas». La primera vez, el cuadro propone la categoría de cada capa por su nombre (*pared*, *pilar*, *carp*, *escal*…; las de *cámara* y *cota* quedan sin convertir), y lista también las capas de las entidades que están dentro de bloques: si la planta es un bloque, cada línea se clasifica por su propia capa. En LINEASAMURO, la altura de puertas (2,10 m) y la de ventanas (1,20 m con antepecho de 0,90 m) son valores iniciales propios de la conversión. Las ventanas nuevas de CARPINTERIA toman las medidas de PARAMETROSARQ (sin configuración guardada, antepecho de 0,90 m). Ajuste los elementos convertidos con `PROPIEDADESARQ`.

**Antes de convertir (desde la 1.20.2).** El plano debe estar **a escala real y en metros**: un muro de 25 cm debe medir 0,25. Muchos planos antiguos están dibujados a otra escala (1/4, 1/5…). Si los giros de las puertas miden menos de 0,35, `LINEASAMURO` se detiene sin tocar el dibujo y propone el factor; escale el dibujo con `ESCALA` desde un punto y repita. Las capas **apagadas o inutilizadas no se leen**: apague las de mobiliario, textos, sanitarios, escaleras o referencias en lugar de borrarlas. En «Designar gráficamente» puede pulsar objetos uno a uno o, pulsando en vacío, abrir una **ventana**: hacia la derecha toma lo que queda dentro; hacia la izquierda, lo que toca. También se reconocen huecos en muros curvos (dos arcos concéntricos interrumpidos), con carpintería plana en la cuerda.

**Revisar la previsualización (desde la 1.20.3).** Antes de confirmar, la planta muestra cada hueco con su símbolo: las puertas con su giro, las ventanas con su vidrio y los vanos con una X. Compruebe sobre todo las puertas dobles, las puertas de las particiones finas y los pasos abiertos entre machones. Lo que salga mal se corrige con «Designar gráficamente» antes de confirmar, o después con `PROPIEDADESARQ`.

**Puertas dobles, jambas y correderas (desde la 1.22.1).** Dos giros con bisagras opuestas que abren hacia el mismo lado forman una puerta de dos hojas, también si son desiguales. El ancho del hueco se mide entre las jambas dibujadas (con 5 mm de tolerancia), no por el radio del giro. Las hojas paralelas solapadas de una corredera pueden ser de puerta o de ventana: si el dibujo no lo aclara, la vista previa avisa y deja un vano; desígnelas como «Puertas» o «Ventanas». Lo mismo ocurre con la corredera de bolsillo. Los encuentros oblicuos en L, T o X se distinguen mejor de los huecos.

**Zona de lectura visible (desde la 1.22.2).** Al elegir la zona, se dibuja el rectángulo desde la primera esquina y se resaltan las líneas de las capas clasificadas que se van a leer: hacia la derecha, las que quedan dentro; hacia la izquierda, las que toca. En `TIPOSMURO` se ve el **espesor total** de cada tipo, suma de sus capas; la ficha del muro avisa si su espesor no coincide con el del tipo.

**Ventanas, correderas y armarios (desde la 1.22.3).** De cada ventana se lee el marco entre las jambas: profundidad y retranqueo respecto a la cara. El lado exterior sale del contorno del edificio o de un alféizar claro. Los arcos de giro reconocidos se retiran del dibujo original con la conversión. Las correderas de dos hojas aparcadas por fuera del muro se detectan, pero hay que confirmarlas como «Puertas». Los **armarios empotrados** tienen categoría propia (`ARQ-ARMARIOS`): por ahora su dibujo se conserva y en su zona no se corta el muro de lado a lado; el nicho BIM llegará más adelante. Las **escaleras** clasificadas se conservan como dibujo, con un aviso de cuántos objetos hay, ; para crear una escalera paramétrica use ESCALERAARQ. En dibujos nuevos conviene separar capas: `ARQ-MUROS`, `ARQ-PARTICIONES`, `ARQ-PUERTAS`, `ARQ-VENTANAS` y `ARQ-ARMARIOS`, que el cuadro reconoce; las particiones se exportan como particiones (`IfcWall` PARTITIONING). La capa de pilares se llama `ARQ-PILARES`.

**Frente en partición con ARMARIOBIM (R41).** Es el modo inicial: designe la cara frontal para llenar el tramo libre entre mochetas con hojas iguales. El tamaño objetivo determina cuántas hojas caben; puede forzar número par. «Longitud máxima» limita el ancho desde el extremo más próximo al clic, sin mover las mochetas: el sobrante sigue siendo partición. El maletero añade una fila hasta la coronación del muro, con división inicial a 2,10 m, y conserva un único recinto con el dormitorio. Ficha y `-ARMARIOBIM` ofrecen las mismas opciones. Para cambiar apertura o maletero de varios objetos, use «Modificar selección»; `MEMORIACARP` → «Armarios» permite editarlos en tabla y después actualizar el plano. Los modos Adosado y Nicho se conservan. Véase [ARMARIOS_R41.md](ARMARIOS_R41.md) para el criterio de altura y los límites de la propuesta.

**Armarios empotrados con ARMARIOBIM (desde la 1.23).** Designe el muro o la partición anfitriona y rellene la ficha: ancho, fondo, altura, cota de base, número de hojas y apertura (corredera o abatible). El armario es un **nicho** que no atraviesa el muro: este conserva el espesor restante en planta, en 3D y en sus cantidades, y los frentes se exportan como puertas de armario. Si después reduce el espesor del muro, la orden avisa antes de que el nicho llegue a atravesarlo. En `LINEASAMURO` puede activar **rangos de espesor independientes** para muros, medianeras y particiones, para que no se emparejen caras de categorías distintas.

1. Dibuje o importe el plano con líneas, polilíneas (también las de dibujos R12 y anteriores) y arcos en capas que no empiecen por ARQ.
2. Ejecute `LINEASAMURO` y enmarque con dos clics la zona que quiere convertir.
3. Revise el resultado con `PROPIEDADESARQ` y `ARQVALIDAR`.

**Qué reconoce.**

- Dos líneas paralelas separadas un espesor de muro son las caras de un muro recto.
- Dos arcos concéntricos separados un espesor de muro son un muro curvo. Valen entidades ARC y tramos curvos de polilínea; si abarcan más de media circunferencia, se crean dos muros.
- Un hueco del tamaño de una carpintería en un muro recto es una puerta si tiene un giro dibujado, una ventana si tiene vidrio y un vano si no tiene nada.

**Opciones.**

| Opción | Efecto | Por defecto |
| --- | --- | --- |
| `E` | Espesor mínimo y máximo de muro | 0,07 y 0,50 m |
| `A` | Altura de los muros | 3,00 m |
| `O` | Qué hacer con las líneas de origen: ocultar (en la capa apagada ARQ-PLANO-ORIGEN), borrar o conservar | ocultar |
| `K / L / R` | Capas de las caras de muro, de los pilares y de la carpintería; se guardan en el dibujo | reconocidas por su nombre |
| `P` | Desviación admitida entre las dos caras de un muro antiguo | 0,005 m (0,03 en levantamientos) |

**Planos reales.** LINEASAMURO está pensado también para planos de estudio dibujados por capas:

- **Capas por nombre.** Reconoce las capas por su nombre: *pared* o *muro* para las caras, *pilar* para los pilares, *carp*, *puerta* o *ventana* para la carpintería. Las opciones `K`, `L` y `R` las fijan. Así, las escaleras, las cotas, el mobiliario y las líneas de cámara (capas con *cámara* o *aislamiento*) no se leen como muros.
- **Bloques.** Si la planta está dentro de un bloque, la lee sin modificarlo.
- **Dibujos antiguos (desde la 1.49.09).** Lee la polilínea «pesada» (POLYLINE) de los dibujos R12 y anteriores igual que las líneas y las polilíneas actuales: tramos rectos, arcos por abombamiento y pilares de contorno cerrado. Las polilíneas 3D se dejan para revisión manual. Si no encuentra muros pero sí los encuentra con los espesores en centímetros, milímetros o decímetros, lo dice y propone el factor de `ESCALA` (por ejemplo, 0,01 para un plano en centímetros).
- **Medianeras.** Una medianera dibujada con su cara interior se cierra con la línea paralela de otra capa que recorre más longitud de su cara (los tramos de un mismo límite se suman), normalmente el límite con el vecino. Si dos líneas a distinto espesor empatan, toma la más próxima y lo avisa.
- **Pilares.** Los dibujados como contorno cerrado se convierten en `PILAR`.
- **Líneas sin pareja.** Las líneas de muro que se quedan sin pareja no se ocultan: quedan seleccionadas para revisarlas o dibujar esos muros con `MURO`.

Las puertas se crean de 2,10 m de altura; las ventanas, de 1,20 m con antepecho de 0,90 m. Los muros se crean por su eje. Ajuste tipos, alturas y carpinterías después.

La lectura del plano usa el módulo libre `walldetect` del proyecto cad2ingetrazo (GPL-3.0-or-later), con mejoras propias del plugin para trazos partidos, ventanas, puertas dobles y encuentros oblicuos, anotadas en la cabecera del fichero.

**Entrada revisada (capas REV-\*).** Un plano preparado y revisado fuera de IngeCAD puede llegar con sus elementos en capas `REV-*` (por ejemplo `REV-MURO-CARA`, `REV-PUERTA`, `REV-VENTANA`) y, junto al DXF, un fichero de procedencia con el mismo nombre más `.procedencia.json` (para `plano.dxf`, `plano.dxf.procedencia.json`). Ese fichero declara el papel y el estado de cada capa REV-\* (y, si hace falta, de cada objeto), que el plano está en metros con la escala comprobada y que la revisión está terminada; lleva además la huella SHA-256 del DXF, de modo que cualquier cambio en el plano lo invalida.

- `LINEASAMURO` busca el fichero al empezar. También se carga con la opción `Procedencia` (y después la ruta) o desde el cuadro de clasificación, que muestra el estado de cada capa.
- Solo se convierten las **caras de muro, puertas y ventanas confirmadas**. Los ejes, y todo lo pendiente, rechazado o candidato, se quedan como dibujo.
- Si un muro tiene una interrupción sin puerta ni ventana confirmada, se conserva como dibujo y se avisa: el plugin no inventa el vano ni lo rellena.
- **Sin fichero de procedencia válido**, `LINEASAMURO` trabaja como siempre, pero las capas REV-\* no se reconocen por su nombre ni se usan como apoyo.
- La fuente original (croquis, foto o PDF) solo se cita por nombre; el plugin no la abre.

El contrato completo, con un ejemplo, está en `docs/ENTRADA_REVISADA.md` dentro del ZIP.

## Pilares

`PILAR` coloca pilares BIM (IfcColumn) que cortan los muros que atraviesan; los recintos los rodean.

**Secciones** (opción `S`):

| Escriba | Sección |
| --- | --- |
| `0,30x0,30` o `30x40` | Rectangular, en metros o en centímetros |
| `D0,35` | Circular de 0,35 m de diámetro |
| `IPE 200`, `IPN 160`, `HEA 200`, `HEB 160`, `UPN 120` | Perfil metálico |
| `2UPN 160 cajon` | Dos UPN en cajón |
| `2UPN 160 empresillado 0,10` | Dos UPN empresillados, separados 0,10 m |

**Colocación.**

- **Libre:** se coloca por uno de 9 puntos de enganche (`E` 1-9, como el teclado numérico; 5 es el centro). También se elige en la ficha del pilar, con un botón por esquina, por mitad de cara y para el centro. El punto se marca con las referencias a objetos de IngeCAD (extremo, punto medio, intersección, rejilla…).
- **`G`** gira 90°. **`A`** lo orienta solo según el muro o la línea bajo el cursor.
- **`P` a distancia de dos paramentos:** se designan dos caras de muro (o líneas) y se hace clic en la esquina; las caras del pilar quedan a las distancias indicadas. Es el caso habitual de fachada, con 0,05 m. Desde la 1.48.20 basta con un solo clic en la esquina exterior de dos muros: el pilar queda dentro de los muros, a las distancias indicadas de las dos caras, con el ángulo de una de ellas. Salvo con aislamiento por el exterior, en fachada el pilar no se enrasa con la cara exterior, para no crear un puente térmico; se retranquea al menos 5 cm hacia dentro. En una esquina interior o en cualquier otro punto, se siguen designando las dos caras.
- **`U` a distancia de un paramento:** una cara y un punto a lo largo de ella.
- **`C` recubrimiento:** añade un forro alrededor de la sección. Un pilar aislado se recubre entero; si corta un muro, solo la parte que queda fuera de él, y el muro ocupa el resto. En fachada, el forro se dibuja solo en las caras libres hacia el interior: un pilar centrado en una fachada no lleva partición por fuera del edificio. El criterio respeta la cara por la que se dibujó el muro, los patios declarados y las fachadas curvas; en un edificio abierto en el que no se pueda decidir el lado interior, se avisa y no se adivina. En el IFC, el revestimiento mide su superficie vista.

Cada pilar es un solo paso de `Deshacer`, con los muros y recintos ya actualizados. En el cálculo de superficie útil, los pilares de hasta 100 cm² de sección no se descuentan.

**Referencias a objetos al colocar (desde la 1.48.22).** Las fases en las que una orden pide un punto admiten las referencias a objetos y el rastreo de IngeCAD (F11 para el rastreo; OTRACK en la barra de estado). Funciona al colocar muros con MUROPARALELO, el nuevo extremo con ESTIRAMURO, los pilares, y las carpinterías y los armarios, que sitúan su jamba o su frente con el mismo punto que fija su muro; y al llevar una carpintería a su destino con MOVERCARP. Se enganchan tanto los extremos de las caras como los de los ejes BIM. Las fases en las que se designa un objeto conservan el cursor libre. Esto no enciende capas ni cambia el modelo: solo ayuda a situar el punto. Al abrir un dibujo, espere a que termine su preparación inicial.

**Partición de recubrimiento (desde la 1.48.19).** La ficha de `PILAR` y `-PILAR` ofrecen la partición que forra el pilar: un tipo de partición o un espesor a mano, y su material. Para los pilares nuevos, el valor inicial es 7 cm. La partición ocupa las caras libres del pilar sin invadir los muros, y los recintos se recalculan al editarla. La orden y su regeneración se deshacen en un solo paso. En el perfil Modelo Térmico se ofrece además el aislamiento del pilar. Al trabajar en Planos 2D, los valores de aislamiento que ya tenga un pilar se conservan aunque no se vean.

## Escaleras

`ESCALERAARQ` coloca una escalera BIM (IfcStair) en la capa `ARQ-ESCALERAS`
del nivel activo. Se pide el **arranque**, el centro del primer peldaño, y
la **dirección de subida**; la vista previa sigue al cursor.

**Tipos.** **Recta**: un tramo. **En L**: dos tramos con una meseta
cuadrada en la esquina. **En U**: dos tramos que suben en sentidos opuestos,
separados por un ojo de 0,10 m, con una meseta de media vuelta. La meseta
está a la mitad de los peldaños. `Giro` decide si el segundo tramo gira a
la izquierda o a la derecha.

**Medidas.** `Anchura` del tramo (1,00 m por defecto), `Desnivel` total,
`Peldaños` (contrahuellas) y `Huella` (0,28 m). El desnivel inicial es la
distancia del nivel activo al nivel superior. Al cambiarlo, la orden
propone el menor número de peldaños con contrahuella de 0,175 m o menos.
La contrahuella es el desnivel dividido entre los peldaños, sin redondear.
La orden recuerda las últimas medidas usadas en el dibujo.

**Planta.** Se dibuja como un bloque: contorno de tramos y meseta, una
línea por contrahuella, la línea de huella con la flecha de subida y una
marca en el arranque. Las órdenes de IngeCAD `DESPLAZA`, `GIRA` y
`SIMETRÍA` la mueven con sus datos; `ESCALA` no cambia los peldaños (se
avisa). Toda la inserción se deshace en un paso.

**DB-SUA 1, apartado 4.** Al insertarla, la orden informa del resultado y
de cada criterio que no cumple:

- **Uso general**: huella ≥ 0,28 m; contrahuella entre 0,13 y 0,175 m
  (0,185 m si hay ascensor y no es zona de uso público); 54 cm ≤ 2C + H ≤
  70 cm; al menos 3 peldaños por tramo; altura por tramo ≤ 2,25 m (3,20 m
  con ascensor fuera de zona pública); anchura ≥ 1,00 m (fila «otros
  casos» de la tabla 4.1; una anchura de 0,80 m o más queda para revisar
  según el uso); meseta de 1,00 m o más y no menor que la anchura.
- **Uso restringido**: contrahuella ≤ 0,20 m, huella ≥ 0,22 m y anchura ≥
  0,80 m.
- **Pasamanos**: con más de 0,55 m de desnivel se recuerda que hace falta
  pasamanos continuo (en ambos lados si la anchura pasa de 1,20 m). El
  plugin no lo dibuja, así que queda como «REVISAR».

Una escalera recta de 2,80 m sin ascensor no cumple: salva más de 2,25 m
en un solo tramo. En L o en U, con la meseta a media altura, sí cumple.

**CUMPLIMIENTOCTE** añade la fila «SUA 1 · Escaleras» con el detalle de
cada escalera; el doble clic la selecciona.

**Exportación.** Llega a IngeTrazo e IFC como **IfcStair**, con el tipo
IFC según la forma (STRAIGHT_RUN_STAIR, QUARTER_TURN_STAIR o
HALF_TURN_STAIR) y material hormigón armado. El sólido es escalonado: cada
huella con su contrahuella y el espesor de losa por debajo (0,15 m), y la
meseta con el espesor de losa. Pset_StairCommon (peldaños, contrahuella y
huella) y la longitud de recorrido viajan en el modelo de IngeTrazo; el
IFC escribe el tipo, el material y las cantidades que calcula IngeTrazo.

## Carpinterías: puertas, ventanas y huecos

`CARPINTERIA` inserta puertas (IfcDoor), ventanas (IfcWindow) y huecos sin carpintería en un muro o partición. Cada una abre su hueco en el muro, en planta y en 3D, y lo acompaña si el muro se mueve. El tipo se elige en su ficha o con las opciones `P`, `V` y `H`; el tipo **Armario** (o la opción `AR`) pasa la orden a `ARMARIOBIM`, que tiene su propia ficha. `PUERTAARQ`, `VENTANAARQ` y `HUECOARQ` son la misma orden con ese tipo de partida: no están en el menú, pero se pueden escribir.

**Representación en planta.** Las puertas se dibujan con las jambas del cerco con su rebaje, la hoja con su grueso (4 cm) y el arco de giro. Las ventanas se dibujan con las jambas, los perfiles de cada hoja con su vidrio, la marca de encuentro entre hojas y el alféizar cerrando el hueco. Las correderas muestran sus carriles. El símbolo se regenera con la carpintería: si cambia el muro o la ficha, cambia el dibujo. En 3D, la carpintería se construye con sus piezas reales, a partir de los mismos datos: el marco (un anillo alrededor del hueco; en las puertas, con un umbral de 5 mm), las hojas donde cierran, los perfiles y el vidrio de cada hoja de ventana y el alféizar. Cada pieza lleva su material; el vidrio se ve translúcido en IngeTrazo.

**Ficha de carpintería.** Al empezar la orden se abre una ficha, como en MURO y PILAR, con el modelo que se va a insertar: tipo (puerta, ventana o hueco), apertura, hojas, hoja normalizada o a medida, segunda hoja, ancho del hueco, altura, antepecho, ajuste y medidas del cerco, remate, nombre, tipo, material y clase IFC. En las puertas muestra al momento el paso libre según el DB-SUA. Si se cancela, la orden termina. La opción `D` la vuelve a abrir durante la orden; las opciones de la tabla siguen sirviendo para cambios rápidos. A la derecha de la ficha, un dibujo del alzado y de la planta muestra el resultado mientras se define, y debajo se indican el paso libre y las piezas que tendrá en 3D. En la ficha se eligen también los materiales del marco, las hojas, el vidrio y el alféizar. Si el cerco no cabe en el hueco, la ficha lo explica y no deja aceptar.

**Editar una carpintería existente.** `PROPIEDADESARQ` sobre su símbolo abre la misma ficha, con su posición en el muro: distancia desde el inicio, cara hacia la que abre y bisagra. Conserva su identidad.

**Uso básico.** Haga clic en la cara del muro hacia la que abre la carpintería. En modo *Libre*, un segundo clic indica hacia dónde se extiende desde ese punto; `Intro` la extiende hacia el lado más largo. Si hace clic sobre una carpintería existente, se sustituye su modelo y se conserva su identidad.

**Cotas temporales.** Al pasar el cursor por un muro, `CARPINTERIA` muestra, sin dibujarlas, la distancia desde cada lado del hueco hasta la referencia más cercana de ese muro (el final del paramento libre o la jamba de otra carpintería) y, en la otra cara, el ancho del hueco. La cota **activa** va en naranja y las demás en azul. Escriba un número (`1,20`, `1.20` o `120cm`) y el hueco se coloca a esa distancia de la referencia activa, sin hacer clic. `F6` o la opción `Cota` pasa a la otra cota; `F4` o la opción `Eje` alterna entre medir hasta la jamba o hasta el centro del hueco. Si el hueco no cabe a esa distancia, no se crea nada y se avisa. Un número mayor de 30 sigue siendo el ancho de la hoja (`72` = hoja de 725 mm).

**Fijar cotas con Tab.** `Tab` recorre la distancia a la referencia izquierda, a la derecha y el ancho del hueco (`Mayús+Tab` en sentido contrario). Un valor escrito antes de `Tab` fija esa cota (verde, entre corchetes) y activa la siguiente; `Intro`, o un clic en la cara del muro, colocan la carpintería con lo fijado. Con la izquierda y la derecha fijadas, el ancho del hueco es lo que queda entre ellas. Fijar el ancho cambia el del modelo para las siguientes (en una puerta, el de la hoja, descontado el cerco). Si no cabe, no se crea nada, se avisa y lo fijado se conserva para corregirlo. En `MOVERCARP`, un valor y `Tab` mueven la carpintería a esa distancia de la cota activa y pasan a la otra.

**MOVERCARP** mueve una carpintería ya colocada con las mismas cotas: designe la carpintería y escriba la distancia de la cota activa, o haga clic en el muro para llevar allí su centro. Conserva su identidad BIM y se deshace con un solo `Deshacer`. `Intro` suelta la carpintería para designar otra.

**Opciones.**

| Opción | Efecto |
| --- | --- |
| `P` / `V` / `H` | Puerta, ventana o hueco |
| `N` o un número | Ancho de hoja (puerta) o de hueco. `62`, `72`, `82`, `92` son las hojas de 625, 725, 825 y 925 mm; un valor mayor que 10 se lee en centímetros |
| `Hojas` | 1 o 2 hojas; `2 0,625` fija la hoja principal |
| `T` | Apertura: abatible o corredera (puertas); abatible, corredera, fija u oscilobatiente (ventanas) |
| `L` / `A` | Altura y antepecho |
| `M` | Colocación: Libre, Distancia *d* a la esquina, Centrada en la cara, Exterior (centrada en la otra cara), Máxima |
| `I` | Punto de inserción para la distancia: jamba (lateral) o centro (medio) |
| `C` | Ajuste del cerco en el espesor: interior, medio o exterior |
| `E` | Cerco: ancho y profundidad |
| `R` | Remate de ventana: alféizar, vierteaguas o ventanal |
| `B` / `S` | Invierte la bisagra o el sentido de la última carpintería |

**Valores de partida.** Puerta de una hoja de 825 mm, cerco de 3 cm (hueco de 0,885 m) y 2,10 m de altura. Ventana de 1,20 × 1,20 m, dos hojas abatibles, antepecho de 0,90 m y alféizar. Hueco de 0,90 × 2,10 m.

**Hojas y accesibilidad.** UNE 56803 normaliza las hojas de 625, 725 y 825 mm; la de 925 mm es una medida comercial y el programa lo avisa. Al crear una puerta se muestra su paso libre: el DB-SUA pide 0,80 m en el marco y 0,78 m con la hoja abierta para un itinerario accesible. El valor real depende del cerco del fabricante.

**En muros curvos** la carpintería es plana: va sobre la cuerda entre las dos jambas, que son radiales. El ancho que se indica es el de la carpintería (la cuerda). Si la curva es tan cerrada que el cerco no cabe en el espesor del muro, el programa lo avisa.

En planta, el símbolo (hoja y giro, cerco, vidrio, alféizar) se dibuja en la capa ARQ-CARPINTERIA y se agrupa con la carpintería.

**Manillas.** En las puertas abatibles, cada hoja activa lleva manillas por las dos caras. En las puertas de dos hojas, la opción «Hojas con manillas por ambas caras» permite ponerlas solo en la hoja activa (por defecto) o en las dos; la hoja principal se conserva. En las ventanas abatibles y oscilobatientes se elige una o dos manillas interiores en la hoja principal. Con dos, la altura que se escriba es la del centro de la pareja; con 0 se reparten a tercios de la hoja. Si no caben, la ficha lo dice y no acepta esas medidas. Las correderas conservan un solo herraje, también representado con la L compartida. Las mismas opciones están en `-CARPINTERIA`, `-PUERTAARQ` y `-VENTANAARQ`. Las manillas aparecen también en las secciones, los alzados y el modelo 3D. Los brazos de 5 y 12 cm se miden sobre el eje de la L; la sección cuadrada es de 12 mm. La caja que la rodea es mayor y solo sirve de referencia: su volumen no se utiliza como volumen de material. La manilla conserva las medidas de sus brazos; si no cabe en la hoja, se rechaza la combinación y se explica el motivo. La puerta conserva la palanca perpendicular al canto libre. La ventana cerrada (0°) lleva la palanca vertical; al abrirla se representa como la de puerta. La altura indica el pivote de accionamiento, no el centro de su caja envolvente. En las hojas curvas, la L se coloca en su tangente y no se curva con el marco.

**Precisión de la curva.** «Precisión de la curva (flecha máxima)» es la separación admitida entre el arco y los segmentos que lo representan. Solo se activa, o se pregunta por la línea de órdenes, al elegir geometría curva; no afecta a una carpintería plana.

## Fases de reforma

En un proyecto de reforma cada elemento puede llevar su **fase**: **existente** (lo que hay y se conserva), **a demoler** (lo que hay y se derriba) o **nuevo** (lo que se construye). Un elemento sin fase se dibuja y se exporta como siempre: un proyecto que no es una reforma no cambia en nada.

**FASEARQ.** Designe los elementos (o selecciónelos antes) y elija `Existente`, `Demoler`, `Nuevo` o `Quitar`. Admiten fase los muros, las carpinterías, los pilares, los forjados, las cubiertas, las escaleras y los muebles. El cambio y el redibujo de la planta son un solo paso de Deshacer. Al terminar, la línea de órdenes dice cuántos elementos hay de cada fase.

**Cómo se dibuja.** El color y el trazo los da la capa, como en un plano de reforma habitual:

| Fase | Capa | Aspecto |
|---|---|---|
| Existente | la de siempre (`ARQ-MUROS`, `ARQ-PARTICIONES`, `ARQ-PILARES`…) | sin cambios |
| A demoler | `ARQ-FASE-DEMOLER` | amarillo (color 2), a trazos (`DASHED`, si el dibujo tiene ese tipo de línea) |
| Nuevo | `ARQ-FASE-NUEVO` | rojo (color 1), continuo |

En los muros cambian sus contornos; en las carpinterías, su símbolo en planta; en el resto, su propia entidad. Una puerta o ventana sin fase propia sigue la de su muro: al demoler un muro, sus huecos se demuelen con él. Donde se unen muros de fases distintas, el tramo común se dibuja con la fase que permanece (existente antes que nuevo, y nuevo antes que a demoler). Con capas por nivel (`NIVELES`), las capas de fase llevan también el sufijo del nivel (`ARQ-FASE-NUEVO@P00`). El color y el tipo de línea de esas capas pueden cambiarse en el administrador de capas.

**VISTAFASESARQ.** Elija la vista:

- `Comparativa`: se ve todo (existente, a demoler y nuevo);
- `Actual`: estado actual, sin lo nuevo;
- `Reformado`: estado reformado, sin lo que se demuele.

Solo enciende o apaga las capas de fase (y las de sus niveles), con Deshacer. Al empezar, la orden dice cuántos elementos hay de cada fase y la vista en curso.

**Exportación.** La fase viaja en el contrato como `status` y IngeTrazo la escribe en el IFC como el `Status` del juego de propiedades común de cada clase (`Pset_WallCommon`, `Pset_DoorCommon`, `Pset_ColumnCommon`…): `EXISTING`, `DEMOLISH` o `NEW`. Los muebles que salen como `IfcFurniture` no tienen ese juego en IngeTrazo y no la llevan al IFC. `scripts/validar_ifc.py` comprueba que la fase llega.

**Interferencias.** ARQVALIDAR no da como interferencia un elemento que se demuele con uno nuevo que ocupa su sitio: no están a la vez.

**Limitación.** Los encuentros de los muros se resuelven con todos ellos: en el estado reformado, un muro existente que acometía a uno demolido conserva el corte de ese encuentro.

## Secciones y alzados: SECCIONARQ y ALZADOARQ

`SECCIONARQ` y `ALZADOARQ` (menú Arquitectura > Documentación) dibujan en el propio dibujo una sección o un alzado del edificio. No se dibujan a mano ni se reconstruyen: proyectan **los mismos sólidos que se exportan a IngeTrazo y al IFC**, de modo que la vista, la planta y el modelo 3D siempre coinciden.

**Cómo se hace.** Indique dos puntos de la línea de corte (o de la línea del alzado), después un punto del lado hacia el que se mira y, por último, el punto donde se coloca la vista. La línea fija también el ancho de la vista: solo se ve lo que queda entre sus dos extremos.

- **Sección:** corta por la línea. Lo cortado (muros, pilares, forjados, carpinterías) se rellena y se contornea con trazo grueso; lo que queda detrás se dibuja con trazo fino y **sin líneas ocultas**. En planta aparece la marca del corte con su letra y las flechas hacia donde se mira.
- **Alzado:** no corta; dibuja todo lo que se ve desde la línea, con las carpinterías y sus piezas.
- En las dos vistas se dibujan las líneas de los niveles con su cota y su nombre, y el título («SECCIÓN A-A'», «ALZADO 1»).

**Opciones.** `Nombre` cambia la letra o el número que se propone. `Profundidad` limita lo que se ve detrás de la línea, en metros (`Todo`, por defecto, lo ve todo).

**Alzado por cara.** En `ALZADOARQ`, escriba `Cara`, designe una cara longitudinal
recta del muro y coloque la vista después de ver su previsualización. El alcance
inicial es 2 m: `Alcance` admite otra distancia positiva en metros. Se mira desde
esa distancia hacia la cara, a lo largo de todo el muro y solo entre el suelo
de la planta activa y la planta siguiente. Si no hay planta superior, el límite
es la coronación real del muro. Los objetos que quedan delante de la posición
del observador o detrás del espesor del muro no entran. El recorte es una
franja de observación; no es una selección automática de recinto.

La dirección se deduce de la cara elegida, con el espesor y la referencia
reales. La vista conserva el identificador del muro y la planta elegida; cambiar
la planta activa después no cambia su ámbito. `Actualizar` recalcula esa misma
cara desde el modelo. Si desaparece su muro o su planta, se avisa y se rechaza
la actualización sin reasignarlos. Para una cara curva, use el alzado por línea:
no se calcula un desarrollo. `Linea` devuelve el flujo habitual de cuatro
puntos. `-ALZADOARQ` ofrece las mismas opciones sin ventanas ni selectores.

**Actualizar.** La vista no cambia sola al editar el edificio. La opción `Actualizar` de cualquiera de las dos órdenes regenera **todas** las secciones y alzados desde el modelo, en su sitio (también si los ha movido) y en un solo `Deshacer`. Solo se sustituyen los detalles generados que pertenecen a la vista. Las notas y líneas independientes añadidas por el usuario se conservan; conviene separarlas en su propia capa.

**Aspecto.** En PARAMETROSARQ > General se elige cómo se rellena lo cortado: **color completo** en una gama de grises (muy claro, claro —por defecto—, medio, oscuro o casi negro) o **rayado** diagonal o cruzado, que se escala para quedar a 2 mm en el papel a la escala de documentación. También se eligen tres grosores: lo **cortado** (0,50 mm por defecto), la **línea de tierra** (0,70 mm), que es la cota ±0,00 y sobresale de la vista, y lo **visto** (0,18 mm). Las líneas de nivel van a 0,13 mm. Las opciones se aplican al generar o actualizar las vistas.

**Capas.** `ARQ-VISTA-CORTE`, `ARQ-VISTA-RELLENO`, `ARQ-VISTA-VISTO`, `ARQ-VISTA-TIERRA`, `ARQ-VISTA-NIVELES`, `ARQ-VISTA-TEXTOS` y `ARQ-VISTA-MARCAS`. Los petos y barandillas de cubierta salen cortados y vistos como cualquier otro elemento del modelo.

**Límites de esta versión.** Los muros curvos se ven en proyección, no desarrollados. Entre dos muros o forjados que forman un mismo paramento no se dibuja la junta. Las cubiertas inclinadas existentes se proyectan desde sus piezas reales. ESCALERAARQ genera una escalera BIM recta, en L o en U con su ficha; la orden ESCALERA heredada está retirada.

## Perspectiva geométrica: PERSPECTIVAARQ

En Arquitectura > Documentación, «Perspectiva geométrica» dibuja una imagen de
líneas del modelo físico, con las aristas ocultas eliminadas. Puertas,
ventanas, muebles y cubiertas se proyectan desde sus piezas reales. No se
reconstruyen los objetos a partir de sus símbolos de planta. La imagen se
coloca en el dibujo dentro de un marco rotulado **SIN ESCALA**: las medidas
aparentes cambian con la distancia y no sirven para medir el edificio.

1. Ejecute `PERSPECTIVAARQ`.
2. Indique en planta la posición del observador.
3. Indique el punto hacia el que mira; debe ser distinto en planta.
4. Revise la imagen previa junto al cursor y coloque la perspectiva.

Las opciones se pueden fijar antes o después de los dos puntos. Cambiarlas
recalcula la vista previa; mover el ratón solo desplaza los trazos calculados.
Intro o Esc termina sin insertar. Las preferencias de una cámara no alteran
los niveles, las piezas, sus medidas ni las superficies útiles del dibujo.

| Opción | Significado y valor inicial |
| --- | --- |
| `Ojo` | Altura del observador sobre el suelo de su planta: 1,60 m, positiva. |
| `Objetivo` | Altura del punto al que mira sobre ese suelo: 1,60 m; admite cero. |
| `Angulo` | Campo horizontal de visión: 60°, entre 10° y 120°. |
| `Alcance` | Distancia máxima en la dirección de la mirada: 100 m; mayor que 0,05 m. |
| `Marco` | Ancho de la imagen en unidades del dibujo: 10 m; proporción fija 4:3. |
| `Planta` | Referencia para las alturas de cámara; inicialmente la planta activa. |
| `Nombre` | Título de esta perspectiva. |

Por ejemplo, para mirar una vivienda desde arriba, use `Ojo` 6 m y `Objetivo`
1,20 m y designe el observador fuera del edificio. Para una vista interior,
desígnelo dentro de una estancia libre de sólidos, con altura de ojo 1,60 m.
La planta sirve de referencia a la cámara: **se ve el conjunto que entra en
su encuadre**, no solo los elementos de esa planta. No desaparecen paredes ni
cubiertas para mostrar el interior. Las ayudas de catálogo solo 2D no se
inventan como sólidos. El recorte cercano de 0,05 m evita proyectar objetos
detrás del observador; recortar un sólido muy próximo puede dejarlo abierto.

`-PERSPECTIVAARQ` usa las mismas preguntas, sin cuadros ni selectores. La ficha
de la vista permite editar la cámara existente, recorrer su previsualización
y actualizarla sin crear otra perspectiva. `-PROPIEDADESARQ` permite cambiar
los mismos datos por texto, sin navegación interactiva ni cuadros de diálogo.
`Actualizar` y `Obsoletas` comparten la regeneración de secciones y alzados,
en el mismo lugar, conservando identidades y notas independientes, con un
solo Deshacer. La perspectiva conserva su planta de referencia aunque después
se active otra. Si desaparece esa planta o la cámara está dañada, se avisa y
se rechaza la actualización sin perder los detalles anteriores.

No hay generación de imágenes fotorrealistas ni certificación normativa.
Véanse [alcance y comprobaciones](USABILIDAD_PERSPECTIVA.md).

## Plano de carpintería: MEMORIACARP

`MEMORIACARP` (menú Arquitectura > Documentación) dibuja el plano de carpintería a partir de las puertas, ventanas, huecos y frentes de armario BIM del dibujo. No hay que preparar nada: lee las mismas piezas con las que se construye el 3D, de modo que las medidas del plano y las del modelo son siempre las mismas.

**Generar el plano.** Pulse Intro para abrir la ficha y elija:

- **Contenido:** Todo, solo la Tabla o solo las Fichas.
- **Planta:** una planta o todas.
- **Agrupar:** por marca o por planta.
- **Escala:** 1:20, 1:25 o 1:50. La inicial es la de `PARAMETROSARQ` > General > Escala.
- **Huecos sin carpintería, rótulos de marca en planta y sección horizontal:** sí o no.

Después indique el punto superior izquierdo del plano. Si en lugar de pulsar Intro designa directamente un punto, el plano se genera con las opciones por defecto.

**Marcas.** Las piezas iguales comparten marca: P (puertas), V (ventanas), H (huecos) y A (frentes de armario). Dos piezas son iguales cuando coinciden su tipo, material, apertura, hojas, medidas, cerco, antepecho y forma (plana o curva); la posición y la mano no cuentan. Las marcas se guardan en el dibujo y no cambian al regenerar: si modifica una puerta, recibe la marca de otro tipo igual o una nueva. Para poner una marca a mano, escríbala en la ficha de `PROPIEDADESARQ` (o en `-PROPIEDADESARQ`): se aplica a todas las piezas iguales, y se rechaza si ya la usa otro tipo distinto. Una marca vacía vuelve a la numeración automática.

**Fichas.** Cada marca tiene una ficha con el alzado visto desde el exterior, el símbolo de apertura, cotas reales (con el estilo de cota activo), la sección horizontal con el espesor de muro más frecuente, el número de unidades y sus plantas, las manos, los materiales del cerco, la hoja y el vidrio, la superficie del hueco y los recintos a los que da. Las carpinterías curvas se dibujan desarrolladas y se rotulan «desarrollo». Las ventanas fijas y los huecos figuran «sin mano».

**Tabla.** Resume marca, unidades, tipo, ancho por alto, número y ancho de las hojas, apertura, manos, materiales, superficie por unidad y total, y plantas y recintos. Se dibuja con la tabla de IngeCAD, en líneas y textos, para que se conserve igual en DXF y DWG.

**Transmitancia.** Si el vidrio y el marco de la carpintería figuran con esos nombres en `BIBLIOTECAHE`, la ficha da una U estimada por áreas y la rotula «sin ψ», porque no incluye el puente térmico lineal del fabricante. Si falta algún dato, pone «sin datos». No sustituye al cálculo de la certificación energética.

**Actualizar.** El plano queda en capas bloqueadas para no estropearlo por accidente. Si después cambia alguna carpintería, `ARQVALIDAR` avisa de que el plano está desactualizado. Escriba `MEMORIACARP Actualizar`: todos los planos del dibujo se rehacen en su sitio, con sus opciones, sin preguntar nada y en un solo Deshacer. Para mover el plano, desbloquee sus capas, desplácelo y vuelva a bloquearlas: Actualizar lo rehace donde esté. Los rótulos de marca en planta se mueven con su carpintería.

**Por la línea de órdenes.** `-MEMORIACARP` pregunta las mismas opciones sin cuadros de diálogo, y `-MEMORIACARP Actualizar` no pregunta nada.

**Actualizar las manillas del plano.** La representación actual de MEMORIACARP es la 6. Si el dibujo tiene un plano con una representación anterior —incluida la 4—, `ARQVALIDAR` lo avisa; `MEMORIACARP Actualizar` lo rehace en su sitio, con la misma identidad.

**Ventana oscilobatiente.** Desde esta versión, `VENTANAARQ` (y `-VENTANAARQ`) ofrece la apertura Oscilobatiente, con mano izquierda o derecha. La planta y el alzado muestran sus dos aperturas; en 3D la ventana se ve cerrada.

## Niveles, categorías de muro y armarios

**Nivel activo.** La barra de herramientas Arquitectura muestra la capa activa, la lista de **niveles** y tres botones para el nivel elegido: **Encendido/Apagado**, **Utilizable/Inutilizado** y **Bloqueado/Desbloqueado**. Si la barra está oculta, actívela en el gestor de plugins. Los botones cambian las capas de ese nivel con las órdenes de capas de IngeCAD, y se deshacen con `Deshacer`. Si se cambia una de esas capas desde IngeCAD, el selector lo refleja; si las capas de un nivel no coinciden, indica «mixto» y no se pueden crear elementos en él hasta igualarlas. Con el nivel bloqueado, las órdenes del plugin no editan sus elementos, tampoco un muro que pase por él. Apagar o inutilizar solo afecta a la vista: la exportación conserva el modelo completo.

Las capas de cada nivel llevan `@` y el código fijo del nivel (`ARQ-MUROS@P00`, `ARQ-MUROS@P01`, `ARQ-MUROS@S01`…; P00 es el nivel más próximo a la cota 0); su descripción tiene el nombre, que se puede cambiar sin afectarlas. Desde la 1.49.08 las capas de versiones anteriores, con clave hexadecimal, se renombran solas al primer cambio del modelo o al aceptar `NIVELES`. Esta organización se activa desde `NIVELES`; abrir un dibujo no cambia sus capas. Con la barra oculta se usa la orden `NIVELES ESTADO <id> on|frozen|locked 0|1`.

**Categoría del muro.** `MURO`, su ficha y `TIPOSMURO` ofrecen **Fachada**, **Partición**, **Medianera** y **Muro de sótano**, que van a las capas `ARQ-MUROS`, `ARQ-PARTICIONES`, `ARQ-MEDIANERAS` y `ARQ-SOTANO`. Cambiar la categoría cambia la capa y conserva la identidad BIM. Al exportar, la partición es `IfcWall` PARTITIONING; la fachada, USERDEFINED con ObjectType EXTERNALWALL; la medianera, USERDEFINED con PARTYWALL; y el muro de sótano, USERDEFINED con BASEMENTWALL, como los escribe un modelador IFC de referencia y como los piden los programas de cálculo energético. Fachada, medianera y sótano son exteriores (`IsExternal`), y medianera y sótano llevan su marca (medianera, contacto con el terreno). `LINEASAMURO` usa las mismas categorías. Desde la 1.48.1, «Tabique» se llama «Partición» y su capa es ARQ-PARTICIONES. Los dibujos anteriores se leen igual y conservan su capa ARQ-TABIQUES (también las de cada nivel). MURO sigue aceptando la palabra «tabique».

**Muro hasta un nivel.** Por defecto, el muro tiene **altura fija**, como siempre. En su ficha se puede elegir **Hasta un nivel**, con nivel base, nivel superior y un desfase en cada uno; la altura resultante se muestra sin poder editarla:

`altura = elevación superior + desfase de coronación − elevación base − desfase de base`

Si cambia la elevación de un nivel, se recalculan los muros, forjados y recintos afectados con un solo `Deshacer`. No se acepta una altura nula o negativa, un nivel eliminado ni un cambio que deje sin cabida a una carpintería. Un muro que atraviesa varias plantas se dibuja en cada una, y cada recinto toma solo su tramo. Las carpinterías de ese muro se sitúan respecto a su arranque: en una planta alta, indique el antepecho medido desde la base del muro.

**Modo Adosado de ARMARIOBIM.** Es una alternativa al frente en partición, que es ahora el modo inicial: designe la cara del muro y la posición, y fije ancho, fondo, altura, material y hojas (abatibles o correderas). Ocupa planta delante del muro, **no lo corta**. Según el criterio de PARAMETROSARQ > General, «Armarios en la superficie útil», cuenta como superficie útil («Computan», por defecto: el Decreto 10/2019 de Extremadura solo descuenta tabiques y divisiones, pilares y conductos de más de 100 cm², el suelo de menos de 1,50 m de altura libre y la escalera; los armarios los trata como mobiliario) o se descuenta («Descuentan», como división interior fija). El espacio IFC del recinto llega siempre hasta los muros, con el armario dentro, porque así lo exigen los generadores del modelo analítico para el cálculo energético. El modo **Empotrado / nicho** es el anterior, y los armarios ya dibujados siguen como nichos. Un nicho en una fachada, medianera o muro de sótano quita espesor al muro y debilita su aislamiento térmico y acústico, así que ARMARIOBIM y la exportación avisan. Ambos modos requieren un muro recto. Se exporta como `IfcBuildingElementProxy` (tipo ARMARIO\_FIJO), porque IngeTrazo todavía no ofrece `IfcFurniture`, y sus frentes como `IfcDoor`. Actualice también el fichero de IngeTrazo junto con el plugin.

**Iconos y ficha de carpintería.** Todas las órdenes del menú tienen icono, y `LINEASAMURO` está justo antes de «Intercambio BIM». En la ficha de carpintería, la planta y el alzado se dibujan a la misma escala, sin solaparse, con las medidas al pie.

**Límite del IFC de IngeTrazo.** La referencia vigente es IngeTrazo 0.6.4.2,
con una planta por nombre y medición por eje/lado/losa. Las relaciones de huecos,
las fronteras de espacio y las capas de IfcWall siguen teniendo los límites
indicados en «Exportación a IngeTrazo e IFC». El contrato y el IGZ conservan
información que el escritor oficial puede no trasladar a IFC. Las propuestas
preparadas para el anfitrión no se consideran funciones ya publicadas.
Contraste las cantidades y relaciones en la aplicación que vaya a recibirlo.

## Recintos y superficies útiles

Un recinto (IfcSpace) se crea con un clic dentro de la estancia y sigue a los muros: si se mueve un muro, su contorno y su superficie se recalculan al regenerar.

**Ficha de recinto.** Al empezar RECINTO se abre una ficha para los recintos que se van a crear: nombre, número, uso, tipo (interior o exterior cubierto), altura libre, falso techo y nivel. La opción `D` la vuelve a abrir. Para cambiar un recinto existente, use `PROPIEDADESARQ` sobre su contorno o su rótulo.

**Clasificación normativa (desde la 1.21).** La ficha del recinto tiene un grupo con **una etiqueta por documento**: CTE DB SI (uso y ocupación), DB SUA 4 (alumbrado), DB SUA 9 (uso del recinto y unidad de uso accesible), DB HE, DB HE 3 (iluminación), DB HR (recinto protegido, habitable, de actividad…), DB HS 2, DB HS 3, DB HS 6 (radón) e ITC-BT-25 (puntos de utilización). Deje en «—» los que no apliquen. El botón **«Proponer según el uso (vivienda)»** rellena lo que se deduce del uso: un dormitorio es recinto protegido (DB HR), dormitorio en DB HS 3 y en la ITC-BT-25, habitable acondicionado (DB HE)… Revise la propuesta: en edificios que no son viviendas la clasificación depende de la actividad y la elige usted. Se guarda en el recinto, se cambia con `PROPIEDADESARQ` o con doble clic y se exporta en el grupo de propiedades `ARQ_ClasificacionCTE`. La clasificación **no comprueba el cumplimiento** de ninguna norma.

**Altura por envolvente y recinto por polilínea (desde la 1.25).** Si hay forjados, `RECINTO` calcula la altura libre por defecto: el suelo es la cara superior del forjado inferior y el techo, la cara inferior del forjado superior del nivel activo, o el falso techo si lo hay. Una cubierta inclinada sobre un forjado horizontal no recorta el recinto. Sin forjado superior se usa la altura de la ficha. La opción `Altura` fija una altura manual y `Envolvente` vuelve al cálculo. Los recintos anteriores conservan su altura manual. Si el forjado tiene huecos o no cubre todo el recinto, se calcula por zonas: la ficha muestra el límite superior, la altura libre **máxima** y el volumen neto exacto. La opción `Polilínea` dibuja el recinto punto a punto (puede ser cóncavo; sin arcos), con la longitud junto al cursor; Intro cierra, `Retroceder` quita el último punto y `Clic` vuelve a la detección por muros. Ese contorno sigue a la polilínea si se mueve o se editan sus vértices.

**RECINTO.** Haga clic dentro de una estancia cerrada por muros, particiones o pilares. Opciones:

| Opción | Efecto |
| --- | --- |
| `N` Nombre | Nombre del siguiente recinto; si no se da, se numeran (Recinto 1, 2…) |
| `A` Altura | Altura libre |
| `F` Falso techo | Altura libre bajo el falso techo; `0` vuelve a «hasta el forjado». Se exporta un IfcCovering de techo |
| `T` Tipo | Interior o exterior cubierto (terraza, balcón, porche, galería, tendedero) |
| `U` Uso | Uso de la estancia (texto) |

**PARTICIONVIRTUAL (desde la 1.29).** Separa dos recintos que no tienen muro entre ellos, como la cocina abierta y el salón. Se dibuja por puntos, como una polilínea, e `Intro` termina. Conviene que empiece y acabe sobre un muro, en su cara o en su eje: si se queda corta, no separa nada. RECINTO la usa como borde, y la suma de las superficies de los dos lados es exactamente la de la estancia completa. Es una línea de trazos en la capa `ARQ-PARTICIONES-VIRTUALES`, del nivel activo, y se edita con las órdenes de IngeCAD (pinzamientos, DESPLAZA…): los recintos se rehacen solos. No tiene volumen ni aparece en 3D. En la exportación viaja como límite de los recintos, porque IngeTrazo todavía no escribe `IfcVirtualElement` en el IFC.

El rótulo muestra el nombre y la superficie útil, y «(computa X)» cuando la superficie computable es distinta.

**SUPERFICIES** escribe el cuadro de superficies en la línea de órdenes y lo dibuja en la planta, con la esquina superior izquierda en el punto que se indique. El cuadro tiene las columnas Nº, Recinto, Uso, superficie útil, coeficiente, superficie computable, altura y habitable, los totales y el criterio de cómputo, y va en la capa ARQ-CUADROS. La opción A actualiza en su sitio el cuadro ya dibujado y T cambia la altura del texto (0,20 m a escala 1:100). La opción **P (Por planta)** agrupa los recintos por su planta (NIVELES), ordenadas por cota, con un subtotal por planta y una fila de **TOTAL EDIFICIO** al pie; es el mismo cuadro, sólo presentado por plantas (no recalcula nada). Dibujarlo se deshace en un paso. Aplica el Decreto 10/2019 de Extremadura (art. 2.3 y 2.4):

- **Superficie útil:** la cerrada por la cara interior de los cerramientos. No incluye tabiques ni puertas, ni pilares o conductos de más de 100 cm² de sección; los de hasta 100 cm² sí se cuentan.
- **Altura libre menor de 1,50 m:** no computa.
- **Espacio exterior cubierto** de 0,50 m de fondo o más: computa el 50 %; con menos fondo, nada.
- **Superficie útil habitable:** la de altura libre de al menos 2,50 m; en baños, aseos, vestíbulos, pasillos y distribuidores basta con 2,20 m (el tipo de estancia se reconoce por su uso o por su nombre, según las opciones generales).

El cuadro da la superficie útil interior, la de espacios exteriores al 50 %, la computable total y la habitable. Cada recinto exporta estos valores en el grupo de propiedades `ARQ_Recinto` del IFC.

**Normativa por defecto: Extremadura.** El cómputo de superficies aplica el Decreto 10/2019 de la Junta de Extremadura y, con él, que los armarios computan como superficie útil. La escalera interior, que el decreto descuenta, aún no se modela. La accesibilidad (Decreto 135/2018 de Extremadura, que remite al CTE DB-SUA para el interior de las viviendas) todavía no se comprueba.

## Leyenda de capas y materiales: LEYENDAARQ

**LEYENDAARQ** (abreviatura `LY`) dibuja en la planta, en el punto que se indique, una leyenda que explica qué representa cada capa `ARQ-` **con contenido** en el dibujo —con su **muestra de color**— y qué **materiales constructivos** hay en uso (los de los tipos de muro y del catálogo del dibujo, con su clase constructiva). Solo lista las capas que de verdad tienen entidades: no inventa capas vacías; lo que no interese se borra o se apaga. Va en la capa `ARQ-LEYENDA`, la opción A la actualiza en su sitio y T cambia la altura del texto; dibujarla se deshace en un paso. Es documentación derivada del propio dibujo: ahorra rotularla a mano y la mantiene al día.

## Cotas automáticas: COTAMUROS

`COTAMUROS` acota con dos clics:

- **A través de los muros.** Si la línea atraviesa muros, acota en cadena todas las caras, pilares y jambas que cruza.
- **Por fuera, junto a una fachada.** Si la línea va por fuera, paralela a una fachada y a menos de 3 m, acota las esquinas y los huecos de esa fachada. La línea de cota queda donde se dibujó.

Añade la cota total más allá de la cadena; la opción `O` la quita o la vuelve a poner. La opción `T` cambia la altura del texto (0,20 m a escala 1:100). La orden sigue pidiendo líneas hasta pulsar Intro, y cada línea se deshace en un paso.

Los puntos salen del mismo contorno que el modelo 3D, así que las cotas miden las caras reales. Son cotas normales de IngeCAD, que se editan con sus herramientas. Van en la capa `ARQ-COTAS` con el estilo `ARQ`: metros, dos decimales con coma y trazo oblicuo. No son asociativas: si se mueve un muro, hay que volver a acotar.

## Parcela: VERTPOLY

`VERTPOLY` (o `VERTICES`) es la herramienta de parcelario. Designe la polilínea cerrada de la parcela y, si quiere, las de sus colindantes (por ejemplo, las del DXF de la cartografía de la Sede del Catastro insertado en el dibujo). Se abre una ficha con:

- **Datos:** la polilínea que es la parcela (si se designaron varias), su referencia catastral, el sistema de referencia (ETRS89 / UTM 28 a 31, o REGCAN95 en Canarias) y la superficie catastral.
- **Tabla de vértices** (Nº, X, Y y lado al siguiente), editable. Se añaden y quitan vértices, se elige el vértice 1 y se invierte el sentido.
- **Figura** con la parcela (azul), la parcela catastral importada (naranja, a trazos), las colindantes (gris) y, en rojo, los vértices señalados.
- **Validación gráfica:** contorno cerrado y simple; superficie y perímetro; diferencia con la superficie catastral (aviso por encima del 10 %); superficie fuera de la parcela catastral y sin incluir; vértices que no coinciden con uno catastral y su desplazamiento; solapes con las colindantes (error) y holguras de hasta 0,50 m entre linderos (aviso).
- **GML de Catastro:** *Importar GML de Catastro…* lee el GML de parcela descargado de la Sede (referencia, superficie, sistema y contorno) para compararlo; *Usar la geometría catastral* copia ese contorno en la tabla; *Exportar GML de la parcela…* escribe el GML INSPIRE de parcela catastral (anillo exterior cerrado y en sentido antihorario, coordenadas completas) que se usa en una representación gráfica alternativa.

Al aceptar, la polilínea toma los vértices de la tabla y guarda referencia, sistema y superficie catastral; si se marca, se numeran los vértices y se coloca el cuadro de coordenadas en la capa `ARQ-COORD`, y las parcelas catastrales importadas se dibujan en `ARQ-CATASTRO`. Todo es un solo Deshacer. Sin ventana, VERTPOLY escribe el cuadro y la validación en la línea de órdenes. `-VERTPOLY` conserva el trazado punto a punto con listado. Las coordenadas son las del dibujo, en metros: para comparar con Catastro, el dibujo debe estar en las coordenadas UTM del sistema elegido.

## Curvas de nivel: CURVAS3D

`CURVAS3D` trabaja con las polilíneas de las curvas de nivel ya dibujadas. Desígnelas y se abre una ficha con:

- **Tabla de curvas** (Nº, capa, vértices y cota Z editable). Si todas tienen la misma cota, se proponen por orden; *Subir* y *Bajar* cambian el orden, y *Asignar cotas* aplica la cota de la primera curva y la equidistancia.
- **Perspectiva:** axonométrica (paralela) o cónica, la dirección desde la que se mira (azimut, 0 = este), la altura de la mirada, la exageración vertical y el zócalo (caja del terreno). La vista previa se actualiza con cada cambio.

Al aceptar, cada polilínea toma su cota, se rotula `Z=` en la capa `ARQ-CURVAS3D` y la perspectiva se dibuja en 2D a la derecha del plano, en la capa `ARQ-VISTA-TERRENO`, como ALZADOARQ coloca un alzado. Todo es un solo Deshacer. La perspectiva es una vista de alambre: no oculta las curvas que quedan detrás. `-CURVAS3D` conserva el trazado punto a punto.

## Utilidades: FORMATO y SOLAR

### Hoja a escala: FORMATO

`FORMATO` (alias `FP`) dibuja el contorno de una hoja de papel a la escala de impresión. Se abre una ficha con:

- **Escala 1:** (lista de escalas habituales o cualquier valor), **formato** A4, A3, A2, A1, A0 o **Personalizado** (ancho y alto en mm) y **orientación** vertical u horizontal. Al cambiar de formato se propone su orientación habitual (A4 vertical, las demás apaisadas).
- **Punto de inserción:** esquina inferior izquierda o centro de la hoja.
- **Recuadro de márgenes** de la UNE-EN ISO 5457 (20 mm a la izquierda para encuadernar y 10 mm en los demás lados) y **rótulo** «A3 · E 1:500» abajo a la derecha, ambos opcionales.
- La ficha muestra lo que ocupará la hoja en el dibujo (por ejemplo, un A3 a 1:500 son 210,00 × 148,50 m).

Después se indica el punto de inserción y el giro: la hoja sigue al ratón, y el giro se da con un segundo punto (por ejemplo, alineando la hoja con una calle) o escribiendo el ángulo; Intro la deja sin girar. Se pueden colocar varias hojas seguidas; Intro termina. Todo va a la capa `ARQ-FORMATO` y cada hoja es un paso de Deshacer. Sin la ficha, las opciones se cambian en la línea de órdenes: `Escala`, `Formato`, `Orientación`, `Referencia` (esquina o centro), `Márgenes`, `Texto` y `Diálogo`. La orden recuerda las últimas opciones en el dibujo.

### Levantamiento por triangulación: SOLAR

`SOLAR` (alias `SL`) dibuja la planta de un solar o de un edificio existente a partir de medidas con cinta:

1. **Línea base.** Designe una línea ya dibujada (su extremo más próximo al punto designado es **A**), o use `Nueva`: punto A, longitud y dirección (punto o ángulo; Intro = 0°). Una cruz marca A en la vista previa.
2. **Medidas.** Escriba la distancia medida de A al nuevo vértice y la de B. Se admiten operaciones (`2,5+3,10`) y la coma decimal. Si las medidas no pueden cerrar un triángulo, la orden lo dice y las vuelve a pedir.
3. **Lado.** Indique con el ratón a qué lado de A–B cae el vértice (la vista previa muestra el triángulo) o escriba `Izquierda` o `Derecha`.

Se dibujan los lados nuevos con su medida rotulada fuera del triángulo y legible, y la superficie del triángulo en su centro (`Superficie` lo activa o desactiva; `Altura` cambia la altura de los textos). La línea de órdenes informa de la superficie, de los tres ángulos y del total acumulado. Si un ángulo es menor de 20°, **avisa de que el triángulo es poco fiable** e indica cuánto movería el vértice un centímetro de error en la cinta.

- `1` y `2` **encadenan** el siguiente triángulo sobre los lados nuevos (A–C y C–B), sin designarlos.
- `Control` compara la distancia entre dos vértices con una **medida de control** tomada en obra (una diagonal no usada); admite 5 cm o el 1 % de la medida.
- `Deshacer` quita el último triángulo y lo descuenta del total.
- Intro, con la línea base pendiente, da la **superficie total** y pide un punto para rotularla (Intro otra vez: sin rótulo).

Todo va a la capa `ARQ-SOLAR`; cada triángulo es un paso de Deshacer. El cálculo no cambia el SCP del dibujo y trabaja en doble precisión, también con coordenadas UTM.

## Comprobaciones y reparación

Antes de exportar, ejecute `ARQVALIDAR`; si avisa de algo, `UNIONESARQ` suele repararlo.

`ARQVALIDAR` **localiza** las incidencias que señalan un elemento concreto (muro, pilar, hueco, cubierta, contorno): las **numera** al final del listado y, escribiendo `ARQVALIDAR N`, va a la incidencia N y **selecciona** su elemento en el dibujo (IngeCAD lo encuadra), para no tener que buscarlo a mano. Sigue siendo una lectura: no modifica nada.

**Interferencias (desde la 1.49.11).** `ARQVALIDAR` busca también elementos que ocupan el mismo sitio, con la geometría que se exporta (los muros ya recortados por los pilares). Dos elementos chocan si se solapan en planta (más de 1 mm²) y también en altura; tocarse no es un choque. Se revisan estos casos:

- un **pilar** que invade una puerta, una ventana o un hueco, o que se solapa con otro pilar, con un mueble o con una escalera;
- un **mueble** que invade un muro, otro mueble, una escalera o una puerta o ventana;
- una **escalera** que invade un muro o un hueco;
- un **forjado** que atraviesa una puerta, ventana o hueco, o que cruza una escalera: falta el hueco de forjado.

Cada interferencia dice los dos elementos, el área común en planta y su lado aproximado, y se localiza con `ARQVALIDAR N`, que selecciona los dos. El recuento sale en la primera línea. No se comparan muros entre sí (sus encuentros los resuelve el plugin), ni pilares con muros o forjados, ni recintos, cubiertas o armarios.

| Orden | Qué hace | ¿Modifica el dibujo? |
| --- | --- | --- |
| `ARQVALIDAR` | Cuenta muros, pilares, huecos, segmentos e interferencias y avisa de incidencias: líneas de contorno sin muro BIM (copiadas o movidas solas), contorno desactualizado, datos dañados, elementos que se solapan | No |
| `UNIONESARQ` | Lee el dibujo, da identidad nueva a las copias, actualiza los datos BIM desde la geometría CAD y regenera contornos, símbolos y recintos | Sí, en un paso de `Deshacer` |
| `DIAGNOSTICOARQ` | Lista los encuentros L, T y X entre ejes de muros | No |
| `ARQDIAG` | Muestra la versión cargada y el estado del plugin | No |

Que `ARQVALIDAR` no avise de nada no garantiza que el 3D o el IFC sean válidos: comprueba la integridad del dibujo y de sus datos, no la geometría final en IngeTrazo.

**Validación del IFC (desde la 1.49.11).** Para comprobar el fichero IFC final hay un programa aparte, `scripts/validar_ifc.py`, en el ZIP de fuentes. Usa IfcOpenShell, que no necesitan ni IngeCAD ni IngeTrazo (`pip install ifcopenshell`):

```bash
python scripts/validar_ifc.py casa.arqbim
```

Con el `.arqbim` que guarda EXPORTARBIM y las fuentes de IngeTrazo (variable `INGETRAZO_SRC`), genera el IFC como lo haría IngeTrazo y lo valida. También se puede validar un IFC ya hecho: `python scripts/validar_ifc.py casa.ifc --contrato casa.arqbim`. Comprueba:

- el esquema IFC y sus reglas;
- que no se repitan los identificadores (GlobalId);
- que cada elemento esté en una planta;
- que su geometría se construya, con los huecos restados;
- que su volumen coincida con sus cantidades y con el del modelo del plugin;
- que estén todos los elementos del modelo, con su clase.

Escribe un informe y termina con error si algo falla. Avisa, sin darlo por error, de los elementos sin tipo: el escritor de IngeTrazo no escribe tipos (IfcWallType…).

## Exportación a IngeTrazo e IFC

El modelo pasa a IngeTrazo como un fichero `.arqbim` que ya lleva la geometría 3D de cada elemento; IngeTrazo no la recalcula, solo la representa y la escribe en IFC.

**Comprobación antes de exportar.** `EXPORTARBIM` revisa antes el dibujo y busca:

- datos BIM ilegibles;
- elementos sin identidad o con la identidad de otro (una copia);
- puertas y ventanas sin muro;
- huecos que no caben en su muro o se solapan;
- medidas imposibles.

Si encuentra alguno, abre un cuadro con la lista. Al seleccionar un problema, sus elementos se resaltan en el dibujo. Usted decide entre exportar sin los elementos marcados o cancelar para corregirlos. `ARQVALIDAR` informa de lo mismo sin exportar.

1. En IngeCAD, ejecute `EXPORTARBIM` y elija dónde guardar el `.arqbim`. El dibujo debe estar en metros. Al terminar, el programa resume cuántos muros, pilares, puertas, ventanas, huecos y recintos ha exportado y el volumen construido.

   El aviso final depende de la versión de IngeTrazo que pueda comprobarse.
   Si no se dispone de ese dato, lo indica sin suponer una. En 0.6.4.1 se han
   comprobado las plantas por nombre y cantidades por su forma real. Las
   relaciones de huecos, las fronteras de espacio y ciertas clases siguen
   pendientes. Las capas del muro se conservan en el IGZ: su envío al IFC
   queda pendiente del validador publicado. Detalles en
   [R48: capacidades comprobadas](R48_CADENA_INGETRAZO_0641.md).
2. En IngeTrazo, use *Importar arquitectura IngeCAD (.arqbim)…*. Cada elemento llega como un grupo con su clase IFC, nombre, identificador estable (GlobalId), planta, material, tipo, propiedades, cantidades y huecos. La extensión comprueba que cada sólido sea estanco y que su volumen coincida con el exportado; si algo falla, lo explica en un diálogo.
3. Guarde en IGZ: la definición arquitectónica completa viaja dentro del archivo y se conserva al volver a abrirlo.
4. Exporte a IFC desde IngeTrazo.

**Datos del contrato y límites de su IFC.** La tabla describe las clases
previstas y los datos del `.arqbim`; el escritor IFC oficial no conserva todos
ellos. Compruebe los límites indicados debajo, especialmente los huecos.

| Elemento | Clase declarada | Datos del contrato |
| --- | --- | --- |
| Muro | IfcWall | Longitud (desarrollada si es curvo), altura, espesor, volumen; capas del tipo; si es exterior (calculado) |
| Pilar | IfcColumn | Sección, perfil metálico y masa |
| Hueco | IfcOpeningElement | Vacío en su muro o forjado, con su tipo (hueco pasante o nicho) y sus medidas: ancho, alto y fondo (espesor del muro o canto del forjado); en un forjado no rectangular, su área |
| Puerta / ventana | IfcDoor / IfcWindow | Rellena su hueco; tipo de apertura; paso libre DB-SUA; piezas (marco, hojas, vidrio, alféizar) con su material |
| Recinto | IfcSpace | Superficie útil y computable, si es habitable, usos |
| Falso techo | IfcCovering | Placa de 15 mm bajo el techo del recinto |

**Estado vigente — IngeTrazo 0.6.4.2.** Escribe una planta por nombre de
planta y mide muros por eje/lado y forjados por losa. Las capas de material de
IfcWall se conservan en IGZ, pero el validador del escritor oficial aún las
rechaza para IFC. Las relaciones de huecos (`IfcOpeningElement`, `RelVoids` y
`RelFills`) y las fronteras de espacio siguen pendientes. Las clases no
admitidas, como ciertas piezas de mobiliario o pluviales, usan proxy explícito.
La comparación del contrato con el metrado nativo y el IFC permite detectar
diferencias; un archivo sin errores EXPRESS no acredita su aptitud para cálculo.
Las propuestas aisladas se distinguen del escritor oficial en el registro.
La extensión valida el contrato antes de importarlo. Las coordenadas muy alejadas
del origen siguen la regla de desplazamiento de IngeTrazo, con aviso.

**Volver a importar (desde la 1.20).** Si cambia el plano en IngeCAD, exporte de nuevo el `.arqbim` y vuelva a abrirlo en IngeTrazo: el modelo se **actualiza** en lugar de duplicarse. Los elementos se reconocen por su identificador BIM; los cambiados se sustituyen, los nuevos se añaden y los borrados se retiran, todo en un solo `Deshacer`. Tenga instalada en la carpeta de plugins de IngeTrazo la carpeta `arquitectura_ingetrazo`. Los modelos importados con versiones anteriores no se actualizan solos: bórrelos antes de la primera reimportación.

**Cambiar tipos desde IngeTrazo (desde la 1.30).** IngeTrazo puede proponer cambios, pero el edificio sigue definiéndose en IngeCAD:

1. En IngeTrazo, seleccione un muro, una puerta, una ventana o un armario importado. El panel **Propiedades de Arquitectura** muestra su clase, su tipo y sus medidas. Al seleccionar un muro, puede elegir también sus huecos.
2. Cambie el tipo, la apertura, las hojas, los materiales o los perfiles: el elemento se regenera al momento con el mismo código del plugin, en un solo `Deshacer` de IngeTrazo.
3. Los cambios que alteran la planta, como el espesor del muro, el tamaño o la posición de un hueco, la altura o la categoría, quedan **pendientes**: el modelo conserva la geometría anterior y el panel lo avisa. Se resuelven al volver a IngeCAD, que recalcula encuentros y recintos.
4. **Guardar como tipo** añade el tipo al catálogo propuesto.
5. **Exportar cambios a IngeCAD** escribe un fichero `.arqcambios` con lo propuesto.
6. En IngeCAD, `SINCRONIZARARQ` lee ese fichero y comprueba que el dibujo es el mismo. Si algo ha cambiado también en IngeCAD, lo muestra como **conflicto** y usted decide, elemento por elemento, qué conservar; por defecto se conserva lo de IngeCAD. Un dibujo distinto se rechaza. Todo se comprueba antes en una copia y se aplica en un solo `Deshacer`.
7. Exporte de nuevo con `EXPORTARBIM` y reimporte: los dos programas quedan iguales.

Para poder editarlos, los modelos exportados con versiones anteriores deben exportarse de nuevo. Los movimientos o ediciones libres hechos con otras herramientas de IngeTrazo no vuelven a IngeCAD.

## Niveles y forjados

`NIVELES` abre el catálogo de plantas (nombre y elevación en metros) y permite elegir el **nivel activo**, que reciben los muros, pilares y forjados nuevos. La primera vez que se confirma, los elementos sin vínculo pasan al nivel más próximo a cota cero sin cambiar sus cotas ni sus identificadores (en empate, a la elevación inferior); abrir o leer un dibujo no lo cambia. `NIVELES MIGRAR` hace esa asignación sin diálogo. Renombrar un nivel conserva su identidad; cambiar su elevación desplaza los elementos asociados. No se puede eliminar una planta que tenga elementos. El nivel activo no oculta las demás plantas. `NIVELASIGNAR` pasa la selección a otro nivel, conservando su cota absoluta o alineándola con el nivel; las puertas siguen a su muro.

**Cota de un nivel.** La elevación de cada nivel es la **cara superior de su forjado estructural**, con el criterio habitual de los programas de cálculo de estructuras y de energía: la altura de planta es la distancia entre las caras superiores de los forjados de dos plantas seguidas. El forjado o la solera de un nivel queda por debajo de su cota (por ejemplo, una solera de 0,40 m en «Planta baja» va de −0,40 a 0,00), y los muros, pilares y recintos arrancan en ella. Los solados no se modelan: la cota no es la del suelo terminado.

**Espesor genérico del forjado.** En la ficha de NIVELES, con una planta seleccionada y sin forjado real elegido, el campo «Espesor genérico del forjado» guarda el espesor del forjado de esa planta (su cara superior es la cota de la planta). La figura acota con él la cara inferior y la altura libre, indicando que es genérico, y FORJADO lo propone como espesor inicial cuando esa planta es la activa. Con un forjado real elegido, el mismo campo cambia el espesor de ese forjado. `-NIVELES` lo pide al crear o editar una planta (0 = sin definir).

`FORJADO` crea un forjado **horizontal**: indique nombre, material, espesor y desfase de la **cara superior** respecto al nivel activo (el espesor crece hacia abajo). Dibuje el contorno en planta y pulse Intro; con la opción `Hueco` dibuje cada hueco y ciérrelo con Intro; otro Intro confirma todo. Esc cancela; `Retroceder` o `U` quita el último punto. Se admiten contornos cóncavos con huecos interiores que no se corten. `HUECOFORJADO` añade un hueco a un forjado existente. Desde la 1.34 cada forjado tiene clase: forjado entre plantas (se exporta como IfcSlab FLOOR), solera apoyada en el terreno (BASESLAB, exterior y en contacto con el terreno) o cubierta plana (ROOF, exterior); se elige en la ficha o, antes del primer punto, con las opciones Forjado, Solera o Cubierta. Las propiedades (nombre, material, clase, espesor, desfase, quitar huecos) se cambian con `PROPIEDADESARQ`. El sombreado del forjado guarda su contorno real: no lo borre como si fuera auxiliar. FORJADO sigue siendo horizontal; la cubierta inclinada se crea con CUBIERTAARQ. El falso techo se define en el recinto y se representa y exporta desde ese límite superior. Desde la 1.49.01 la ficha de FORJADO se abre con los valores de PARAMETROSARQ > Forjados, y CUBIERTAARQ crea la cubierta plana o inclinada según PARAMETROSARQ > Cubiertas.

Con niveles o forjados, el intercambio usa `.arqbim` v3 y necesita la extensión de IngeTrazo actualizada. IngeTrazo conserva niveles e identificadores en IGZ. Su escritor IFC vigente crea una planta por nombre; las relaciones de huecos siguen pendientes y deben verificarse aparte.

## Ejes estructurales (rejillas) y carpintería curva

**EJES** (o `REJILLA`) dibuja la malla de ejes de una vez: origen, ángulo y separaciones en cada dirección, como lista o en la forma `3x5,40 4,20` (tres vanos de 5,40 y uno de 4,20). Una dirección se numera (1, 2, 3…) y la otra con letras mayúsculas, saltando I, O y Ñ; después de Z siguen AA, AB… Admite prefijo y sufijo. Los ejes sobresalen del contorno, llevan burbuja (círculo o hexágono) con su identificador en uno o ambos extremos y van en la capa `ARQ-EJES`, en trazo y punto gris fino. La opción «Suelto» crea un eje por dos puntos. Se acotan solos (cadena y total) y las cotas se regeneran al mover un eje.

**Ficha de la rejilla (desde la 1.22.2).** Indique primero cuántos ejes hay en X y en Y; aparece una tabla con la distancia de cada vano, que puede ser distinta en cada uno, con el total de cada dirección y el botón «Todas iguales». Al aceptar, la malla completa sigue al cursor: pulse el punto de inserción (con referencias a objetos o escribiendo coordenadas) y, si lo desea, dé el giro. En `EDITAREJE`, la opción «Separaciones» cambia la distancia de un vano y desplaza los ejes siguientes junto con sus pilares, en un solo `Deshacer`.

**EDITARCOTA (desde la 1.48.45)** edita una sola **cota** de la rejilla: designe los dos ejes contiguos que la limitan, teclee la nueva separación en metros y elija **a qué lado** afecta el cambio: `Siguiente` mueve el eje posterior y los que le siguen (el valor por defecto), `Anterior` mueve el eje anterior y los previos hacia el otro lado, y `Repartir` mantiene fijos los dos extremos de la rejilla y reparte el cambio entre los demás vanos. Todo en un solo `Deshacer`, con burbujas, ejes y cotas regeneradas. **BORRARREJILLA (desde la 1.48.45)** borra la rejilla completa de una vez, sin designar eje por eje: retira todas las entidades de la capa `ARQ-EJES` en un solo `Deshacer`, sin tocar otras capas ni los pilares (que están en su propia capa). Si hay varias rejillas, designe un eje de la que quiere borrar o elija «Todas». Si la única rejilla está bloqueada, la orden informa y termina sin modificarla.

**EDITAREJE** mueve un eje, cambia sus extremos y su burbuja o renumera desde él. **PILARESENEJES** coloca pilares de la sección elegida en todas las intersecciones o en las de una zona, en un solo `Deshacer`. Un pilar colocado en una intersección guarda su **marca** (por ejemplo `B-3`), que se ve en su ficha y se exporta; al mover el eje, sus pilares lo siguen. Si mueve ejes con órdenes genéricas de IngeCAD y algún pilar no los sigue, `ACTUALIZAEJES` los pone al día. IngeTrazo no admite todavía rejillas en el IFC: viajan como datos en el `.arqbim` y la marca del pilar aparece en su nombre (`[B-3]`).

**Carpintería en muros curvos.** La ficha de carpintería permite elegir **plana** (en la cuerda entre las jambas) o **curva**: la ventana fija, la ventana corredera y la puerta corredera siguen el arco del muro, con el mismo facetado en planta y en 3D. Las puertas y ventanas abatibles curvas no se admiten (aviso). El ancho y la posición se miden sobre el arco, por el eje o por una cara. La posición en el espesor admite también **«a distancia»**: un retranqueo desde la cara de apertura o la opuesta, que debe caber en el espesor. `CURVAMURO` conserva las carpinterías y su posición. El IFC de IngeTrazo todavía no conserva las dimensiones ni las relaciones de los huecos curvos.

## Referencia rápida de órdenes

`AYUDAARQ` abre un cuadro con todas las órdenes agrupadas por tema, un buscador y, al elegir una orden, sus opciones. Si no hay ventana, escribe la misma lista, ordenada, en la línea de órdenes.

<!-- INICIO_INVENTARIO_ORDENES -->

Esta tabla se genera desde las especificaciones cargadas en IngeCAD.
«Menú + barra», «Menú» y «Línea» indican el acceso real de cada perfil.
«—» significa que la orden solo informa de que ese perfil no la ofrece.
Las órdenes heredadas conservan las limitaciones que detalla AYUDAARQ.
Los tres modos se ofrecen en Opciones generales; IFC y comprobaciones normativas siguen siendo experimentales.

| Orden | Alias | Planos 2D | Modelo BIM | Modelo Térmico |
| --- | --- | --- | --- | --- |
| `-ALZADOARQ` |  | Línea | Línea | Línea |
| `-ALZADOSRECINTO` |  | Línea | Línea | Línea |
| `-ARMARIOBIM` |  | Línea | Línea | Línea |
| `-ARQDIAG` |  | Línea | Línea | Línea |
| `-ARQIMPORTAPLANTAGEN` |  | — | Línea | Línea |
| `-AYUDAARQ` |  | Línea | Línea | Línea |
| `-BIBLIOTECAHE` |  | — | — | Línea |
| `-BLOQUE` |  | Línea | Línea | Línea |
| `-CARPINTERIA` |  | Línea | Línea | Línea |
| `-CUBCSV` |  | Línea | Línea | Línea |
| `-CUBEDIT` |  | Línea | Línea | Línea |
| `-CUBIERTAARQ` |  | Línea | Línea | Línea |
| `-CUMPLIMIENTOCTE` |  | — | — | Línea |
| `-CURVAS3D` |  | Línea | Línea | Línea |
| `-EDITARARQ` |  | Línea | Línea | Línea |
| `-EDITAREJE` |  | Línea | Línea | Línea |
| `-EJES` |  | Línea | Línea | Línea |
| `-ESCALERAARQ` |  | Línea | Línea | Línea |
| `-ESTRUCTURACUBIERTA` |  | — | Línea | Línea |
| `-ESTRUCTURAVERIFICAR` |  | — | — | Línea |
| `-EXPORTARBIM` |  | — | Línea | Línea |
| `-FORJADO` |  | Línea | Línea | Línea |
| `-HEGLOBAL` |  | — | — | Línea |
| `-HUECOARQ` |  | Línea | Línea | Línea |
| `-LINEASAMURO` |  | Línea | Línea | Línea |
| `-MEMORIACARP` |  | Línea | Línea | Línea |
| `-MURO` |  | Línea | Línea | Línea |
| `-NIVELASIGNAR` |  | Línea | Línea | Línea |
| `-NIVELES` |  | Línea | Línea | Línea |
| `-PARAMETROSARQ` |  | Línea | Línea | Línea |
| `-PERSPECTIVAARQ` |  | Línea | Línea | Línea |
| `-PILAR` |  | Línea | Línea | Línea |
| `-PILARESENEJES` |  | Línea | Línea | Línea |
| `-PLUVIALCUBIERTA` |  | Línea | Línea | Línea |
| `-PROPIEDADESARQ` |  | Línea | Línea | Línea |
| `-PROYECTOARQ` |  | — | — | Línea |
| `-PUERTAARQ` |  | Línea | Línea | Línea |
| `-RECINTO` |  | Línea | Línea | Línea |
| `-REJILLA` |  | Línea | Línea | Línea |
| `-SECCIONARQ` |  | Línea | Línea | Línea |
| `-SINCRONIZARARQ` |  | — | Línea | Línea |
| `-TIPOLOGIAS` |  | Línea | Línea | Línea |
| `-TIPOSMURO` |  | Línea | Línea | Línea |
| `-USOSARQ` |  | — | — | Línea |
| `-VENTANAARQ` |  | Línea | Línea | Línea |
| `-VERTICES` |  | Línea | Línea | Línea |
| `-VERTPOLY` |  | Línea | Línea | Línea |
| `-VISTASARQ` |  | Línea | Línea | Línea |
| `ACTUALIZAEJES` |  | Menú | Menú | Menú |
| `ALZADOARQ` | AZ | Menú | Menú | Menú |
| `ALZADOSRECINTO` |  | Menú | Menú | Menú |
| `ARMARIO` |  | Línea | Línea | Línea |
| `ARMARIOBIM` |  | Menú + barra | Menú + barra | Menú + barra |
| `ARQDIAG` |  | Menú | Menú | Menú |
| `ARQIMPORTAPLANTAGEN` |  | — | Menú | Menú |
| `ARQVALIDAR` | AV | Menú + barra | Menú + barra | Menú + barra |
| `AYUDAARQ` |  | Menú | Menú | Menú |
| `BIBLIOTECAHE` |  | — | — | Menú |
| `BLOQUE` |  | Menú | Menú | Menú |
| `BORRARREJILLA` |  | Menú | Menú | Menú |
| `BORRATRAMO` |  | Menú | Menú | Menú |
| `CAPASARQ` |  | Menú | Menú | Menú |
| `CAPASAUTO` |  | Menú | Menú | Menú |
| `CARAEXTERIOR` |  | — | — | Menú |
| `CARPINTERIA` | CA | Menú + barra | Menú + barra | Menú + barra |
| `CATALOGOEC` |  | — | — | Menú |
| `COTAMUROS` | CT | Menú + barra | Menú + barra | Menú + barra |
| `CREARSIMILARARQ` |  | Menú + barra | Menú + barra | Menú + barra |
| `CUBCSV` |  | Menú | Menú | Menú |
| `CUBEDIT` |  | Menú | Menú | Menú |
| `CUBIERTAARQ` | CU | Menú + barra | Menú + barra | Menú + barra |
| `CUMPLIMIENTOCTE` |  | — | — | Menú |
| `CURVAMURO` | CM | Menú | Menú | Menú |
| `CURVAS3D` |  | Menú | Menú | Menú |
| `DEFENSA` |  | Menú | Menú | Menú |
| `DIAGNOSTICOARQ` |  | Menú | Menú | Menú |
| `DIVIDEMURO` | DM | Menú | Menú | Menú |
| `EDITARARQ` | EA | Menú | Menú | Menú |
| `EDITARCOTA` |  | Menú | Menú | Menú |
| `EDITAREJE` |  | Menú | Menú | Menú |
| `EJES` |  | Menú | Menú | Menú |
| `ELEMENTOS` |  | Línea | Línea | Línea |
| `ESCALERAARQ` |  | Menú | Menú | Menú |
| `ESTIRAMURO` | EM | Menú + barra | Menú + barra | Menú + barra |
| `ESTRUCTURACUBIERTA` |  | — | Menú | Menú |
| `ESTRUCTURAVERIFICAR` |  | — | — | Menú |
| `EXPORTARBIM` | EB | — | Menú + barra | Menú + barra |
| `FASEARQ` |  | Menú | Menú | Menú |
| `FORJADO` | FO | Menú + barra | Menú + barra | Menú + barra |
| `FORMATO` | FP | Menú | Menú | Menú |
| `HEGLOBAL` |  | — | — | Menú |
| `HIPERVINCULO` |  | Línea | Línea | Línea |
| `HUECOARQ` | HU | Línea | Línea | Línea |
| `HUECOFORJADO` |  | Menú | Menú | Menú |
| `LEYENDAARQ` | LY | Menú + barra | Menú + barra | Menú + barra |
| `LINEASAMURO` | LM | Menú + barra | Menú + barra | Menú + barra |
| `LISTATEXTOS` |  | Línea | Línea | Línea |
| `MEMORIACARP` |  | Menú | Menú | Menú |
| `MOVERCARP` |  | Menú | Menú | Menú |
| `MURO` | MU | Menú + barra | Menú + barra | Menú + barra |
| `MUROCURVO` | MC | Menú + barra | Menú + barra | Menú + barra |
| `MUROPARALELO` | MP | Menú + barra | Menú + barra | Menú + barra |
| `NIVELASIGNAR` |  | Menú | Menú | Menú |
| `NIVELES` | NI | Menú | Menú | Menú |
| `PARAMETROSARQ` |  | Menú | Menú | Menú |
| `PARTEMURO` | PM | Menú | Menú | Menú |
| `PARTICIONVIRTUAL` | PV | Menú | Menú | Menú |
| `PERSPECTIVAARQ` |  | Menú | Menú | Menú |
| `PILAR` | PI | Menú + barra | Menú + barra | Menú + barra |
| `PILARESENEJES` |  | Menú | Menú | Menú |
| `PIVOTAMURO` |  | Menú | Menú | Menú |
| `PLUVIALCUBIERTA` |  | Menú | Menú | Menú |
| `PROPIEDADESARQ` |  | Menú + barra | Menú + barra | Menú + barra |
| `PROYECTOARQ` |  | — | — | Menú |
| `PUERTAARQ` | PT | Línea | Línea | Línea |
| `RECINTO` | RC | Menú + barra | Menú + barra | Menú + barra |
| `REJILLA` |  | Línea | Línea | Línea |
| `SECCIONARQ` | SX | Menú | Menú | Menú |
| `SELATRIB` |  | Línea | Línea | Línea |
| `SINCRONIZARARQ` |  | — | Menú | Menú |
| `SOLAR` | SL | Menú | Menú | Menú |
| `SUPERFICIES` | SU | Menú + barra | Menú + barra | Menú + barra |
| `TIPOLOGIAS` |  | Menú | Menú | Menú |
| `TIPOSMURO` | TM | Menú | Menú | Menú |
| `UNIONESARQ` | UA | Menú + barra | Menú + barra | Menú + barra |
| `UNIRMURO` |  | Menú | Menú | Menú |
| `URL` |  | Línea | Línea | Línea |
| `USOSARQ` |  | — | — | Menú |
| `VENTANAARQ` |  | Línea | Línea | Línea |
| `VERTICES` |  | Línea | Línea | Línea |
| `VERTPOLY` |  | Menú | Menú | Menú |
| `VISTAFASESARQ` |  | Menú | Menú | Menú |
| `VISTASARQ` |  | Menú | Menú | Menú |

**Catálogo actual:** 138 entradas (127 físicas y 11 ayudas solo 2D).

**Parámetros iniciales de dibujo (m):** puerta 0,90 × 2,10; ventana 1,20 × 1,20, antepecho 0,90. LINEASAMURO conserva sus valores iniciales propios de conversión.

**Variantes textuales disponibles (perfil Térmico):** `-ALZADOARQ`, `-ALZADOSRECINTO`, `-ARMARIOBIM`, `-ARQDIAG`, `-ARQIMPORTAPLANTAGEN`, `-AYUDAARQ`, `-BIBLIOTECAHE`, `-BLOQUE`, `-CARPINTERIA`, `-CUBCSV`, `-CUBEDIT`, `-CUBIERTAARQ`, `-CUMPLIMIENTOCTE`, `-CURVAS3D`, `-EDITARARQ`, `-EDITAREJE`, `-EJES`, `-ESCALERAARQ`, `-ESTRUCTURACUBIERTA`, `-ESTRUCTURAVERIFICAR`, `-EXPORTARBIM`, `-FORJADO`, `-HEGLOBAL`, `-HUECOARQ`, `-LINEASAMURO`, `-MEMORIACARP`, `-MURO`, `-NIVELASIGNAR`, `-NIVELES`, `-PARAMETROSARQ`, `-PERSPECTIVAARQ`, `-PILAR`, `-PILARESENEJES`, `-PLUVIALCUBIERTA`, `-PROPIEDADESARQ`, `-PROYECTOARQ`, `-PUERTAARQ`, `-RECINTO`, `-REJILLA`, `-SECCIONARQ`, `-SINCRONIZARARQ`, `-TIPOLOGIAS`, `-TIPOSMURO`, `-USOSARQ`, `-VENTANAARQ`, `-VERTICES`, `-VERTPOLY`, `-VISTASARQ`.

<!-- FIN_INVENTARIO_ORDENES -->

**Favoritos, recientes y colocación continua.** La ficha de `BLOQUE` permite
filtrar por Catálogo completo, Favoritos o Tipos recientes. Marque el botón
«Favorita» junto al tipo; los recientes se ordenan por la última inserción
correcta, con un máximo de doce. Son preferencias locales: guardan solo el
tipo de catálogo y no transportan medidas, planta, posición ni identidades del
dibujo. No añaden Deshacer al documento. Los filtros reutilizan las miniaturas.

Active «Colocación continua» en la ficha, o escriba `Repetir` en `BLOQUE` o
`-BLOQUE`, para colocar varias piezas hasta terminar con Intro/Esc. Cada
inserción tiene identidad propia y su propio Deshacer. El modo inicial sigue
siendo una pieza. `Ultimo` elige el último tipo insertado y sus medidas de
partida; conserva la planta, el giro y la altura de montaje actuales. No copia
la posición de una pieza anterior. La ficha de edición conserva sus controles
breves y no abre la galería. Véase [alcance y límites](USABILIDAD_ETAPA4.md).

**Biblioteca de amueblado — Planos 2D.** `BLOQUE` ofrece
el catálogo genérico cuyo recuento vigente se genera en el inventario, con galería de miniaturas, búsqueda,
medidas, alto, planta y cuatro esquinas de inserción en el suelo
(posterior izquierda por defecto). El aspa roja marca la inserción en la imagen,
sin dibujarla en el documento. El montaje del cuerpo se mide sobre el suelo.
Los muebles de cocina incluyen puertas y tiradores frontales físicos.
Una miniatura con datos geométricos incompletos muestra «Geometría no disponible»;
no representa una pieza válida ni modifica su dibujo.
Se rehacen también las 27 piezas previas.
`-BLOQUE` comparte catálogo y validación por texto, sin cuadros de diálogo. La opción `Punto` recibe nombres completos como «posterior izquierda». Para cambiar de tipo también se admite su nombre visible o su identificador en mayúsculas.
Cada pieza sigue siendo un bloque CAD nativo en ARQ-MOBILIARIO, editable con
las órdenes de IngeCAD y con identidad propia. `Recinto` permite amueblar por
uso sin ocupar límites, otras piezas ni reservas conservadoras de puertas,
en un Deshacer, informando de las que no caben. Los muebles físicos generan
sólidos para alzados, secciones y contrato desde
la misma definición. En IngeTrazo usan proxy explícito con su clase declarada
conservada; IFC sigue experimental. Las ayudas solo 2D no se extruyen.
Consulte [el manual R49](r49/MANUAL_R49.md) y [la ampliación R52](r52/MANUAL_R52.md).

**Órdenes heredadas.** Desde la 1.49.13, VERTPOLY y CURVAS3D tienen ficha y están en el submenú «Utilidades»; sus flujos punto a punto siguen como `-VERTPOLY` y `-CURVAS3D`. Desde la 1.49.07 ya no existen PUERTA, VENTANA, ESCALERA ni TRAMA heredadas, y desde la 1.49.09 tampoco CAMARA ni SUPERFICIE (la superficie útil de los recintos la da SUPERFICIES): las carpinterías se dibujan con CARPINTERIA, y las tramas con el HATCH de IngeCAD. ARMARIO, LISTATEXTOS, SELATRIB, ELEMENTOS e HIPERVINCULO/URL siguen registradas por texto, con las limitaciones que indica AYUDAARQ; no se ofrecen como funciones BIM completas. Para el modelo BIM use las órdenes del inventario.

**Propuesta R50 sobre 1.48.47-dev.** Con IngeTrazo 0.6.4.2, el perfil Modelo BIM
permite comparar el contrato con el metrado nativo, seleccionar por GlobalId y
guardar cantidades e incidencias como CSV. La ficha exporta la escena a USDZ
mediante el escritor nativo, con protección ante el límite de ocultos anidados.
Son funciones de desarrollo BIM: Planos 2D y los datos del modelo no cambian.
La comparación no corrige el IFC ni acredita sus relaciones pendientes.
Consulte [el manual R50](r50/MANUAL_R50.md).

En **Planos 2D**, `PLUVIALCUBIERTA` dibuja la red y permite editar su
representación. Los campos de dimensionado por intensidad y pendiente, el cuadro con
datos hidráulicos y el CSV hidráulico se ofrecen en **Modelo BIM**. `CUBCSV` exporta superficies
de cubierta y es una orden distinta. Cambiar de perfil no altera ni borra la red.

## Limitaciones conocidas

Estas son las limitaciones conocidas de la versión 1.49.19-dev; cada versión actualiza esta lista.

- **Plataforma:** las pruebas automáticas se ejecutan en Linux con la última versión oficial de IngeCAD y de IngeTrazo, con pruebas sin ventana y recorridos en ventana nativa que se identifican en cada entrega. La cadena de esta versión usa IngeCAD 0.8.0 e IngeTrazo 0.6.5.1; no se ensayan versiones anteriores.
- **Muros curvos:** cada muro llega como mucho a 350° (un muro redondo son dos o más). La elección automática de cara de MURO y ESTIRAMURO hasta una cara curva solo conocen muros rectos: con un muro curvo, elija la cara a mano. DIVIDEMURO divide el arco entre los dos puntos designados; para dividir un arco entero, designe sus dos extremos.
- **Carpinterías:** en muros curvos se admiten modelos planos y, curvos, la ventana fija, la ventana corredera y la puerta corredera; las oscilobatientes son siempre planas. Faltan el catálogo de modelos, los lucernarios y borrar la carpintería dejando el vano. MEMORIACARP no da todavía una U con puente térmico lineal (ψ): es una estimación, no una certificación.
- **LINEASAMURO:** los huecos en muros curvos necesitan jambas radiales y se convierten con carpintería plana; no se leen los de menos de 0,30 m ni los de más de 2,40 m de arco. Un anillo con huecos se reparte en varios muros, cortando siempre en muro macizo. Dos arcos concéntricos de más de media circunferencia siguen dándose como dos muros. En las medianeras, revise el espesor cuando LINEASAMURO avise de un empate.
- **Recintos:** se miden por las caras interiores de muros y particiones. En modo automático, el volumen integra las distintas alturas bajo forjados horizontales parciales y sus huecos; la altura mostrada es la máxima libre. Sin límite superior se usa la altura manual, y el modo manual conserva la indicada. Este cálculo no resuelve techos inclinados ni un elemento independiente de falso techo; las escaleras no se descuentan todavía.
- **Edificio:** la planta múltiple (NIVELES), los forjados (FORJADO), las barandillas (DEFENSA) y las escaleras BIM (ESCALERAARQ) ya existen. SUPERFICIES no descuenta todavía la escalera del recinto ni comprueba sobre ella el Decreto 10/2019. Las cotas de COTAMUROS no son asociativas: si se mueve un muro, hay que volver a acotar. Una simetría de un muro respecto de su propio eje no cambia su lado; para eso use la cara (I o F5) o su ficha.
- **Fases de reforma:** los encuentros de muros se resuelven con todos los muros, también en el estado reformado (ver el capítulo «Fases de reforma»).
- **Utilidades:** VERTPOLY no descarga la cartografía de Catastro; se importa el GML de parcela que se descarga de la Sede. Las parcelas con arcos se descomponen antes en lados rectos. La perspectiva de CURVAS3D es de alambre (sin ocultación).
- **IFC con IngeTrazo oficial:** ver *Exportación a IngeTrazo e IFC*.

## Protección de archivos y del catálogo de niveles

Los contratos .arqbim y los JSON de catálogos se guardan mediante un temporal
propio y sustitución atómica; un fallo no trunca el archivo anterior. Los CSV
conservan su codificación. Los JSON se escriben en UTF-8 sin BOM.

Si ARQVALIDAR detecta un catálogo de niveles corrupto, informa una sola incidencia
del documento. Las comprobaciones que necesitan elevaciones fiables quedan
pendientes. EXPORTARBIM cancela antes de escribir y -EXPORTARBIM termina antes
de pedir ruta: no se ofrece omitir entidades ni se inventan alturas. Restaure
una copia válida del catálogo o del dibujo antes de exportar. No hay reparación
automática ni cambios del modelo al diagnosticar.

## Mobiliario: anclajes, sillas y módulos

El punto de inserción se elige entre cuatro esquinas del suelo, con preferencia
por la posterior izquierda. La ficha y la línea comparten ese valor por defecto.
El aspa roja de la miniatura señala el punto de inserción.

Las sillas miran hacia fuera en las mesas rectangulares, redondas y ovaladas;
respaldo y soporte siguen el marco del asiento en planta y en 3D. Las miniaturas
anteriores se regeneran una vez al actualizar para mostrar este cambio.

Módulos se ofrece según la capacidad de la pieza: los muebles con frente admiten
hasta 12 por lado; librerías y estanterías, 24; mesas de ordenadores y racks de
bobinas, 4. Al cambiar de tipo, el control actualiza su máximo y cantidad de
partida. -BLOQUE usa el mismo validador e informa si la pieza no admite módulos.
La edición mediante órdenes nativas conserva la identidad y la planta, y el
contrato vuelve a su estado anterior al deshacer una simetría.

## Diagnóstico de datos recuperables

ARQDIAG incluye las incidencias recuperables recientes de la sesión, con su
operación, entidad o identificador, tipo de error y ubicación. Permite copiar
el informe para reproducir el problema. El diario conserva un máximo de 64
avisos y no se guarda en el dibujo. Los avisos de una entidad se filtran por
el dibujo activo; los cálculos sin entidad se identifican como avisos de sesión.

La reorganización interna mantiene las órdenes, sus opciones, los perfiles y
el agrupamiento de Deshacer/Rehacer. No exige convertir archivos ni cambiar
la forma de dibujar. Véase docs/AUDITORIA3_PARTE7.md para los detalles técnicos.

## Recintos, diagnóstico y planos PDF

Las superficies de las estancias se miden por las caras interiores de los muros
y particiones físicos. Las particiones virtuales dividen el espacio sin espesor.
ARQDIAG cuenta también mobiliario, cubiertas inclinadas y vistas fuente por planta,
sin sumar las piezas de su representación.

En IngeTrazo, al mover una partición virtual importada se actualizan sus recintos
asociativos, áreas y volúmenes. Deshacer/Rehacer conserva la identidad y no añade
un paso extra. El IGZ guarda el resultado. Si el límite no permite un cálculo
válido, se mantienen los últimos recintos válidos y se avisa de actualización
pendiente; revise la ayuda o deshaga el movimiento. Para archivos exportados sin
los criterios de cálculo actuales, se pide reexportar desde el editor. El retorno
de la geometría virtual mediante .arqcambios no está incluido.

Para imprimir cada planta, utilice los estados nativos de sus capas, papel A3,
unidades en metros y escala 1:50; las vistas del ejemplo se imprimen a 1:100.
La tabla nativa monochrome.ctb ayuda a que cotas y textos de colores se lean sobre papel blanco. El recorrido
de prueba entrega plantas, alzado, sección y memoria mediante el diálogo y el
selector de archivos reales. Detalles en docs/AUDITORIA3_CIERRE.md.

## Correcciones de integridad y falsos techos (fase 1)

ARQVALIDAR comprueba cada muro de forma independiente. Una curva inválida no
oculta los errores de otras carpinterías. Los huecos del anfitrión inválido
se identifican y se omiten con él al exportar; los elementos válidos se conservan.

En IngeTrazo, mover un límite virtual puede crear o retirar el falso techo
que corresponda. Se conservan las identidades y los grupos propios dentro
del modelo, incluso si no tienen metadatos de Arquitectura. Si falla la aplicación,
se restaura la escena y se avisa de actualización pendiente. Deshacer/Rehacer
acompaña al movimiento nativo. Las superficies se miden por las caras interiores
de muros y particiones físicos. Los límites virtuales no tienen espesor.

Instale la carpeta completa de la extensión: esta versión añade el compañero
`_arq_virtuales_escena.py`. Detalles, pruebas y límites en
`docs/AUDITORIA72_FASE1.md`. La fase 2 descrita a continuación incorpora
el límite de espesor configurable para los tapajuntas.

## Tapajuntas, cerco y validación de la ficha (fase 2)

Puertas y ventanas usan el mismo criterio constructivo. El campo «Límite de
espesor para dos caras (m)» lo determina el proyectista: 0,20 m es el valor
inicial. Con 0,35 m puede disponer dos caras en un muro de 0,30 m. Se guarda
por ejemplar o por tipo de catálogo y admite Deshacer/Rehacer.

La ficha ofrece caras automáticas según el cerco o sin tapajuntas, y muestra
las caras realmente construidas. Por encima del límite, el cerco se enrasa a
una cara. Un retranqueo positivo incompatible explica el motivo y deshabilita
Aceptar; se puede corregir sin cerrar la ficha. Un papel de pieza desconocido
se diagnostica. El catálogo carga todos los parámetros de las molduras y
restablece sus valores iniciales cuando el tipo no las define.

Las ventanas y puertas correderas dibujan en planta los mismos montantes
que usan sus piezas, memoria y cantidades. En muros curvos se conserva la
carpintería plana sobre su cuerda; no se añaden tapajuntas curvos.
Detalles y límites en `docs/AUDITORIA72_FASE2.md`. Las fases 4, 5 y 6 están incorporadas.

## Amueblado por planta y cota real del suelo (fase 3)

En BLOQUE, el amueblado por uso selecciona el recinto de la planta activa por
su identidad, aunque haya otra planta a la misma cota. Se admite un desfase
entre la elevación de la planta y el suelo del recinto. Las piezas quedan
asociadas a esa planta y recinto, con su cota de suelo y sus alturas de montaje.

Los barridos usan la base real del muro más el antepecho de la puerta. Los
pilares que atraviesan la planta siguen siendo obstáculos aunque arranquen
más abajo. En el baño se comprueban también los accesorios contra los barridos.
Una planta ambigua se explica y rechaza sin dejar cambios parciales.
La aplicación completa es un solo Deshacer y Rehacer conserva sus identificadores.
Las superficies se miden por las caras interiores de muros y particiones.

Se adaptan tres optimizaciones revisadas de amueblado sin cambiar las propuestas:
lectura única de metadatos, cajas conservadas por propuesta y reutilización de
piezas convexas. Esas tres optimizaciones no constituían la fase 6 completa; su cierre posterior se detalla más abajo.
Véanse `docs/AUDITORIA72_FASE3.md` y `docs/RENDIMIENTO_P6.md`.

### Auditoría 72, fase 6: menos trabajo repetido, mismos resultados

El amueblado y el baño comparten la lectura de su dibujo con los barridos.
Regenerar evita lecturas repetidas de detalles. Las vistas reutilizan la
proyección de sus vértices y descartan elementos fuera de su alcance antes
del corte exacto. Cada nueva orden lee el modelo actual, también después de
copiar, borrar, Deshacer y Rehacer. Los recintos se siguen midiendo por las
caras interiores de muros y particiones.

Los parámetros se validan sobre una copia antes de aceptarlos. Se conserva
el estado de las vistas existentes, sus identidades y el funcionamiento de
Actualizar. Las cifras del banco son orientativas: no garantizan un tiempo
máximo para cualquier proyecto. Véase `docs/AUDITORIA72_FASE6.md`.

### Usabilidad, etapa 1: agarres y paleta de Arquitectura

Seleccione un muro recto por su contorno: los extremos modifican su referencia
y el punto central traslada el muro con sus puertas y ventanas. Las esquinas
compartidas con muros rectos de su planta se conservan; los recintos se miden
por las caras interiores. Durante el gesto se anticipa el segmento de referencia
en amarillo; Esc cancela y cada cambio confirmado se deshace en un paso.
Si los contornos proceden de una sesión anterior a esta instalación y no aparecen
los agarres, ejecute `UNIONESARQ` para regenerarlos.

La paleta de propiedades incluye una sección Arquitectura con los datos frecuentes
del muro o la carpintería. Varias caras del mismo muro se editan una sola vez.
Las alturas derivadas y el espesor de tipos con capas aparecen en lectura. Las
fichas completas siguen disponibles para las operaciones específicas. Los
encuentros en T y los controles de muros curvos se amplían en la siguiente etapa.
Véase `docs/USABILIDAD_ETAPA1.md` para los límites y la convención del ancho.

## Novedades por versión

### Auditoría 72, fase 4: corrección sin perder la entrada

Tab conserva el texto si la herramienta no consume esa tecla. Las capas de
contorno nuevas se retiran con Deshacer y recuperan su identidad con Rehacer;
las preexistentes se conservan. Cancelar la edición del muro no cambia el dibujo.

Una pendiente no tabulada de `-PLUVIALCUBIERTA` repite su pregunta para corregirla,
sin perder las demás respuestas. Un contorno CAD alterado se rechaza antes de
abrir la ficha: use Deshacer y edite la fuente con CUBIERTAARQ.

En IngeTrazo, un armario pendiente se marca completo, cuerpo incluido. Con un
único modelo editable, Exportar cambios funciona sin designar un elemento;
con varios hay que elegir el modelo. Una importación rechazada muestra un solo
aviso y conserva el trabajo anterior. La traza del error queda en el registro
técnico para su diagnóstico. Los detalles están en `docs/AUDITORIA72_FASE4.md`.

Las cifras de piezas y funciones del historial corresponden a su fecha. Para el
catálogo y las órdenes vigentes, consulte las tablas generadas de este manual.

| Versión | Fecha | Novedades |
| --- | --- | --- |
| 1.49.22-dev | 14-12-2026 | Alzados interiores por recinto y gestor de vistas; referencias y series reversibles. |
| 1.49.21-dev | 13-12-2026 | Edición de fuentes desde alzados/secciones, referencias de propietarios, elección explícita, actualización de la vista en el mismo Deshacer, paridad textual. |
| 1.49.20-dev | 13-12-2026 | Cámara existente editable, recorrido provisional, agarres en planta, paleta y edición por texto. Aplicar/Cancelar sin alterar el modelo físico. |
| 1.49.19-dev | 13-12-2026 | Guías editables con flechas y profundidad; ficha, paleta y edición textual compartidas; separación de guía y dibujo; transformaciones nativas con Deshacer/Rehacer. |
| 1.49.18-dev | 13-12-2026 | **Auditoría y adaptación.** Tres modos en opciones, ficha y edición de escaleras, validación de datos y DB-SUA contrastado, mobiliario con clases IFC concretas, vistas e interferencias conservadas, USDZ vigente. Publicación aplazada; reservas BIM y normativa documentadas. |
| 1.49.17-dev | 13-12-2026 | **Integración revisada.** Material de v1.49.16 contrastado y reconstruido, cachés excluidas y pruebas independientes: 4.875 correctas, 6 omitidas. |
| 1.49.16-dev | 12-12-2026 | **Correcciones de la auditoría.** Deshacer `COTAMUROS` en dibujos con muros, creación con un nivel ajeno al catálogo y magnitudes de la cubierta plana en exportaciones escaladas; batería completa con el anfitrión real (4.866 correctas, 0 fallos). |
| 1.49.15-dev | 08-12-2026 | **Forjados del IVE.** `CATALOGOEC tipo FJ…` y `CATALOGOEC forjados [biblioteca]` crean tipologías de forjado con los materiales de la biblioteca del Ministerio (HULC), que prevalece: equivalencias escritas con su motivo, cantos intermedios interpolados y U en las tres condiciones del catálogo frente a la declarada. `BIBLIOTECAHE complementar` añade los materiales de la librería de CALENER-GT que falten. |
| 1.49.14-dev | 08-12-2026 | **Utilidades.** El submenú «Parcela y terreno» pasa a «Utilidades» y suma FORMATO (hoja DIN a escala, con recuadro ISO 5457, rótulo, inserción por esquina o centro y giro con el ratón) y SOLAR (triangulación con cinta: rótulos, superficie, avisos de triángulo poco fiable, encadenado, medidas de control y total). El `Status` de fase se comprueba en el IFC también en ventanas, forjados y escaleras. |
| 1.49.13-dev | 08-12-2026 | **Menús, parcela y terreno.** Desplegables «Forjados y cubiertas» y «Carpinterías y armarios» (CARPINTERIA con tipo Armario), espesor genérico de forjado en NIVELES, plantas de la biblioteca corregidas, VERTPOLY como parcelario con validación gráfica y GML de Catastro, y CURVAS3D con perspectiva del terreno. |
| 1.49.12-dev | 08-12-2026 | **Fases de reforma.** FASEARQ (existente, a demoler, nuevo) con capas propias en planta, VISTAFASESARQ (comparativa, actual, reformado) y Status en el IFC. |
| 1.49.11-dev | 08-12-2026 | **Interferencias y validación del IFC.** ARQVALIDAR detecta pilares, muebles, escaleras y forjados que chocan; `scripts/validar_ifc.py` valida el IFC con IfcOpenShell. |
| 1.49.10-dev | 08-12-2026 | **Escaleras BIM.** ESCALERAARQ (recta, en L y en U) con comprobación DB-SUA 1, 4, fila en CUMPLIMIENTOCTE y exportación como IfcStair; sin capturas genéricas de excepciones. |
| 1.49.09-dev | 08-12-2026 | **Informe del CTE y planos antiguos.** Exportar la justificación del CTE en HTML o CSV; LINEASAMURO lee la POLYLINE de los dibujos R12 y avisa de planos en centímetros o milímetros; fuera CAMARA y SUPERFICIE. |
| 1.49.08-dev | 08-12-2026 | **Capas de nivel legibles y carpetas renombradas.** Capas `ARQ-MUROS@P00`, `@P01`, `@S01`… (las antiguas se renombran solas); fuentes en `arquitectura_ingecad` y `arquitectura_ingetrazo`. |
| 1.49.07-dev | 08-12-2026 | **Cubiertas grandes y órdenes retiradas.** El dato BIM que no cabe en XDATA continúa en el diccionario de extensión; fuera ARQMIGRAR y las heredadas PUERTA, VENTANA, ESCALERA y TRAMA. |
| 1.49.06-dev | 08-12-2026 | **Correcciones con IngeCAD real.** Selección en TIPOLOGIAS, salto al elemento en CUMPLIMIENTOCTE, aviso de cara exterior solo con capas e inventario de órdenes. |
| 1.49.05-dev | 08-12-2026 | **Panel de cumplimiento del CTE.** CUMPLIMIENTOCTE: semáforo por exigencia (HE 1, SUA 1, HS 5; SI, HS 3 y SUA 9 como no comprobados) con salto al elemento. |
| 1.49.04-dev | 08-12-2026 | **Tipologías de elementos constructivos.** TIPOLOGIAS: muros, huecos, pilares, forjados y cubiertas definidos antes de modelar, vinculados a sus elementos y reutilizables entre proyectos. |
| 1.49.03-dev | 08-12-2026 | **K y qsol,jul con puentes térmicos.** HEGLOBAL: envolvente medida por recintos, Ψi del atlas DA DB-HE/3, Klim por compacidad y Hsol;jul del DA DB-HE/1. |
| 1.49.02-dev | 07-12-2026 | **Datos de partida y cara exterior.** PROYECTOARQ con zona climática por provincia y altitud (Anejo B del DB-HE), norte y usos; cara exterior por recintos adyacentes, dudas en ARQVALIDAR y orden CARAEXTERIOR. |
| 1.49.01-dev | 07-12-2026 | **Consolidación de auditorías y fichas.** Ficha de MUROPARALELO; ventanas con manilla al interior y hoja abierta con espesor; forjados y cubiertas planas e inclinadas en PARAMETROSARQ; cubiertas en metros; contrato `.arqbim` con estanqueidad comprobada. |
| 1.48.90-dev | 06-12-2026 | **Cotas editables de muros rectos.** Longitud de referencia y espesor entre caras físicas, protección de encuentros, capas en lectura, recintos interiores y una transacción por cambio. |
| 1.48.88-dev | 06-12-2026 | **Cotas editables al seleccionar.** Puertas y ventanas en muros rectos, hoja y hueco diferenciados, distancias a jambas y encuentros reales, un Deshacer/Rehacer y cancelación sin cambios. Instalable con solo `arquitectura_ingecad` y `arquitectura_ingetrazo`, sin duplicados. |
| 1.48.87-dev | 06-12-2026 | **Usabilidad: perspectiva geométrica.** Cámara en planta con alturas, campo de visión y alcance; líneas ocultas, previsualización, variante textual y actualización transaccional. Imagen sin escala. |
| 1.48.86-dev | 06-12-2026 | **Usabilidad, mejora 4.** Biblioteca con favoritos, recientes y colocación continua; alzado por cara con alcance y planta, previsualización y Actualizar. |
| 1.48.85-dev | 06-12-2026 | **Usabilidad, mejora 3.** Datos incompletos localizables antes de editar; manillas en L de 5 y 12 cm, rígidas en hojas curvas, volumen real y memoria 5. Manual revisado. |
| 1.48.84-dev | 06-12-2026 | **Usabilidad, etapa 2.** Paleta de muros, puertas, ventanas y muebles; doble clic para editar y Crear similar independiente. Validación conjunta, identidad, Deshacer/Rehacer y reapertura DXF. |
| 1.48.83-dev | 05-12-2026 | **Auditoría 78, fase 4.** Auxiliares del modelador reutilizados mediante la importación de Python; carga fallida recuperable, dos ventanas independientes y medición antes/después. |
| 1.48.82-dev | 05-12-2026 | **Auditoría 78, fase 3.** Pilares y memoria incoherentes con diagnóstico contextual y rechazo sin cambios parciales; manual y manifiesto de revisión contrastados con las fuentes. |
| 1.48.81-dev | 05-12-2026 | **Auditoría 78, fase 2.** Reintento de ruta CSV, control del punto de pluviales y ventanas nuevas con las medidas guardadas del dibujo. |
| 1.48.80-dev | 05-12-2026 | **Auditoría 78, fase 1.** Capas de recubrimiento registradas al generar los contornos; identidad y propiedades conservadas en Deshacer/Rehacer. |
| 1.48.79-dev | 05-12-2026 | **Usabilidad, etapa 1.** Tres agarres en muros rectos, esquinas y carpinterías conservadas, paleta nativa y restitución exacta de visibilidad DXF al Deshacer. |
| 1.48.78-dev | 05-12-2026 | **Auditoría 72, fase 6.** Lecturas compartidas en amueblado y baño, regeneración con menos lecturas, proyección local y poda conservadora en vistas, validación de parámetros sobre copia y huella separada. Banco reproducible y resultados equivalentes. |
| 1.48.77-dev | 04-12-2026 | **Auditoría 72, fase 4.** Tab conserva la entrada, capas de contorno con Deshacer/Rehacer, edición y pluviales rechazados sin cambios parciales, familia de armario pendiente y exportación/importación coherentes en IngeTrazo. |
| 1.48.76-dev | 04-12-2026 | **Auditoría 72, fase 5.** Referencia de órdenes generada por perfil, leyenda en menú y barra con textos legibles, aviso para miniaturas incompletas, manual vigente y referencias de API para auditoría. |
| 1.48.75-dev | 04-12-2026 | **Auditoría 72, fase 3.** Amueblado por identidad de planta, desfases de suelo, puertas a su cota real, colisiones de accesorios del baño y un único Deshacer. Tres optimizaciones de rendimiento verificadas. |
| 1.48.74-dev | 04-12-2026 | **Auditoría 72, fase 2.** Ficha y catálogo de tapajuntas corregidos, límite de espesor configurable, ventanas sin molduras flotantes, planta coherente en ventanas y correderas, validación recuperable y DXF/Deshacer/Rehacer. |
| 1.48.73-dev | 04-12-2026 | **Auditoría 72, fase 1.** Validación por muro sin silenciar otros huecos; altas y bajas de falsos techos en el editor y en IngeTrazo; actualización transaccional, grupos propios, Deshacer/Rehacer y guardado IGZ. |
| 1.48.72-dev | 04-12-2026 | **Cierre de auditoría 3.** ARQDIAG cuenta mobiliario, cubiertas y vistas; los límites virtuales actualizan recintos en IngeTrazo con el mismo motor y Deshacer/Rehacer; recorrido completo de dos plantas hasta cuatro PDF A3. Medición por caras interiores. |
| 1.48.71-dev | 03-12-2026 | **Auditoría 3 — Parte 7: refactor transversal.** Esquema de datos y magnitudes común, limpieza de variantes, operaciones compartidas y herramientas heredadas separadas. Diagnósticos recuperables en ARQDIAG y selección correcta del ZIP en CI. Paridad de 115 órdenes y 30 casos nuevos. |
| 1.48.70-dev | 03-12-2026 | **Auditoría 3 — Parte 6: mobiliario.** Definición única de termo, sillas orientadas, cuatro anclajes coherentes y módulos desde capacidades comunes. Marco de INSERT restaurado tras simetría y Deshacer. 49 casos nuevos: 43 regresiones y 6 de paridad. |
| 1.48.69-dev | 03-12-2026 | **Auditoría 3 — Parte 5: persistencia y catálogo.** Guardado atómico de contratos y catálogos, temporales propios y JSON sin BOM; el catálogo corrupto se diagnostica una vez y exige restauración antes de exportar. 35 pruebas nuevas rojo→verde. |
| 1.48.68-dev | 03-12-2026 | **Auditoría 3 — Parte 4: consola, texto y niveles.** BLOQUE acepta anclajes con espacios y nombres de catálogo; vinculación de niveles sin nombres reservados; BORRARREJILLA y CSV finalizan limpiamente ante error operativo. 21 pruebas nuevas rojo→verde. |
| 1.48.67-dev | 03-12-2026 | **Auditoría 3 — Parte 3: conversión mm→m.** Cámaras de vistas y profundidad en metros; escala coherente de perfiles de catálogo. Inventario dimensional por esquema, excepciones SI documentadas y modelo completo con muro curvo, cubierta estructurada, pluviales y parámetros. 17 pruebas nuevas rojo→verde. |
| 1.48.66-dev | 03-12-2026 | **Auditoría 3 — Parte 2: carpinterías, armarios y cubiertas.** Carpintería rechaza armarios y explica su orden; la tabla de armarios resuelve el maletero hasta el techo y conserva la altura de puertas. CUBIERTAARQ acepta muros designados por encuentros; CUBCSV controla fuentes inválidas. -PROPIEDADESARQ remite las cubiertas a -CUBEDIT. 15 regresiones rojo→verde y 2 comprobaciones de paridad de ficha. |
| 1.48.65-dev | 03-12-2026 | **Auditoría 3 — Parte 1: integridad de muros y pilares al editar (Codex, auditado e integrado por Claude).** Al **partir o borrar tramos de muro** (`PARTEMURO`/`BORRATRAMO`), el segundo tramo conserva ya **capas, restricciones de altura, rol y datos de defensa** (`layers`, `wall_role`, `height_constraint`, `level_id`, `top_level_id`/`top_offset`/`base_offset`, `roof_id`, `top_reference`, `top_slab_id`, `defense_type`, `void_ratio`), no solo tipo y material (hallazgo 009). **`-MURO` por texto** reconstruye el estado limpio al cambiar de modo o de tipo: ya no arrastra `top_level_id`/`roof_id`/`top_slab_id`/`orden_capas` obsoletos (006). Al fijar un **pilar** a altura libre se purgan también `base_offset` y `roof_id`, y al **repetir** un pilar (doble clic) se conservan sus restricciones y su recubrimiento/aislamiento (013). Los **muros curvos** conservan su clasificación (rol, categoría y capa) tanto en la conversión directa como al **combinar rangos de espesor** (019). 21 pruebas nuevas rojo→verde. |
| 1.48.64-dev | 03-12-2026 | **Integración de la segunda auditoría del propietario — reparto de pluviales y ayuda de partición virtual (Codex, auditado e integrado por Claude).** `PLUVIALCUBIERTA` propone el **reparto de bajantes** (número mínimo, DN y área real por bajante según las tablas 4.7 y 4.8 del DB-HS5) y ofrece «Aceptar el reparto propuesto» con **No** inicial; aceptar regenera recogidas, canalones, bajantes, mediciones, cuadro y contrato en un único Deshacer, sin diámetros extrapolados ni pendientes por debajo del 0,5 %; `-PLUVIALCUBIERTA` muestra la propuesta sin diálogos. En IngeTrazo, los **límites virtuales** (`virtual_partitions`) viajan como grupo de aristas editable en `ARQ-PARTICIONES-VIRTUALES`, sin caras, sin `group.ifc` y sin `IfcVirtualElement`: son una ayuda, no contaminan el IFC ni los recintos (que usan sus caras ya recortadas). La lectura rechaza ayudas inválidas (lista, identidad repetida, puntos, altura, nivel o clase) antes de crear la escena. *Caveats:* mover la ayuda virtual todavía **no** recalcula recintos en IngeTrazo; el recorrido completo hasta PDF sigue pendiente. Todo con prueba que falla primero. |
| 1.48.63-dev | 02-12-2026 | **Mejoras de la segunda auditoría (Claude).** Las **abreviaturas** apuntan a las órdenes BIM: `PT`→`PUERTAARQ`, `SU`→`SUPERFICIES`; se retira `ES` (no hay escalera con datos BIM). **`EXPORTARBIM`** resume al terminar lo que no viaja (nº de límites virtuales omitidos por IngeTrazo y piezas cuya clase declarada difiere de la transferida), sin bloquear y con el mismo texto en `-EXPORTARBIM`; tras convertir mm→m, el contrato recuerda el origen (`source_insunits`). **`CUBIERTAARQ`** anuncia su límite automático (patios con aleros a igual cota; con desnivel, solo contorno convexo sin patios; si no, paños manuales) **al empezar**. Se retiran del menú «Legado» las órdenes que la ayuda marca «todavía no» (`ELEMENTOS`, `SELATRIB`, `HIPERVINCULO`, `LISTATEXTOS`, `ARMARIO`), que siguen invocables por su nombre. Todo con prueba que falla primero. |
| 1.48.62-dev | 02-12-2026 | **Integración de R53 parcial 03 (Codex).** *Rejilla:* el eje se **recorta antes del círculo** de la burbuja, conservando su referencia, el vínculo pilar↔eje, las cotas y el lado de crecimiento, en un solo Deshacer; se reserva el espacio de los rótulos largos. *Unidades:* la exportación **mm→m** se hace sobre una **copia completa** del modelo (coordenadas, espesores, alturas internas, diámetros, niveles, desfases pilar-eje y referencias), dejando el original intacto, con **confirmación explícita** (y variante con guion sin diálogo). *Pluviales:* la capacidad **fuera de tabla** conserva la cubierta y registra el estado **pendiente** sin DN ni sección inventados. Todo con pruebas; identidad `Urkoh00`. |
| 1.48.61-dev | 02-12-2026 | **Correcciones de auditoría (Claude) y propiedades a varios elementos.** Se reparan nueve incidencias verificadas: el espejo de una carpintería en **muro curvo** se decide por la tangente local (no por la cuerda); `_wrap` seguro ante valores no finitos y tangencias que devuelven un único punto; el `level_offset` del mobiliario se marca como cambio solo cuando difiere; el analizador **STEP** aísla la entidad malformada en vez de abortar la importación; los patrones de **`TRAMA`** son reales (ACAD o por ángulo), no nombres inexistentes; el reconocimiento de muros no asume milímetros a ciegas con `$INSUNITS=0`; aplicar/guardar un **tipo de muro** conserva su categoría y orden de capas; **exportar cambios** a IngeCAD valida antes con un aviso claro; y la previsualización regenera el **cuerpo del armario en tabique**. Además, `PROPIEDADESARQ` gana la **edición de varios elementos** a la vez, en un solo Deshacer (B2). Todo con prueba que falla primero. |
| 1.48.60-dev | 02-12-2026 | **Integración de R53 (parciales 01 y 02, Codex).** *Alturas vinculadas:* muros y pilares toman su altura de la cota nominal de la planta o de la **cara inferior de un forjado real** (elegido por identidad); al cambiar el espesor del forjado, bajan con él. *Figura acotada de niveles y forjados* con vista previa de espesor y edición conjunta en un solo Deshacer. *Cubierta real:* pendiente con unidad y porcentaje, cotas, rótulos (nombre + pendiente), medianeras sin faldón, edición `CUBEDIT` y exportación del cuadro; **pluviales** (canalones y bajantes) en Planos 2D. *Carpintería:* manillas vinculadas y cerco/tapajuntas ajustados a las caras construidas. *Patios y arranques de cubierta automáticos* en los casos geométricos comprobados (los casos con desniveles o incompatibles se rechazan con motivo, no se inventan). *Biblioteca:* se retiran los vehículos mal definidos y se conserva el aparcabicicletas. Todo con pruebas; identidad `Urkoh00`. |
| 1.48.59-dev | 02-12-2026 | **Documentación al dibujo (B4) y ARQVALIDAR que localiza y selecciona (Claude).** *Cuadro de superficies por planta:* `SUPERFICIES` gana la opción **P (Por planta)** — agrupa los recintos por su nivel, ordenados por cota, con subtotal por planta y una fila **TOTAL EDIFICIO**; es el mismo cuadro presentado por plantas (no recalcula). *Leyenda de capas y materiales:* nueva orden **`LEYENDAARQ`** (abreviatura `LY`) que dibuja en la planta las capas `ARQ-` con contenido (con su descripción y su muestra de color real) y los materiales constructivos en uso con su clase; en la capa `ARQ-LEYENDA`, se actualiza en su sitio y se deshace en un paso. *ARQVALIDAR localiza:* numera las incidencias que señalan un elemento y, con **`ARQVALIDAR N`**, va a la incidencia N y la **selecciona y encuadra** en el dibujo (reutiliza la selección oficial de IngeCAD); sigue siendo de solo lectura. Pruebas nuevas que fallan sin cada cambio; sin `round()` de identidad. |
| 1.48.58-dev | 02-12-2026 | **Abreviaturas de orden editables, al estilo del PGP de IngeCAD (Claude).** Se amplía el juego de abreviaturas por defecto de 11 a **27**, para las órdenes más usadas (p. ej. `MU`→`MURO`, `PI`→`PILAR`, `CA`→`CARPINTERIA`, `RC`→`RECINTO`, `UA`→`UNIONESARQ`, `CM`→`CURVAMURO`, `EM`→`ESTIRAMURO`, `CT`→`COTAMUROS`, `CU`→`CUBIERTAARQ`, `EB`→`EXPORTARBIM`). Se escriben en la **misma mesa del PGP** que IngeCAD (sintaxis de AutoCAD, `MU, *MURO`), de modo que cualquiera puede adaptarlas o añadir las suyas en `~/.config/IngeCAD/acad.pgp` y **su definición manda** sobre la del plugin; no todas las órdenes llevan abreviatura, solo las más usadas, y **sin solape** con las que IngeCAD ya ocupa (si chocaran, el anfitrión las ignora). Se filtran por perfil activo (`planos`/`bim`/`termico`). Nueva sección «Abreviaturas de orden» en este manual. Prueba nueva que falla sin el cambio. **Sin combinaciones de teclas** (Ctrl/Alt/AltGr/Mayús). |
| 1.48.57-dev | 01-12-2026 | **Representación de cubierta al estilo del LISP y biblioteca 2D que abre al instante (Claude).** En la cubierta, nuevas salidas derivadas del modelo resuelto (una sola definición; se regeneran con la cubierta y no son una red editable aparte): **curvas de nivel** con equidistancia elegible, **flechas de pendiente** con su porcentaje, **cotas de cumbrera**, **nombres de faldón** (F1…Fn) y **cuadro de superficies** real y proyectada por faldón con totales. Cada salida va en su capa (`ARQ-CUB-NIVEL/PENDIENTE/COTA/NOMBRE/CUADRO`); se activan en el modelo y no alteran las cubiertas que no las piden. Caso de referencia del manual verificado (80 m², 32 %: cumbrera +1,28, superficie real 80·√(1+0,32²)). **Biblioteca de amueblado (`BLOQUE`):** las miniaturas se **cachean en memoria y disco** y se renderizan una sola vez por pieza y versión de dibujo; abrir la galería deja de bloquear casi un minuto (el coste estaba en pintar 142 `QPixmap` de golpe, no en los datos). Pruebas nuevas que fallan sin el cambio. |
| 1.48.56-dev | 01-12-2026 | **`ARQIMPORTAPLANTAGEN` admite el contrato 1.1.0 de Croquis2D (Claude), perfil `planos`/`bim`.** El importador por ejes acepta ahora `schema_version` **1.1.0** además de 1.0.0 (sigue rechazando otras), reconoce el tipo de muro **`muro_patio`** (envolvente, como fachada; la capa 02_MUROS_PATIO la trae el productor) y el uso de recinto **`patio`**. Con esto, el `planta_bim.json` que emite Croquis2D v10.3 en modo Solo-BIM **importa sin descartes** (muros, huecos con su anfitrión, recintos y cuartos húmedos). Test nuevo que falla sin el cambio; batería 3558 correctas, 5 omitidas, 0 fallos contra IngeTrazo 0.6.4.2. |
| 1.48.55-dev | 01-12-2026 | **Propuesta upstream T-15: clases de mobiliario en el IFC de IngeTrazo (preparada por Codex, revisada y depositada por Claude).** Solo documentación: se depositan en `docs/propuestas_upstream/ingetrazo/` los parches `0006` (añade `IfcFurniture`, `IfcFurnishingElement`, `IfcSanitaryTerminal` e `IfcElectricAppliance` al escritor IFC) y `0007` (lee la declaración `ARQ_Mobiliario` cuando la pieza sigue como proxy), con su estudio, ejemplos y validación EXPRESS. No cambia el código de ejecución del plugin ni IngeTrazo publicado; no se envía (sin PR, incidencia ni push). Cobertura honesta: **114/127** piezas físicas pasan a su clase nativa; 13 de otras seis clases quedan como proxy con identificador pendiente. Registrado en `docs/REGISTRO_UPSTREAM.md` (T-15, Preparada). |
| 1.48.54-dev | 01-12-2026 | **Baño accesible BIM y 38 equipos para centros juveniles (R52 de Codex, revisado e integrado por Claude), perfil `planos`/`bim`:** el catálogo pasa a **142 piezas** (128 con 3D). **Baño accesible** completo con base normativa (DB-SUA, Orden VIV/561/2010, Decreto 135/2018): inodoro accesible, **barras fija, abatible, en U y asidero vertical** a su altura de montaje, **lavabo sin pedestal**, **espejo inclinable**, **ducha enrasada** con pendiente a sumidero y **asiento abatible**, pulsador de asistencia, y ayudas 2D de transferencia (0,80×1,20) y giro (Ø1,50). **38 equipos juveniles**: sala de ordenadores, **impresora 3D** (abierta y de cerramiento) y **plotter de corte**, skatepark de interior (quarter pipe, mini rampa, fun box, cajón, grind rail, bank, manual pad, pirámide), parkour y calistenia (espaldera, dominadas, paralelas, anillas, barras), **barra de ballet** mural y de pie, **danza aérea** (aro y telas), ping-pong, futbolín, juegos de mesa, y revelado fotográfico (mesa de revelado, ampliadora). La medición distingue **altura de montaje** de cantidad. Clases IFC declaradas en el contrato (`ARQ_Mobiliario`); mientras IngeTrazo no las admita, viajan como proxy (ver encargo T-15). **Verificación propia de Claude:** render de las 48 piezas 3D nuevas → estancas, con alturas de montaje correctas. Probado contra **IngeTrazo 0.6.4.2**: batería 3557 correctas, 5 omitidas, 0 fallos. |
| 1.48.53-dev | 30-11-2026 | **Instalación de la extensión de IngeTrazo en una sola carpeta (Claude):** el ZIP incluye ahora la carpeta **`arquitectura_ingetrazo/`** lista para copiar en la carpeta de plugins de IngeTrazo —una sola carpeta, con `arquitectura_bim.py`, los módulos `_arq_*` y `arq_shared/` **dentro**—, igual de simple que copiar `arquitectura/` en IngeCAD. IngeTrazo admite que una extensión sea una carpeta-paquete con `__init__.py`; con `arq_shared/` anidado ya no aparece al nivel superior de la carpeta de plugins (donde el descubridor lo tomaba como otra extensión). El `setup` del paquete es perezoso (importarlo no arrastra el núcleo del editor). El empaquetador verifica, en IngeTrazo real, que la carpeta única carga con `setup` y que su copia no difiere de la fuente. No cambia el código de la extensión ni el árbol de desarrollo (los módulos siguen en `ingetrazo_ext/`). Batería verde. |
| 1.48.52-dev | 30-11-2026 | **Siete piezas 3D detalladas (R51 de Codex, revisado e integrado por Claude), perfil `planos`/`bim`:** segunda pasada de detalle sobre las piezas que quedaban como caja simple. `ducha` (plato con pendientes reales a sumidero y rejilla), `panel_ducha` (columna con rociador y mando salientes), `mampara` (marco perimetral y espesor físico del vidrio), `split` (unidad interior con chaflanes y lamas de impulsión), `cuadro_electrico` (puerta rehundida con herrajes), `contadores` (puerta y rejilla de ventilación en relieve) y `electrodomestico` (puerta y tirador discretos, genérico). Las 91 definiciones, sus clases y anclajes se conservan; las otras 70 piezas y las 14 ayudas 2D quedan idénticas. Símbolos de 12–52 vértices, sin curvas añadidas. Nuevo `muebles_detalle3d.py`. **Verificación propia de Claude:** render isométrico independiente → las 7 pasan de 6 a 22–83 caras, estancas, con el anclaje correcto. **Reserva documentada (no corregida):** SIMETRÍA + Deshacer puede dejar reflejado el marco de exportación en piezas con portador INSERT (reproductor `scripts/diagnosticar_simetria_r51.py`; corrección global pendiente, candidata a entrega propia). Batería **3412 correctas, 5 omitidas, 0 fallos** contra IngeTrazo 0.6.4.2 real. |
| 1.48.51-dev | 30-11-2026 | **Capas de muro: eje recto necesario y propuesta upstream (R48B de Codex, revisado e integrado por Claude), perfil `bim`/`termico`:** la extensión de IngeTrazo detecta la capacidad real de `object_issues` y **solo envía capas de material cuando existe un eje recto válido**; a los muros curvos **no** se les asigna un marco plano incorrecto (conservan su advertencia). El contrato de exportación no cambia. Se añade `verificar_capas_r48b.py`, que contrasta el IFC real con las caras y cantidades de la misma definición, y un ensayo opcional de cadena (`ARQ_R48B_INGETRAZO_PROPUESTA`) que carga una copia **aislada** de IngeTrazo parcheada en un subproceso, sin tocar el anfitrión publicado. La **propuesta upstream 0005** (permitir capas en muros/losas/cubiertas orientando el marco por el eje dirigido, manteniendo el rechazo en IfcSpace) se **deposita** en `docs/propuestas_upstream/ingetrazo/` como propuesta para su desarrollador: **no** se aplica al plugin ni se envía por PR. IngeTrazo 0.6.4.1/0.6.4.2 publicado sigue rechazando las capas de IfcWall. Batería **3293 correctas, 5 omitidas, 0 fallos** contra IngeTrazo 0.6.4.2 real. |
| 1.48.50-dev | 30-11-2026 | **Adaptación a IngeTrazo 0.6.4.2 y comparación de cantidades (R50 de Codex, revisado e integrado por Claude), perfil `bim`/`termico`:** la CI y el ensayo de la cadena usan **0.6.4.2** (`VERSION_ENSAYADA`), conservando el umbral de capacidades `CADENA_ACTUAL=0.6.4.1` (no se sustituye la guarda por una aceptación indiscriminada). La extensión de IngeTrazo añade **«Comparar cantidades de Arquitectura…»**: contrasta el contrato con el metrado nativo `core.takeoff.takeoff` por **GlobalId** (no por nombre ni coordenadas), distingue coincidencia/diferencia/cantidad ausente/unidad distinta/referencia inválida/magnitud desconocida, declara las unidades sin deducirlas por sufijos, **no redondea para decidir igualdad**, permite seleccionar el objeto de una discrepancia y **guardar filas y avisos como CSV**. Es una consulta: no corrige valores ni geometría. Añade **«Exportar escena a USDZ…»** delegando en `formats.usd.save_usdz` (presentación, sin prometer semántica IFC); **rechaza la salida si detecta contenido oculto** (cubo oculto en grupo visible) antes de escribir, y conserva el archivo previo si falla. Reservas vigentes documentadas (NetArea de recubrimientos, relación recubrimiento–pilar). Las capas de IfcWall siguen protegidas (el escritor aún las rechaza). Batería **3288 correctas, 4 omitidas, 0 fallos** contra IngeTrazo 0.6.4.2 real. |
| 1.48.49-dev | 30-11-2026 | **Biblioteca paramétrica de mobiliario ampliada (R49 de Codex, revisado e integrado por Claude):** el catálogo pasa de 27 a **91 piezas** (77 con **objeto 3D físico** —planta, alzado y sección desde una sola definición— y 14 ayudas solo 2D). Cada pieza ancla en la **esquina posterior-izquierda sobre el suelo** de su planta (`base=0`, `punto_insercion="superior_izquierda"`), reasignable a la planta. Los módulos de cocina llevan **puertas y tiradores frontales**; las miniaturas muestran los tiradores con cálculo de líneas ocultas. Las carpinterías incorporan **tapajuntas y manillas** en planta, con la puerta de referencia verificada en **12 orientaciones** (manilla interior conservada, exterior reflejada). Amueblado automático de recintos sin ocupar las puertas, en un solo Deshacer. **Verificación propia de Claude:** render isométrico independiente de las 77 piezas 3D → sólidos estancos con volumen>0 y punto de inserción correcto (esquina posterior-izquierda al suelo); se señalan ~7 piezas mínimas (cajas simples) candidatas a una segunda pasada de detalle. Perfil `planos`/`bim`. Batería 3255 correctas + 1 solo-entorno (cadena R48 exige IngeTrazo 0.6.4.1+), 4 omitidas; contra 0.6.4.1 real: 3256 correctas, 0 fallos. |
| 1.48.48-dev | 30-11-2026 | **M2 · Rastreo al cerrar muro (Claude):** al dibujar o cerrar un muro, el punto se **engancha al extremo del eje** del muro más próximo (o al inicio de la cadena en curso) dentro de una tolerancia de unos píxeles, en vez de caer sobre la esquina de cara. Corrige el enganche poco fiable al cerrar. No se activa cuando mandan los valores tecleados (longitud/ángulo). Consolida además, ya presentes desde versiones anteriores, **M1** (Norte en grados), **M3** (`EDITARCOTA`), **M4** (`BORRARREJILLA`) y **M5** (cubierta: designación y pendiente única). Perfil `planos`. +5 pruebas. |
| 1.48.47-dev | 29-11-2026 | **Export contra IngeTrazo 0.6.4.1 (R48 parcial 01 de Codex, revisado por Claude), perfil `termico`:** el aviso de `EXPORTARBIM` ahora **detecta la versión real** del escritor IFC de IngeTrazo (leyendo su fuente por AST, sin ejecutarla) y adapta el mensaje: versión anterior, 0.6.4.1 (mide por eje/lado/losa y escribe una planta por planta) o desconocida. Las **capas de material del muro** quedan preparadas y protegidas, pero **IngeTrazo 0.6.4.1 aún las rechaza** (`object_issues`: «solo IfcCovering»): se conservan en el IGZ con su advertencia y se propone su alta upstream. No cambia el contrato de exportación ni entra en `PUBLICADOS`. +37 pruebas; batería 3045 correctas (contra 0.6.4.1), 4 omitidas, 0 fallos. |
| 1.48.46-dev | 29-11-2026 | **Carpintería DB-HE 1 — huecos (R47 de Codex, revisado e integrado por Claude), perfil `termico`:** la ficha del hueco comprueba, solo en Modelo Térmico, tres criterios con **límites oficiales**: transmitancia `Uh` frente a la fila `hueco` de la Tabla 3.1.1.a-HE1 (3,20/2,70/2,30/2,10/1,80/1,80 por zona; puerta opaca 5,70); **clase de permeabilidad al aire** frente a la mínima por zona (clase 2 en α/A/B, 3 en C/D/E, UNE-EN 12207:2017); y **control solar** por `g` efectivo del hueco (con la sombra del retranqueo por las tablas 16 y 17 del DA DB-HE/1) frente a un **objetivo de proyecto** explícito —no certifica el q_sol;jul del edificio ni el DB-HE completo. Zona de invierno, severidad de verano y objetivo se guardan en el dibujo con Deshacer; Planos 2D oculta los controles y conserva los datos. `BIBLIOTECAHE envolvente` recoge muros, cubiertas y huecos con estados y motivos. Zonas desconocidas se rechazan (no se sustituyen por C). No entra en `PUBLICADOS` (sigue `planos`). +44 pruebas; batería 3008 correctas, 4 omitidas, 0 fallos. |
| 1.48.45-dev | 29-11-2026 | **Rejilla y cubierta (M3, M4, M5 de Claude):** nueva orden `EDITARCOTA` para editar una cota de la rejilla (la separación entre dos ejes) eligiendo a qué lado afecta el cambio (mover los ejes siguientes, los anteriores o repartir), en un solo Deshacer y regenerando burbujas, ejes y cotas; cada cota dibujada lleva su familia y vano para poder designarla. Nueva orden `BORRARREJILLA` que borra la rejilla completa por su capa sin designar elemento a elemento (con varias rejillas, se designa cuál o se eligen todas), sin tocar otras capas ni los pilares vinculados. `CUBIERTAARQ` ahora **prefiere la polilínea cerrada frente al muro** y acepta **designar los muros exteriores** para construir el contorno desde su cara exterior (reutiliza el solucionador de encuentros del núcleo). El cuadro de cubierta ofrece **por defecto una pendiente y un vuelo únicos** para todos los faldones y solo despliega el detalle por arista bajo demanda (la figura aclaratoria y la confrontación con el DCL del LISP quedan como encargo a Codex). Todo en el perfil `planos`. +30 pruebas. |
| 1.48.44-dev | 28-11-2026 | **Biblioteca paramétrica de amueblado 2D (R46 de Codex), dentro del perfil Planos 2D publicado:** la orden `BLOQUE` deja de ser un rectángulo con etiqueta y pasa a una biblioteca de **27 símbolos 2D paramétricos** (dormitorio, salón-comedor, cocina, baño/aseo, garaje), cada pieza dibujada por ancho/fondo y colocada por punto + ángulo en `ARQ-MOBILIARIO`, con **identidad persistente, clase IFC** (`IfcFurniture`, `IfcSanitaryTerminal`, etc.), marca de pieza húmeda y `alto` reservado para el 3D futuro; edición por las órdenes nativas de IngeCAD reconciliadas por el marco; un solo Deshacer por inserción; auto-amueblado por recinto que respeta los barridos de puertas. **Símbolos ligeros** (presupuesto explícito de vértices: ≤80 por símbolo) y **aspa roja** en el punto de inserción de las miniaturas de la ficha, **sin** dibujarla en el documento. Entra en `PUBLICADOS` (`planos`). +105 pruebas; batería 2930 correctas, 4 omitidas, 0 fallos. |
| 1.48.43-dev | 28-11-2026 | **Importador de contrato BIM (R45 de Codex), fuera del perfil publicado:** nueva orden `ARQIMPORTAPLANTAGEN` que lee un JSON por ejes (`bim_bridge`) de un generador externo (plantagen/Croquis2D) y crea muros, huecos, recintos y separaciones virtuales como objetos BIM, con validación defensiva (unidades, `muro_id` existente, `center_s` en rango, semilla fuera de muros), identidad de origen y reimportación reversible, un solo Deshacer y la convención de mano/sentido respecto al eje dirigido. **No** entra en el perfil Planos 2D publicado (`PUBLICADOS` sigue siendo solo `planos`). Reservas: depende del JSON limpio del productor (plantagen v1.8) y de que IngeTrazo emita las relaciones semánticas de los vanos. |
| 1.48.42-dev | 28-11-2026 | **Atomicidad de creación y simetrías (R44 de Codex):** una creación es «todo o nada» (una fábrica que fallaba antes de devolver la entidad, o una orden heredada que creaba varias piezas, ya no deja entidades huérfanas ni pasos de Deshacer a medias); la **simetría de un muro respecto a su propio eje** se reconoce por el marco antes/después (no por coincidencia de vértices), de modo que `reference` y `cara_exterior` se intercambian bien y el 2D y el 3D siguen coincidiendo; el Deshacer de una simetría repone el marco XDATA previo; y una carpintería de un muro copiado se vincula a su copia, no al original coincidente. Matriz de 120 simetrías + 15 copias comparadas contra la reflexión del modelo (contorno, bandas y contrato 3D) y 158 pruebas de atomicidad; sin `round()` para identidad. |
| 1.48.41-dev | 28-11-2026 | **Robustez (auditoría de Codex):** la escritura de los CSV de medición es atómica (temporal + sustitución), de modo que un error a mitad no destruye el CSV anterior (cubierta/estructura, pluviales y `TIPOSMURO`); `ARQVALIDAR` ya no se interrumpe por un recinto con el contorno abierto, lo informa como aviso y sigue; y el resumen de `EXPORTARBIM` cita las fuentes de medición reales (cuadro de `SUPERFICIES` y CSV de cubierta, estructura y pluviales), no una orden inexistente. |
| 1.48.40-dev | 28-11-2026 | **Cierre de producto** (auditoría externa): el rótulo de la comprobación estructural dice que es «comprobación previa (flexión y flecha)», no verificación DB-SE completa, en consola, ficha, cuadro y CSV; `EXPORTARBIM` indica que la medición defendible es el CSV del plugin, no el IFC; el aviso de recintos duplicados compara contorno y cota por tolerancia del proyecto (sin `round()`); el arnés de aceptación (un solo Deshacer) cubre ya cubierta, forjado, estructura y pluviales; la CI fija IngeCAD 0.8.0 e IngeTrazo 0.6.3.2, corre la cadena IFC y comprueba el paquete instalable (R43 de Codex). |
| 1.48.39-dev | 27-11-2026 | **Armario «Frente en tabique» con maletero** (ARMARIOBIM, modo inicial): se designa la cara del tabique frontal y el frente llena el tramo libre entre mochetas con hojas iguales (tamaño de hoja como objetivo, opción par); «longitud máxima» como tope sin mover las mochetas; maletero (fila superior hasta el techo, división a 2,10 m); el armario conserva un único recinto con el dormitorio; edición por «Modificar selección» y en la tabla de MEMORIACARP (R41 de Codex). |
| 1.48.38-dev | 27-11-2026 | La **zona climática CTE** se guarda en el dibujo (PARAMETROSARQ, como el norte) con `BIBLIOTECAHE zona <X>`, y viaja con el DXF; sin fijarla, la comprobación DB-HE 1 de la ficha de muro avisa en vez de suponer la zona C. Corregidas incoherencias de versión del manual y del paquete instalable (auditoría externa). |
| 1.48.37-dev | 27-11-2026 | Arnés de aceptación del perfil Planos 2D: comprueba que el paquete instala aislado, que cada orden del perfil se registra y es instanciable, que cada orden de dibujo/edición ocupa un solo Deshacer y restaura geometría, datos, capas y grupos; cinco correcciones de robustez que destapó (escalares del marco, capas de símbolos al regenerar, identidad del cuadro de superficies, capa preexistente al deshacer) (R40 de Codex). La certificación en Windows sigue pendiente. |
| 1.48.36-dev | 27-11-2026 | Cierre de las reservas de la verificación estructural (R37): brochales de patio que dan apoyo a los pares antes sin datos, y asignación de tubos SHS/RHS por familia admisible, sin alterar las propiedades resistentes de R37 (R34b de Codex). |
| 1.48.35-dev | 27-11-2026 | Verificación estructural CTE DB-SE conectada al modelo: `ESTRUCTURAVERIFICAR` toma de la subestructura las cargas, luces y apoyos (esquema par-hilera; un cruce no es apoyo), comprueba flexión y flecha por grupo, propone y asigna el menor perfil que cumple con un solo Deshacer/Rehacer, y lo vuelca al cuadro/CSV; «SIN DATOS» cuando faltan densidades, clase resistente o apoyos (R37 de Codex). |
| 1.48.34-dev | 27-11-2026 | Núcleo de verificación estructural CTE DB-SE: catálogo de 29 perfiles (C24/GL24h, S275 con Iy/Wy/fd) y cálculo de flexión simple y flecha instantánea de una viga biapoyada (ELU 1,35G+1,50Q; ELS L/300 o L/400), con propuesta de sección (R37 de Codex). |
| 1.48.33-dev | 27-11-2026 | Evacuación de pluviales CTE DB-HS 5: desde las áreas tributarias de cada alero/limahoya (por máxima pendiente), dimensiona canalones (Tabla 4.7) y bajantes (Tabla 4.8) por zona pluviométrica, con superficie corregida por intensidad, y dibuja la red (canalones, bajantes, cazoletas) como objetos BIM, con ml/diámetros al cuadro y CSV (R35 de Codex). |
| 1.48.32-dev | 27-11-2026 | La comprobación CTE DB-HE 1 se muestra en la ficha de cada tipo de muro (TIPOSMURO, perfil Térmico): U frente a U_lim de su categoría y la zona del proyecto, y condensaciones si el orden de capas es de exterior a interior. La zona se fija con `BIBLIOTECAHE zona` (R36b). |
| 1.48.31-dev | 27-11-2026 | Comprobación higrotérmica CTE DB-HE 1 (transversal a muros y cubiertas): `BIBLIOTECAHE he` calcula la U de una composición y la compara con la U_lim de la zona climática (α,A,B,C,D,E), y detecta condensaciones superficiales e intersticiales por el método de Glaser (EN ISO 13788), usando λ y μ de la biblioteca térmica (R36). |
| 1.48.30-dev | 26-11-2026 | Subestructura resistente de cubierta: viga de cumbrera, pares (máxima pendiente) y correas (paralelas al alero) a separación configurable, limas estructurales y despiece, como IfcBeam/IfcMember con sección paramétrica (madera/acero), derivados de la solución de la cubierta; despiece y cubicación (m³ madera / kg acero) al cuadro y CSV (R34 de Codex). |
| 1.48.29-dev | 26-11-2026 | Vistas derivadas coherentes: los alzados y secciones detectan si el modelo cambió dentro de su alcance y avisan de estar «obsoletas» (en ARQVALIDAR y en la ficha), con actualización selectiva en un solo Deshacer. Detección de solo lectura, sin tocar el modelo (R32 de Codex). |
| 1.48.28-dev | 26-11-2026 | Pulido de la clasificación de aristas (R33): robustez ante casos degenerados, clasificación también en modo manual, pendientes distintas, y documentación del contrato de clasificación y base (s,d) para su continuación. |
| 1.48.27-dev | 26-11-2026 | Clasificación de las aristas de la cubierta (cumbrera, limatesa, limahoya, alero, piñón) con su longitud real 3D, y base local (s,d) de cada faldón. La ficha muestra las líneas por tipo (ml). Cimiento para subestructura, pluviales y remates (R33). |
| 1.48.26-dev | 26-11-2026 | Cubiertas BIM (IfcRoof): contorno con aleros y piñones, solución automática por frente recto ponderado reutilizado de una extensión de IngeTrazo (planta igual, pendientes distintas, L), paños manuales, y muros «hasta cubierta» que suben al intradós siguiendo la pendiente, con Deshacer/Rehacer. Patios y arranques a distinta cota, en modo manual (R30 de Codex). |
| 1.48.25-dev | 26-11-2026 | Fichas que ofrecen la identificación BIM según el perfil activo sin filtrar los datos ya guardados (R29B de Codex). Copias nativas (Copiar, Simetría conservando origen) y borrado por cara que mantienen grupos, capas e identidades BIM al Deshacer y Rehacer (R31 de Codex). |
| 1.48.24-dev | 26-11-2026 | Alias cortos de dos letras para las órdenes más usadas (MU, MP, PI, PT, RC, UA…); solo los de órdenes disponibles en el perfil activo y sin pisar los del anfitrión. |
| 1.48.23-dev | 25-11-2026 | Cierre del recubrimiento de pilares (forro hacia el interior en fachada; capa de aislamiento solo cuando existe). Referencias a objetos de IngeCAD al colocar muros, pilares, carpinterías y armarios y al mover carpinterías (R29-E y R29-F de Codex). |
| 1.48.21-dev | 25-11-2026 | Robustez interna: cuatro funciones internas dejan de depender de la variable de un bucle (análisis estático B023). Sin cambios de uso. |
| 1.48.20-dev | 25-11-2026 | PILAR, opción P: un clic en la esquina exterior de dos muros coloca el pilar retranqueado hacia dentro a las distancias indicadas, con el ángulo de una de las caras, y con vista previa. |
| 1.48.19-dev | 25-11-2026 | Partición de recubrimiento de pilares en PILAR y -PILAR (tipo o espesor, material; 7 cm por defecto), sin invadir los muros y con recintos recalculados. Aislamiento del pilar solo en el perfil Modelo Térmico. |
| 1.48.18-dev | 25-11-2026 | Perfiles de trabajo: Planos 2D (por defecto y único en esta versión), Modelo BIM y Modelo Térmico. El perfil decide órdenes, campos de las fichas y avisos; no cambia el modelo. |
| 1.48.17-dev | 25-11-2026 | Cara exterior de los muros (automática por la geometría, o izquierda/derecha); tipos de envolvente con capas de exterior a interior; patios y porches como recintos exteriores; ARQVALIDAR avisa de tipos antiguos y de caras indeterminadas. |
| 1.48.16-dev | 24-11-2026 | Doble clic sobre forjados y armarios abre su ficha propia; ACTUALIZAEJES conserva un pilar movido con las órdenes de IngeCAD; pilares y particiones de una planta inferior se pueden designar desde la activa; COTAMUROS usa la orden pública de cotas de IngeCAD. |
| 1.48.15-dev | 24-11-2026 | Un recinto dañado ya no impide generar el cuadro de superficies: su fila indica el error. |
| 1.48.14-dev | 24-11-2026 | Correcciones internas de robustez (plano de carpintería, vistas previas de fichas, detección de escalas); sin cambios de uso. |
| 1.48.13-dev | 24-11-2026 | Manillas en puertas (por las dos caras; una o las dos hojas) y en ventanas (una o dos), también en secciones, alzados, 3D y MEMORIACARP; la precisión de la curva solo en carpinterías curvas. |
| 1.48.12-dev | 24-11-2026 | UNIRMURO de muros opuestos conserva las carpinterías en su sitio; particiones virtuales con la altura hasta el nivel siguiente; DEFENSA no se convierte en muro; doble clic en defensas y recintos; el número y el uso de un recinto se pueden vaciar; varias órdenes ya no se interrumpen con datos vacíos o imposibles. |
| 1.48.11-dev | 24-11-2026 | Un armario con más hojas de las que caben ya no impide regenerar el dibujo: queda sin símbolo, con aviso, y ARQVALIDAR lo señala. |
| 1.48.10-dev | 24-11-2026 | PILAR en esquina con un paramento de longitud nula da un error claro; Tab rechazado conserva lo escrito; pegar elementos BIM en un dibujo sin ellos se sincroniza al momento; capas bloqueadas comprobadas con una sola lectura; cota de nivel no numérica avisada. |
| 24-11-2026 | 1.48.9-dev | Simetría de un muro curvo: el registro invierte la curva desde el primer momento. LINEASAMURO: si ninguna de las capas elegidas como muros está en la ventana, no convierte nada y lo dice (antes tomaba todas las capas como muros) |
| 24-11-2026 | 1.48.8-dev | Copiar o mover un forjado con las órdenes de IngeCAD regenera al momento. Un muro restringido a un nivel inexistente (pegado de otro dibujo) ya no impide regenerar: queda con su altura actual, fija, y un aviso |
| 24-11-2026 | 1.48.7-dev | MEMORIACARP y SECCIONARQ/ALZADOARQ Actualizar: un fallo a medias ya no duplica en el dibujo el plano o la vista anteriores |
| 24-11-2026 | 1.48.6-dev | Barandillas: ya no pierden un montante por un error de redondeo (p. ej. 2 m con un 80 % de huecos: 9 montantes, antes 8). Las ya dibujadas lo ganan al regenerar o exportar |
| 24-11-2026 | 1.48.5-dev | ARQMIGRAR: el Deshacer devuelve los contornos antiguos tal cual, con sus curvas y atributos (antes un contorno curvo volvía recto) |
| 24-11-2026 | 1.48.4-dev | Barandillas: los montantes ya no sobresalen de la huella junto a un muro (se comprueba su sección entera; el primero y el último se deslizan hacia dentro). Una proporción de huecos no numérica da un error claro |
| 24-11-2026 | 1.48.3-dev | Secciones y alzados: relleno de lo cortado en color (gama de grises, gris claro por defecto) o rayado; grosores de lo cortado, la línea de tierra y lo visto en las opciones generales |
| 24-11-2026 | 1.48.2-dev | Nuevas órdenes SECCIONARQ y ALZADOARQ: secciones y alzados desde los mismos sólidos del modelo, sin líneas ocultas, con niveles, marca en planta y Actualizar. Un dibujo sin migrar ya no recibe la capa ARQ-PARTICIONES al editar muros |
| 24-11-2026 | 1.48.1-dev | Nueva orden CATALOGOEC: catálogo de elementos constructivos del usuario (IFC importados, no se distribuye), contrastado con la biblioteca del Ministerio, que prevalece, y tipos de muro desde fachadas y particiones. «Tabique» pasa a llamarse «Partición» (capa ARQ-PARTICIONES); ARQMIGRAR renombra la capa anterior |
| 23-11-2026 | 1.48.0-dev | Muros curvos de hasta 350°; MUROPARALELO sobre muros curvos, arcos y círculos; DIVIDEMURO radial; esquina en L contra un muro curvo. LINEASAMURO conserva los huecos de los anillos y elige mejor el espesor de las medianeras |
| 23-11-2026 | 1.47.2-dev | IFC con IngeTrazo 0.6.3: muros, forjados, puertas y ventanas salen con su tipo, material, marca y propiedades comunes (fachada EXTERNALWALL, medianera PARTYWALL, solera, cubierta…), con 0 errores en el validador |
| 21-11-2026 | 1.47.1-dev | MEMORIACARP Actualizar deja el plano donde el usuario lo haya movido (antes volvía a su posición original) |
| 21-11-2026 | 1.47.0-dev | Nueva MEMORIACARP: plano de carpintería con fichas acotadas, sección, tabla, marcas P/V/H/A persistentes, rótulos en planta y Actualizar en un solo Deshacer; -MEMORIACARP; ventana oscilobatiente de ambas manos; ELEMENTOS, SELATRIB, HIPERVINCULO y LISTATEXTOS explican su alcance |
| 20-11-2026 | 1.46.0-dev | Variantes -ORDEN sin cuadros de diálogo en 25 órdenes. Repaso de todas las órdenes: corregidos fallos en EJES, EDITAREJE, BLOQUE, ESCALERA, TIPOSMURO (CSV y capas), PILAR, TRAMA, ARMARIOBIM, validación de contornos por planta y órdenes sin ventana |
| 20-11-2026 | 1.45.0-dev | Tab recorre las cotas temporales y fija su valor: longitud y ángulo en MURO; izquierda, derecha y ancho en CARPINTERIA; MOVERCARP mueve con Tab. El ángulo del muro se muestra como cota propia |
| 19-11-2026 | 1.44.0-dev | Los muros envían al IFC su superficie de paramento bruta y neta (descontados los huecos), también en muros curvos y con puertas hasta el suelo |
| 19-11-2026 | 1.43.0-dev | Las herramientas antiguas (CURVAS3D, VERTPOLY...) preguntan como avisos de la orden, sin que reaparezcan avisos de otras órdenes; CURVAS3D aclara que ARQ-CURVAS3D es la capa del resultado |
| 19-11-2026 | 1.42.0-dev | PARAMETROSARQ vuelve a abrir su ficha (fallo de la 1.37); AYUDAARQ es un cuadro con las órdenes por temas, buscador y detalle, y ya incluye todas las órdenes del plugin |
| 19-11-2026 | 1.41.0-dev | Cada hueco viaja con su tipo (pasante o nicho) y sus medidas reales para el IFC; con la mejora de IngeTrazo, sale vinculado a su muro y a su puerta o ventana, y el modelo analítico de la plataforma de cálculo lo reconoce |
| 19-11-2026 | 1.40.0-dev | Nueva orden BIBLIOTECAHE: biblioteca térmica del usuario importada del catálogo de la Herramienta Unificada (no se distribuye con el plugin), búsqueda de materiales y U de composiciones |
| 19-11-2026 | 1.39.0-dev | Cada forjado lleva tipo IFC (por defecto, su clase y su canto: «Solera 20 cm»), que exigen las plataformas que generan el modelo analítico |
| 19-11-2026 | 1.38.0-dev | Altura por defecto de muros y pilares: 3,00 m. Normativa por defecto, Extremadura: los armarios computan como superficie útil. Cota de nivel = cara superior del forjado estructural, el criterio habitual (documentado) |
| 19-11-2026 | 1.37.0-dev | Armarios: el espacio IFC llega siempre hasta los muros, como exigen los generadores del modelo analítico; la superficie útil descuenta o computa los armarios según el criterio elegido en PARAMETROSARQ; aviso al empotrar un armario en una fachada, medianera o muro de sótano |
| 19-11-2026 | 1.36.0-dev | Eje de los muros hacia el IFC: con las ampliaciones propuestas a IngeTrazo, cada muro recto tiene su propia orientación y las capas quedan bien situadas también en los muros girados. Corrección: los edificios girados en coordenadas UTM (lejos del origen) ya no dan sólidos abiertos al pasar a IngeTrazo |
| 19-11-2026 | 1.35.0-dev | Capas de material de los muros hacia el IFC: cada muro transmite su composición por capas y la posición de la primera capa respecto a su línea de referencia (eje, izquierda o derecha). Con las ampliaciones propuestas a IngeTrazo, el IFC lleva tipos compartidos y conjuntos de capas. Límite: en los muros girados, la dirección de las capas aún no es fiable |
| 19-11-2026 | 1.34.0-dev | Datos para el cálculo energético: norte del proyecto (PARAMETROSARQ > General), clase del forjado (forjado, solera o cubierta) y tipo IFC de los recintos (INTERNAL o EXTERNAL) |
| 19-11-2026 | 1.33.0-dev | Tipo IFC de los muros como en un IFC de referencia: fachada EXTERNALWALL, medianera PARTYWALL y muro de sótano BASEMENTWALL (USERDEFINED con ObjectType); el tabique sigue PARTITIONING |
| 18-11-2026 | 1.32.0-dev | Entrada revisada de LINEASAMURO: un DXF con su fichero de procedencia (plano.dxf.procedencia.json) convierte solo las caras, puertas y ventanas confirmadas; las capas REV-\* nunca se reconocen por su nombre |
| 18-11-2026 | 1.31.0-dev | Retirado el puente antiguo a IngeTrazo (EXPORTARIGZ, CONFIGIGZ) y las órdenes 3D experimentales MURO3D y HUECO3D; el paso a IngeTrazo es EXPORTARBIM con la extensión |
| 18-11-2026 | 1.30.0-dev | Cambiar tipos desde IngeTrazo con vuelta a IngeCAD (panel de propiedades, .arqcambios, SINCRONIZARARQ con conflictos); medidas negativas de carpintería rechazadas y señaladas en ARQVALIDAR; la extensión se instala copiando toda su carpeta |
| 18-11-2026 | 1.29.0-dev | DEFENSA (barandilla, balaustrada o antepecho; IfcRailing) y PARTICIONVIRTUAL (límite de recinto sin muro); guía del código y resúmenes en español en cada módulo |
| 17-11-2026 | 1.28.0-dev | Revisión general: planos grandes hasta seis veces más rápidos; el espesor escrito en MURO se lee en m, cm o mm y «3,4» es un punto; guardar y reabrir conserva el modelo BIM (prueba nueva) |
| 16-11-2026 | 1.27.0-dev | Iconos en todas las órdenes; selector de nivel con encendido, inutilizado y bloqueado; categoría del muro (fachada, tabique, medianera, sótano) con su capa; muro hasta un nivel con desfases; armario adosado; vista previa de carpintería a una sola escala |
| 16-11-2026 | 1.26.0-dev | Cotas temporales: CARPINTERIA muestra las distancias a las referencias del muro y coloca el hueco con la distancia escrita (F6 cambia de cota, F4 mide al eje); MOVERCARP mueve una carpintería con sus cotas; MURO muestra longitud, ángulo y distancia a los muros paralelos |
| 16-11-2026 | 1.25.0-dev | RECINTO con altura libre por envolvente (forjados y falso techo, por zonas) y recinto por polilínea |
| 16-11-2026 | 1.24.0-dev | Niveles (NIVELES, NIVELASIGNAR) y forjados horizontales con huecos (FORJADO, HUECOFORJADO); .arqbim v3 |
| 15-11-2026 | 1.23.0-dev | ARMARIOBIM: armario empotrado como nicho parcial; LINEASAMURO con retornos escalonados de fachada y rangos de espesor por categoría |
| 15-11-2026 | 1.22.3-dev | LINEASAMURO: marco y retranqueo de ventanas, arcos retirados, puerta junto a muro transversal, correderas exteriores, armarios y aviso de escaleras; capa ARQ-PILARES; cotas de rejilla fuera de las burbujas |
| 15-11-2026 | 1.22.2-dev | EJES con tabla de separaciones y punto de inserción; LINEASAMURO muestra y resalta la zona; espesor total de los tipos de muro |
| 14-11-2026 | 1.22.1-dev | LINEASAMURO: puertas dobles de dos hojas, ancho entre jambas, correderas ambiguas señaladas para designar y encuentros oblicuos |
| 14-11-2026 | 1.22.0-dev | Ejes estructurales (EJES, EDITAREJE, PILARESENEJES, ACTUALIZAEJES) con marca de pilar; carpintería curva en muros curvos; retranqueo de la carpintería a una distancia de la cara |
| 14-11-2026 | 1.21.0-dev | Clasificación normativa de los recintos: una etiqueta por documento del CTE y de la ITC-BT-25, propuesta según el uso y exportación en ARQ\_ClasificacionCTE |
| 14-11-2026 | 1.20.3-dev | LINEASAMURO reconoce mejor puertas dobles, tabiques finos cortados por los marcos, machones y entradas retranqueadas; previsualización con símbolos de puerta, ventana y vano |
| 14-11-2026 | 1.20.2-dev | LINEASAMURO: detecta planos que no están a escala real y propone el factor; no lee capas apagadas; designación con ventana; huecos en muros curvos; identificadores estables al Deshacer/Rehacer |
| 14-11-2026 | 1.20.1-dev | LINEASAMURO: categoría «Carpintería» para puertas y ventanas en una misma capa (las distingue el dibujo); la planta dentro de un bloque se clasifica por las capas de sus entidades; el cuadro propone categorías por el nombre de la capa; aviso si falta \_arqbim\_sync.py en IngeTrazo |
| 14-11-2026 | 1.20.0-dev | Reimportar un .arqbim en IngeTrazo actualiza el modelo sin duplicarlo (un solo Deshacer); LINEASAMURO con cuadro de clasificación por capas y clics, rellenos y bloques, previsualización y confirmación; fichas auxiliares de viga, pasamanos, barandilla y reja |
| 14-11-2026 | 1.19.0-dev | Puertas y ventanas en 3D con sus piezas (marco, hojas, perfiles, vidrio y alféizar) y su material; ficha de carpintería con dibujo del alzado y la planta, materiales por pieza y validación; aviso del DB-SUA reducido a lo que comprueba |
| 10-11-2026 | 1.18.0-dev | Tras la primera prueba en Windows: fichas de tipos de muro (TIPOSMURO y la ficha de MURO) y de usos del CTE (USOSARQ); punto de inserción del pilar en su ficha y referencias a objetos de IngeCAD al colocarlo; recubrimiento de pilares solo por fuera de los muros; ORTO sin efecto en el punto de paso de los muros curvos; carpintería más rápida y sin falsos «no cabe»; DXF en ASCII |
| 9-11-2026 | 1.17.0-dev | Auditoría independiente integrada: comprobación antes de exportar con elementos resaltados; órdenes de IngeCAD aceptadas; encuentros por alturas; extensión que valida el contrato y admite coordenadas UTM; LINEASAMURO para planos reales (capas, bloques, medianeras, pilares); opciones generales; con IngeCAD 0.8 (en desarrollo), sincronización inmediata, doble clic y F5 por la vía oficial |
| 9-11-2026 | 1.16.0-dev | La importación en IngeTrazo ya no falla en planos lejos del origen; SUPERFICIES dibuja el cuadro en la planta; COTAMUROS (cotas automáticas); símbolos de puertas y ventanas más detallados; menú «Herramientas antiguas»; pruebas también en Windows y dentro del ZIP |
| 7-11-2026 | 1.15.0-dev | Fichas de carpintería y de recinto; PROPIEDADESARQ y EDITARARQ editan carpinterías, huecos y recintos; EXPORTARBIM cuenta puertas, ventanas y huecos |
| 7-11-2026 | 1.14.1-dev | Corrige que MURO y las demás órdenes no crearan elementos en IngeCAD («No module named 'shapely'»); el plugin ya solo usa lo que instala IngeCAD |
| 7-11-2026 | 1.14.0-dev | Edición de muros curvos (estirar, pivotar, borrar tramo, partir, unir); CURVAMURO lleva las carpinterías; muro circular; LINEASAMURO reconoce arcos; sólidos estancos también en precisión simple; este manual |
| 7-11-2026 | 1.13.0-dev | Muros curvos (MUROCURVO, CURVAMURO) y carpinterías planas en ellos |
| 7-11-2026 | 1.12.0-dev | LINEASAMURO, USOSARQ, paso libre DB-SUA, altura habitable por tipo de estancia, iconos nuevos |
| 6-11-2026 | 1.11.0-dev | Superficie útil según el Decreto 10/2019 de Extremadura; SUPERFICIES |
| 6-11-2026 | 1.10.0–1.10.2-dev | Carpinterías en muros y tabiques; falsos techos; tipos IFC de carpintería |
| 6-11-2026 | 1.9.0-dev | Pilares embebidos y metálicos |
| 6-11-2026 | 1.7.0–1.8.1-dev | Herramientas de dibujo de muros; espesor total primero; tipos multicapa |
| 6-11-2026 | 1.6.2-dev | El muro se maneja como un objeto (grupos, sincronización) |

El detalle técnico de cada versión está en `CHANGELOG.md`, dentro del ZIP y del repositorio.

## Antecedentes de intercambio R53 y estado integrado
Los límites virtuales se transfieren como referencias editables: al moverlos en IngeTrazo se recalculan sus recintos asociativos y el IGZ conserva el resultado. Su retorno geométrico por .arqcambios no está incluido.
EXPORTARBIM informa de las clases declaradas de mobiliario y de su clase efectiva en el contrato;
conservar una declaración no significa que el escritor IFC admita esa clase.

### Propuesta R53: cubierta y carpintería

La ficha de cubierta muestra planta y sección del modelo y permite elegir sus
anotaciones. La pendiente admite %, grados y m/m con sufijo; un número sin sufijo
siempre significa porcentaje. CUBEDIT edita una cubierta y CUBCSV escribe su
cuadro en una ruta tecleada. Véase [el flujo de edición](r53/USO_CUBIERTA.md).

Con tapajuntas, hasta el límite de espesor elegido el cerco ocupa la banda disponible
y se muestran ambas caras; por encima se enrasa y se muestra una cara. El límite
inicial de 0,20 m es configurable por el proyectista, también para ventanas.
Un retranqueo incompatible se rechaza para evitar piezas flotantes. La manilla
se vincula a la hoja, su mano y su lado. El catálogo retira los vehículos y
conserva el aparcabicicletas. Estos cambios de R53 ya están integrados; la documentación original conserva
su carácter de propuesta revisada; [alcance y reservas](r53/INFORME_R53_PARCIAL_01.md).
