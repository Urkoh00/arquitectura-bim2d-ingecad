# Manual de ARQBIM-CTEX para IngeCAD e IngeTrazo

Manual de la versión **1.49.78-dev** · 01-01-2027

Este manual explica cómo funciona el plugin, por tareas y en el orden en que se dibuja un edificio. Está escrito para quien proyecta, no para quien programa. Los cambios de cada versión están en `CHANGELOG.md`.

**Si es la primera vez que lo usa**, lea «Primer proyecto» y «Limitaciones conocidas». **Si busca una orden concreta**, vaya a la «Referencia rápida de órdenes», al final, o escriba `AYUDAARQ`.

<!-- manual-ilustrado-auditoria14960 -->

**Edición ilustrada de la auditoría.** Las fichas nuevas de proyecciones, selección, ayuda e impresión se han capturado en la v1.49.66-dev.  Las fichas se han capturado en la v1.49.60-dev con dibujos sintéticos. Los colores y botones pueden variar con el sistema. Los valores de ejemplo explican el uso y no justifican un proyecto.

## Qué hace el plugin

**ARQBIM-CTEX** significa **ARQ**uitectura, **BIM** (modelo de información de la edificación) y **CTEX**, que une **CTE** (Código Técnico de la Edificación) y **EX**tremadura compartiendo la E para no repetirla: se dibuja la arquitectura, cada elemento es un objeto BIM, sobre ese mismo modelo se comprueba el Código Técnico y el plugin nace en Extremadura y se adapta a ella (zonas climáticas por municipio y normativa autonómica). Hasta la 1.49.50 se llamó «ARQBIM»; sus dibujos y ajustes siguen valiendo.

Se dibuja la planta, como en cualquier CAD, pero cada muro, pilar, puerta o ventana es desde el principio un objeto del edificio: sabe qué es, cuánto mide, de qué está hecho, en qué planta está y con qué se relaciona. De esa única definición salen:

- la planta, con los encuentros entre muros resueltos;
- los recintos y el cuadro de superficies útiles;
- las secciones, los alzados y las perspectivas;
- el plano de carpintería;
- las mediciones, en formato BC3, para su programa de presupuestos;
- el modelo BIM, en IFC, para otros programas, y en `.arqbim`, para IngeTrazo.

No se dibuja un segundo edificio para obtener nada de eso.

```
IngeCAD + plugin  ──EXPORTARBIM──┬──▶  IFC  ──▶  otros programas BIM
                                 └──▶  .arqbim  ──Importar──▶  IngeTrazo (IGZ)
```

**Es un programa experimental.** No lo use todavía en un proyecto real sin guardar antes una copia y sin revisar el resultado. Un informe sin incidencias no acredita que el edificio cumpla la normativa.

Es software libre (GPL-3.0-or-later). Esta versión se ensaya con IngeCAD 0.8.3 e IngeTrazo 0.6.6.

### Novedades de la 1.49.77

Al exportar un dibujo en milímetros mediante una copia en metros, se convierten
también las medidas de los fijos y las sombras de carpintería, los pasamanos,
los zócalos, el diámetro de las bajantes y el recorrido de las escaleras. El
módulo del pavimento de cubierta conserva su tamaño físico. Los números de
peldaños, giros y factores térmicos mantienen su significado. El dibujo de origen
no se modifica; esta corrección no cambia los resultados de los dibujos en metros.

Al aceptar una medida inicial con Enter se conserva su precisión completa.
Los archivos de entrada ambiguos o demasiado grandes se rechazan con un aviso.
Si falla Rehacer en un plano de carpintería o una vista, se puede reintentar sin
perder sus piezas. Las cotas de selección informan una vez por cada revisión
fallida. La vista previa del agarre de una escalera no se guarda en el DXF.

### Novedades de intercambio de la 1.49.74

En el perfil normativo, **FICHAENERGIA** prepara una ficha HTML imprimible y un
CSV para revisar e introducir los datos en un procedimiento simplificado.
Elija el nombre del archivo; se guardan los dos con la misma base. La variante
**-FICHAENERGIA ruta** recibe el destino escrito y no abre un selector.

La ficha conserva las superficies interiores, U con su origen, puentes
térmicos, orientación, planta y perfiles de sombras que entrega el modelo de
envolvente. Si una magnitud no consta, queda vacía y se explica el motivo.
Un muro que abarca varias plantas no se reparte artificialmente. Las cubiertas
conservan el área proyectada que mide HEGLOBAL; la ficha explica cuándo no
dispone del desglose por faldón. Revise estas ausencias antes de trasladar datos.

Ambos archivos llevan la huella del modelo y la de su propio contenido. Esta
última identifica la ficha y es distinta de la huella de contenido del expediente
`.arqexp`. La ficha no calcula una calificación ni emite un certificado.

El IFC directo lleva las asignaciones de partidas con código, unidad y función
(por ejemplo, suelo o pared), además de factor y criterio de deducción cuando
proceden. La cantidad de cada partida la obtiene MEDICIONES-CTEX; no se escribe
como `PartNN_Cantidad`. El sólido del recinto conserva su límite interior físico;
las deducciones geométricas de escalera y armarios viajan por separado.

## Instalación

El ZIP trae una carpeta para cada programa. No hace falta instalar Python.

**En IngeCAD**

1. Descomprima el ZIP en una carpeta cualquiera, por ejemplo en el escritorio.
2. Copie **solo la carpeta `arquitectura_ingecad`** en la carpeta de plugins de IngeCAD.
3. Reinicie IngeCAD y active *ARQBIM-CTEX* en el gestor de complementos. Active también su barra si la quiere a la vista.
4. Escriba `ARQDIAG` y compruebe que la versión es la que acaba de copiar.

**En IngeTrazo**, si va a trabajar el modelo en 3D:

1. Abra *Extensiones > Abrir carpeta de plugins*.
2. Copie en ella **la carpeta `arquitectura_ingetrazo` completa**. Debe quedar `…/plugins/arquitectura_ingetrazo/__init__.py`, sin otra carpeta en medio.
3. Reinicie IngeTrazo. Aparece la orden *Importar arquitectura IngeCAD (.arqbim)…*.

**Para actualizar**, cierre los programas, guarde una copia de sus dibujos y sustituya las dos carpetas por las nuevas. Cambie siempre las dos a la vez. Si un dibujo se ve desactualizado al abrirlo, ejecute `UNIONESARQ`. Mientras el plugin esté en desarrollo no se garantiza que los dibujos de versiones anteriores se lean igual.

Use siempre la última versión publicada de IngeCAD y de IngeTrazo: el plugin solo se prueba con ellas.

## Primer proyecto

1. Instale las dos carpetas, como indica el capítulo anterior, y compruebe la
   versión con `ARQDIAG`. Para trabajar solo en IngeCAD basta su complemento.
2. En `PARAMETROSARQ`, elija el modo 2D, 2D+BIM o 2D+BIM+Normativa. El cambio
   se aplica al reiniciar. Defina los parámetros iniciales y trabaje en metros.
3. En `NIVELES`, cree las plantas y sus elevaciones. Compruebe la planta activa,
   las capas y sus estados antes de dibujar.
4. Dibuje los muros con la referencia adecuada y complete los pilares.
   Use cotas temporales para colocar y editar con precisión.
5. Coloque las carpinterías. Revise hoja, cerco, tapajuntas, mano y apertura en
   la ficha; su símbolo y su geometría se calculan desde la misma definición.
6. Cree los recintos por clic o por polilínea y compruebe sus caras interiores.
   Añada separaciones virtuales si dos usos comparten una estancia abierta.
7. Complete forjados, cubiertas y escaleras. Revise niveles, alturas y huecos.
8. Añada armarios y muebles. Use la esquina posterior en el suelo para arrimarlos
   a una pared y conserve la planta y la altura de montaje correctas.
9. Genere secciones y alzados; use `ALZADOSRECINTO` para los interiores.
   Coloque sus dibujos y conserve separadas las guías en planta.
10. Cree una perspectiva, abra su cámara y navegue hasta elegir el punto de vista.
    Aplicar cambia la cámara; no mueve el edificio.
11. Revise `VISTASARQ`, actualice las vistas pendientes, genere `MEMORIACARP`,
    superficies, leyendas y cotas. Ejecute `ARQVALIDAR` y estudie sus incidencias.
12. Guarde el DXF/DWG, prepare el papel y exporte el PDF con la impresión de
    IngeCAD. En modo BIM, exporte además `.arqbim` e impórtelo en IngeTrazo.

Cada cambio arquitectónico aceptado forma un paso de Deshacer junto con sus
representaciones. Cancelar una ficha conserva los datos anteriores. No edite
las líneas derivadas para cambiar el modelo: seleccione su propietario y use
la paleta, sus cotas editables o la ficha.

## Limitaciones conocidas

Léalas antes de confiar en un resultado.

**Del plugin**

- **No todo el CTE está en el panel.** No se comprueban el DB-SE, el DB-HR, las cubiertas del DB-SI 2, el DB-HS 1, 2 y 4 ni el DB-SUA 3 a 7: salen en gris, como «NO COMPROBADO». Del DB-SUA 1 solo se miran las escaleras, la altura de las barandillas y la resbaladicidad; del DB-SUA 2, solo los vidrios.
- **La resistencia al fuego se declara, no se calcula.** El panel compara la clase que usted escribe con la exigida. Que el elemento la tenga lo acreditan el fabricante, el ensayo o los anejos del DB-SI.
- **Radón, instalaciones y entorno de los bomberos se declaran** en `DATOSCTE`. El panel compara lo que usted escribe con la norma; no comprueba el diseño de las instalaciones, los sellados de la barrera ni el plano de situación.
- **La clase del vidrio y la del suelo las da el fabricante.** El panel dice dónde hacen falta y las compara. No mira mamparas de ducha, puertas de vidrio sin señalizar, pendientes del suelo ni felpudos.
- **El terreno se toma a la cota de la planta de acceso**, para el desnivel de los vidrios y para la altura del edificio frente al rayo. En una calle en cuesta, compruébelo.
- **De las plazas de aparcamiento solo se comprueba el número**, no su tamaño ni su recorrido accesible.
- **La reacción al fuego de una fachada es la del conjunto, en su uso final.** El plugin no reconoce qué capas interiores quedan sin proteger ni mira petos, celosías o toldos. Tampoco mide la distancia de los huecos al edificio colindante.
- **Lo que el fuego no comprueba:** vigas, escaleras y la estructura de las cubiertas inclinadas. Un muro solo se toma como muro de carga si su clase lleva R. No se reconocen como separación dos muros paralelos con cámara ni se deducen los vestíbulos de independencia.
- **De las aguas residuales no se dibujan los ramales ni el colector.** Las distancias se miden en línea recta, sin ver qué hay en medio, y el colector se comprueba como uno solo. No se miran arquetas, registros, sumideros de garaje ni lo que hay cerca de la salida de la ventilación.
- **La iluminancia, los rendimientos y la producción salen de sus cálculos.** El plugin compara con el DB-HE 3, 4 y 5 lo que usted declara. No hace el cálculo luminotécnico, ni el reparto mensual del agua caliente, ni la producción fotovoltaica. No cubre piscinas climatizadas, calor residual ni lucernarios.
- **Las mediciones solo contienen lo que está en el modelo.** Faltan movimiento de tierras, cimentación, instalaciones, ayudas y medios auxiliares. Un muro se mide por su superficie, no capa a capa, y el BC3 sale sin precios.
- **Del ascensor no se comprueban** la botonera, la señalización ni el cuarto de máquinas.
- **De las rampas no se comprueban** la pendiente transversal, el zócalo ni los obstáculos ante el arranque. Las curvas dan como mucho una vuelta, y sus pasamanos no llevan soportes ni barrotes.
- **La habitabilidad solo se comprueba en Badajoz y Cáceres**, con el Decreto 10/2019 de Extremadura. En las demás provincias sale «NO COMPROBADO».
- **Los recorridos de evacuación son los más cortos posibles.** El DB-SI los mide por el eje de los pasillos, algo más largos: si el valor queda cerca del límite, mídalo.
- **La superficie construida se toma del contorno de los muros de cada planta.** Un patio cuenta si no se marca como recinto «exterior descubierto», y un vuelo sin muros no cuenta si no tiene su recinto.
- **Las cotas de `COTAMUROS` hechas con versiones anteriores** a la 1.49.27 no siguen a los muros. Bórrelas y vuelva a acotar una vez.
- **`COTAEXTERIOR` no acota muros curvos** ni chaflanes de menos de 0,50 m. Con varios edificios en la misma planta, acota todos.
- **Las cotas y las etiquetas no se copian con `COPIARPLANTA`.** En la planta nueva, use `COTAEXTERIOR` y la opción `T` de `ETIQUETAARQ`.
- **Las contraventanas no llevan bisagras, topes ni barra corredera detallada**, y no se colocan en muros curvos. En muros curvos, la persiana va dentro del hueco.
- **El cajón de persiana en el dintel no se dibuja** ni resta volumen al muro. Su puente térmico sí se cuenta.
- **La escalera no tiene bocel ni zancas.** La de caracol no pasa de una vuelta y su núcleo es un hueco, no un pilar.
- **Las cotas a vecinos** solo miden muros rectos y paralelos de la misma planta. Un candado no se fuerza si los muros dejan de ser paralelos o el vecino se borra.
- **El menú del botón derecho** se completa sin ayuda de IngeCAD, que no ofrece un sitio a los complementos: si una versión futura cambia su menú, puede dejar de salir la sección Arquitectura (las órdenes siguen funcionando).
- **La zona por municipio** solo está para Extremadura; en otras comunidades con documento propio, fíjela a mano.
- **La barandilla de la escalera no sigue por el borde del hueco** en la planta de arriba: use `DEFENSA`.
- **De las ventanas de tejado y las buhardillas** no se dibujan tapajuntas, cerco de estanquidad ni remates, y no entran en la comprobación de vidrios del DB-SUA 2. El peso de la buhardilla sobre sus brochales no se calcula.
- **Los fijos** son rectos: no los hay en carpinterías curvas, en vanos ni en armarios, y no se dividen con travesaños.
- **Una buhardilla se apoya en el faldón.** No se resuelven las que continúan la fachada hacia arriba ni las que ocupan dos faldones.
- **La sección quebrada** tiene todos sus tramos paralelos. No hay secciones con tramos en ángulo ni alzados quebrados.
- **La sombra geométrica necesita los climas de referencia del CTE**, que el plugin no distribuye. La vegetación no se modela salvo como obstáculo opaco, y un obstáculo es un prisma de altura uniforme.
- **La doble carpintería** va siempre enrasada con la cara exterior y no se combina con una persiana de guías en el hueco.
- **Los muebles automáticos son una propuesta.** Ya no tapan ventanas, pero la distribución la decide usted.

**Del IFC que escribe el plugin**

- Se ha visto bien en un visor de internet (17-12-2026). No se ha abierto todavía en programas de proyecto comerciales: haga una prueba con un proyecto pequeño.
- Las puertas, las ventanas, los muebles y las escaleras son sólidos: en otro programa se ven y se miden, pero no se editan como piezas paramétricas.
- Los canalones y las bajantes de pluviales salen como objetos genéricos, con su nombre, su geometría y sus datos.
- No lleva las fronteras entre recintos y cerramientos que piden algunos programas de cálculo energético.
- El plugin escribe el IFC, pero no lo lee: los cambios hechos en otro programa no vuelven al dibujo.

**Del IFC que escribe IngeTrazo 0.6.6**

Si necesita un IFC, use el del plugin. El de IngeTrazo todavía pierde datos por el camino:

| Asunto | Qué ocurre | Qué hacer |
| --- | --- | --- |
| Longitud de muros con esquinas a inglete | Un muro de 10,00 m puede salir con 10,42 m | No mida desde el IFC: use las superficies y cantidades del plugin |
| Puertas y ventanas | No se escriben los huecos ni su relación con el muro; su área no es la real | Compruébelo en el programa que reciba el IFC |
| Capas de los muros | No se escriben | Entregue los tipos de muro aparte |
| Coordenadas UTM | El modelo sale junto al origen y el IFC no dice cuánto se desplazó | Anote el desplazamiento que muestra IngeTrazo al importar |
| Ascensores | Salen como `IfcTransportElement`, con su cabina y su nombre, pero sin el tipo «ELEVATOR» ni sus medidas | Entregue las medidas aparte |
| Bajantes de residuales | Salen como `IfcPipeSegment` con su geometría; de sus datos, solo el nombre y el diámetro («B1 DN 110») | Entregue la ventilación aparte |
| Lamas, aletas, toldos y obstáculos | Salen como `IfcShadingDevice` con su geometría, pero sin su tipo (`PredefinedType`) | Use el IFC del plugin |
| Identificadores | Cambian si importa el modelo en un documento nuevo | Reimporte siempre en el mismo documento de IngeTrazo |
| Datos propios (`ARQ_Recinto`, clasificaciones del CTE, usos) | Se quedan en el `.arqbim` y en el IGZ | No los busque en el IFC |

**La tabla BIM de IngeTrazo 0.6.6.** IngeTrazo 0.6.6 trae una tabla BIM para las hojas. Con los elementos del plugin, esa tabla deja vacía la columna de planta y no muestra el tipo del catálogo, aunque el IFC sí conserva las plantas. Además, sus cantidades tienen los mismos errores de la tabla anterior (longitud de los muros con inglete, área de puertas y ventanas). Para cuadros y mediciones, use los del plugin.

## Los tres modos de trabajo

La elección está en la pestaña **General** de `PARAMETROSARQ`. Elija el modo, acepte y reinicie IngeCAD. El resto de pestañas define los valores iniciales de los elementos nuevos; para cambiar uno ya dibujado, abra su ficha.

![PARAMETROSARQ: modo de funcionamiento y opciones generales.](figuras/auditoria14960/parametros_general.png)

*PARAMETROSARQ: modo de funcionamiento y opciones generales.*

El plugin se adapta a lo que se quiere obtener de él mediante tres perfiles, que se añaden uno sobre otro:

- **Planos 2D** (por defecto): planta acotada, recintos y cuadro de superficies, secciones, alzados y plano de carpintería. Todo el trabajo queda en IngeCAD.
- **Modelo BIM**: añade la exportación del modelo a IngeTrazo y a IFC, con su geometría, y la sincronización de cambios.
- **Modelo Térmico**: añade los datos para el cálculo energético, es decir, los catálogos térmicos y constructivos, los usos del edificio, la clasificación normativa de los recintos, y la cara exterior y el orden de capas de los muros.

El perfil decide qué órdenes aparecen en el menú y en la barra, qué campos muestran las fichas y de qué avisa `ARQVALIDAR`. **No cambia lo que se dibuja:** en los tres perfiles, un muro es el mismo objeto BIM, con su identidad, su altura y su nivel. Por eso, si más adelante se necesita el modelo, basta con cambiar de perfil: no hay que redibujar nada. Una orden de otro perfil que se escriba no se ejecuta, y explica a qué perfil pertenece.

**Modo inicial: 2D.** En Opciones generales puede elegir 2D, 2D+BIM o 2D+BIM+Normativa; el cambio se aplica al reiniciar. Todos conservan el mismo modelo. IFC y normativa continúan en desarrollo. `ARQDIAG` muestra el modo activo.

**Datos para el certificado energético.** El modelo lleva la zona climática, los usos, la orientación, las superficies por cerramiento, la U de cada uno y los huecos. Los programas que leen IFC lo reciben en el que escribe el plugin, con las limitaciones del capítulo anterior; en CE3X o CERMA se transcriben a mano. No hay exportación directa a ninguno de ellos.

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

**Regeneración.** Cada orden del plugin recalcula los encuentros y el contorno en el mismo paso, y se deshace con un solo `Deshacer`. Las órdenes genéricas admitidas regeneran el resultado en el mismo Deshacer. Si necesita reconstruir las representaciones, `UNIONESARQ` lee el dibujo, actualiza los datos y regenera.

**El dibujo manda, y las órdenes de IngeCAD valen.** Los elementos BIM se pueden desplazar, girar, escalar, reflejar y copiar con las órdenes de IngeCAD. Cada elemento lleva un marco de referencia invisible que IngeCAD transforma con él. Al regenerar (cualquier orden del plugin o `UNIONESARQ`) o al exportar, el plugin lee la transformación y ajusta los datos BIM:

- espesores y capas al escalar;
- sección de los pilares rectangulares, circulares y poligonales;
- lado del muro, cara hacia la que abre la puerta y hoja principal en una simetría;
- punto interior de los recintos.

Las transformaciones válidas se conservan. Si algo no se puede representar exactamente, se avisa. Un perfil metálico conserva siempre su sección de catálogo: `ESCALA` cambia su posición y su altura, no su designación. Una copia recibe un identificador nuevo y el original conserva el suyo. Si copia un conjunto con su rejilla de ejes, la copia es otra rejilla con las mismas marcas y sus pilares quedan vinculados a ella; si copia ejes de una sola dirección, se añaden a la rejilla con la siguiente marca libre.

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

**Coordenadas UTM y edificios girados.** Puede dibujar en las coordenadas reales del terreno y con cualquier giro. El plugin calcula los encuentros, los recintos y los sólidos junto a un origen cercano al edificio y devuelve el resultado a su sitio: el mismo edificio da las mismas superficies cerca del origen y en UTM.

**Agarres.** Seleccione un muro recto por su contorno: los extremos modifican su referencia
y el punto central traslada el muro con sus puertas y ventanas. Las esquinas
compartidas con muros rectos de su planta se conservan; los recintos se miden
por las caras interiores. Durante el gesto se anticipa el segmento de referencia
en amarillo; Esc cancela y cada cambio confirmado se deshace en un paso.
Si los contornos proceden de una sesión anterior a esta instalación y no aparecen
los agarres, ejecute `UNIONESARQ` para regenerarlos.

La paleta de propiedades incluye una sección Arquitectura con los datos frecuentes
del muro o la carpintería. Varias caras del mismo muro se editan una sola vez.
Las alturas derivadas y el espesor de tipos con capas aparecen en lectura. Las
fichas completas siguen disponibles para las operaciones específicas.

## Escribir datos

**Unidades.** Se dibuja en metros. Las medidas admiten coma o punto decimal, y `m`, `cm` o `mm`. Cuando IngeCAD pide un **punto**, la coma separa X de Y: `3,4` es el punto (3, 4). Los ángulos van en grados.

**El rótulo junto al cursor es un resumen.** Dice la orden, qué pide y las primeras opciones, seguidas de `…`. La **línea de órdenes**, abajo, muestra el mensaje completo. Todas las letras de las opciones funcionan siempre, aunque el rótulo no las enseñe.

**Ayuda.** `AYUDAARQ` abre un cuadro con todas las órdenes por temas, un buscador y las opciones de cada una.

**Referencias a objetos al colocar.** Las fases en las que una orden pide un punto admiten las referencias a objetos y el rastreo de IngeCAD (F11 para el rastreo; OTRACK en la barra de estado). Funciona al colocar muros con MUROPARALELO, el nuevo extremo con ESTIRAMURO, los pilares, y las carpinterías y los armarios, que sitúan su jamba o su frente con el mismo punto que fija su muro; y al llevar una carpintería a su destino con MOVERCARP. Se enganchan tanto los extremos de las caras como los de los ejes BIM. Las fases en las que se designa un objeto conservan el cursor libre. Esto no enciende capas ni cambia el modelo: solo ayuda a situar el punto. Al abrir un dibujo, espere a que termine su preparación inicial.

## Órdenes sin cuadros de diálogo (-ORDEN)

Las órdenes que abren una ficha tienen también una variante con un guion delante del nombre, que es **la misma orden sin cuadros de diálogo**: pregunta todo por la línea de órdenes. Sirve para trabajar solo con el teclado, para repetir una secuencia y para las órdenes que necesitan argumentos con espacios. Una entrada de campo inválida permite corregir ese campo. En `CUBCSV`, una ruta incorrecta o un fallo de escritura permiten volver a escribir la ruta, conservando las respuestas y el CSV anterior. Una fuente incoherente o modificada durante la verificación se diagnostica y termina la orden; hay que corregirla o reiniciar sobre el estado actual. Si falla la restauración de una operación, se avisa de revisar el dibujo. La tabla de «Referencia rápida de órdenes» se genera desde el plugin cargado:
allí se enumeran las variantes realmente disponibles en cada perfil, incluida
`-ARQDIAG`. `MUROCURVO` y `DEFENSA` ya trabajan por la línea de órdenes.

**Cómo se responde.** Cada pregunta muestra el valor actual entre `<>`, e `Intro` lo acepta. `Anterior` vuelve a la pregunta previa y `Esc` cancela la orden. Las longitudes admiten coma o punto y `m`, `cm` o `mm`; los ángulos van en grados. Si dos opciones se llaman igual, escriba `#` y el número que se muestra. Un texto que coincida con la palabra `Anterior` se escribe entre comillas, y `""` lo deja vacío. Las preguntas que dependen de otra solo aparecen cuando hacen falta, y la identidad BIM de un elemento no se puede cambiar.

**Después de las preguntas** la orden sigue como la normal: puntos, opciones, cotas temporales, `Tab`, `F4`, `F5` y `F6`. El resultado es el mismo que con la ficha, porque las dos usan las mismas comprobaciones y las mismas operaciones, y se deshace igual.

**Órdenes con archivos.** `-SINCRONIZARARQ` pide la ruta del fichero `.arqcambios` escrita y no abre ningún selector. De cada conflicto muestra el origen, lo dibujado y la propuesta; por defecto conserva el dibujo y pregunta si se aplica la propuesta. `-EXPORTARBIM` pide la ruta y, si hay incidencias, si se exporta igualmente. `-BIBLIOTECAHE` ofrece Estado, Importar (con la ruta del catálogo escrita), Buscar y U. `-TIPOSMURO` lista, crea, edita, duplica y elimina tipos, e importa o exporta el CSV escribiendo la ruta.

**Argumentos con espacios.** En IngeCAD, como en otros programas CAD, la barra espaciadora equivale a `Intro`: escribir `BIBLIOTECAHE importar` ejecuta `BIBLIOTECAHE` al llegar al espacio. Para dar argumentos, use la variante con guion, que los pregunta uno a uno.

## Abreviaturas de orden

Las órdenes más usadas tienen una **abreviatura corta**, para escribirlas sin teclear el nombre entero y **sin combinaciones de teclas**. Se usa la misma mesa de alias de IngeCAD (el fichero `acad.pgp`, como en AutoCAD): escriba la abreviatura y pulse Intro. Las que trae el plugin están elegidas para que **no choquen** con las de IngeCAD.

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

## Parámetros, tipos de muro y usos

**Lea el catálogo por capas.** `TIPOSMURO` guarda las soluciones del dibujo; la ficha del muro elige una de ellas. Un espesor introducido en Opciones generales no modifica automáticamente todos los muros existentes.

![TIPOSMURO: tipo seleccionado, composición y espesor total.](figuras/auditoria14960/tipos_muro.png)

*TIPOSMURO: tipo seleccionado, composición y espesor total.*

Los valores por defecto, el catálogo de tipos de muro y los usos se guardan dentro del propio DXF; cambiarlos no modifica los elementos ya dibujados.

**PARAMETROSARQ** abre la ficha de valores de partida de muros, pilares,
puertas, ventanas, forjados y cubiertas (planas e inclinadas). Los valores numéricos de carpintería se generan en la
referencia rápida desde los parámetros del programa. Los cambios se guardan
en el dibujo y se deshacen; no modifican por sí solos elementos existentes.

**Opciones generales.** La pestaña *General* de la misma ficha elige la forma de trabajar con el dibujo:

- **Trabajar con usos de recinto.** Si se activa, la ficha de recinto pide el uso y es el uso el que decide la clasificación; el nombre es libre y no la cambia. Si no se activa, la decide el nombre y la ficha no pide el uso. La clasificación determina, por ejemplo, la altura habitable de 2,20 m en baños y pasillos.
- **Cota mínima.** `COTAMUROS` no acota distancias menores que esta y las suma a la siguiente.
- **Norte.** Dirección del norte geográfico, en grados en sentido horario desde el eje +Y del dibujo (0 = norte arriba), la misma convención que Herramientas ▸ Norte de IngeTrazo. Viaja en la exportación: IngeTrazo lo recibe como norte de la escena y lo necesitan los programas de cálculo energético para orientar las fachadas.

Aquí se guardan también las capas y la tolerancia que usa `LINEASAMURO`.

**TIPOSMURO** gestiona el catálogo. Sin argumentos abre una ficha con la lista de tipos y las capas de cada uno, donde se crean, duplican y eliminan tipos y se añaden, quitan y ordenan capas. Las formas de la tabla sirven desde la línea de órdenes. Cada tipo es una lista de capas, contadas desde la cara dibujada hacia el cuerpo del muro; su espesor total es la suma de las capas. En los tipos nuevos de envolvente (fachada, medianera, sótano) las capas se cuentan de exterior a interior; los de partición conservan el orden desde la cara dibujada.

**Orden de capas y cara exterior.** `TIPOSMURO` permite revisar el orden de capas de cada tipo. Los tipos anteriores, que no tienen ese dato, se conservan tal como están: un tipo nunca se voltea por leerlo. `ARQVALIDAR` los señala, una vez por tipo, para que se revisen.

`MURO` y `-MURO` permiten elegir la **cara exterior**: Automática, Izquierda o Derecha, según el sentido de dibujo. En Automática manda la geometría: es exterior la cara que da al contorno exterior del edificio. Los patios se declaran como recintos «exterior descubierto» y los porches como «exterior cubierto»; el nombre de un recinto no basta para hacerlo exterior. Si un muro no tiene un único lado exterior, por ejemplo una medianera o un edificio todavía abierto, `ARQVALIDAR` pide indicarlo: no se adivina.

La exportación conserva el lado exterior y la posición de cada capa en el espesor del muro. El IFC del plugin lleva las capas en ese mismo orden y posición. El de IngeTrazo todavía no las escribe en los muros.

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

`USOSARQ` sin más abre una ficha con las tres clasificaciones (en «otros usos» del DB-HE, con su carga y su horario); con argumentos las cambia desde la línea de órdenes. Las tres clasificaciones viajan en el `.arqbim` y en el IGZ; el IFC que escribe IngeTrazo no las incluye.

**TIPOLOGIAS** reúne en una ficha las tipologías de muros, huecos, pilares, forjados y cubiertas, para definirlas antes de dibujar:

- *Desde* copia un elemento seleccionado y *Asignar* vincula la selección a una tipología.
- Al cambiar una tipología se actualizan todos sus elementos con un solo `Deshacer`. Los retocados a mano se respetan, salvo que pida lo contrario.
- *Exportar* e *Importar* las llevan a su biblioteca de usuario, para el proyecto siguiente.
- Los campos acústicos (sistema, masa, RA, RA,tr y mejoras) alimentan las comprobaciones del DB-HR del panel; véase «Protección frente al ruido».

**CARAEXTERIOR** (Modelo Térmico) lista los muros cuya cara exterior no se puede deducir, con el motivo. Designe un muro y pulse en su lado exterior; `Auto` lo devuelve a automático y `Fijar` convierte en fijas todas las caras deducidas.

## Niveles y capas

En la ficha, cada fila representa una planta y su cota nominal. La lista inferior elige la planta activa. Revise las cotas antes de aceptar: los elementos vinculados pueden desplazarse con su planta.

![NIVELES: dos plantas del ejemplo y esquema vertical.](figuras/auditoria14960/niveles.png)

*NIVELES: dos plantas del ejemplo y esquema vertical.*

`NIVELES` abre el catálogo de plantas (nombre y elevación en metros) y permite elegir el **nivel activo**, que reciben los muros, pilares y forjados nuevos. La primera vez que se confirma, los elementos sin vínculo pasan al nivel más próximo a cota cero sin cambiar sus cotas ni sus identificadores (en empate, a la elevación inferior); abrir o leer un dibujo no lo cambia. `NIVELES MIGRAR` hace esa asignación sin diálogo. Renombrar un nivel conserva su identidad; cambiar su elevación desplaza los elementos asociados. No se puede eliminar una planta que tenga elementos. El nivel activo no oculta las demás plantas. `NIVELASIGNAR` pasa la selección a otro nivel, conservando su cota absoluta o alineándola con el nivel; las puertas siguen a su muro.

**Generar plantas.** El botón «Generar plantas…» de la ficha pide las plantas sobre rasante (con la baja), los sótanos, la altura libre (y la de los sótanos), el canto del forjado y si se añade el nivel de la cubierta. Calcula las cotas, de cara superior a cara superior de forjado: Planta baja 0,00; Planta primera, altura libre + canto; y así sucesivamente, con los sótanos hacia abajo. Un nivel que ya existe a una de esas cotas conserva su identidad, su código y sus elementos, y toma el nombre y el canto; los niveles que no se generan no se tocan. En `-NIVELES`, la acción es `generar`.

**Cota de un nivel.** La elevación de cada nivel es la **cara superior de su forjado estructural**, con el criterio habitual de los programas de cálculo de estructuras y de energía: la altura de planta es la distancia entre las caras superiores de los forjados de dos plantas seguidas. El forjado o la solera de un nivel queda por debajo de su cota (por ejemplo, una solera de 0,40 m en «Planta baja» va de −0,40 a 0,00), y los muros, pilares y recintos arrancan en ella. Los solados no se modelan: la cota no es la del suelo terminado.

**Espesor genérico del forjado.** En la ficha de NIVELES, con una planta seleccionada y sin forjado real elegido, el campo «Espesor genérico del forjado» guarda el espesor del forjado de esa planta (su cara superior es la cota de la planta). La figura acota con él la cara inferior y la altura libre, indicando que es genérico, y FORJADO lo propone como espesor inicial cuando esa planta es la activa. Con un forjado real elegido, el mismo campo cambia el espesor de ese forjado. `-NIVELES` lo pide al crear o editar una planta (0 = sin definir).

**Nivel activo.** Con IngeCAD 0.8.1 o posterior, el selector de nivel aparece en la barra de propiedades, **junto a la capa actual**, y se actualiza solo al abrir otro dibujo o cambiar capas. Con IngeCAD 0.8.0 está en la barra de herramientas ARQBIM-CTEX (si está oculta, actívela en el gestor de plugins). Muestra la capa activa, la lista de **niveles** y tres botones para el nivel elegido: **Encendido/Apagado**, **Utilizable/Inutilizado** y **Bloqueado/Desbloqueado**. Los botones cambian las capas de ese nivel con las órdenes de capas de IngeCAD, y se deshacen con `Deshacer`. Si se cambia una de esas capas desde IngeCAD, el selector lo refleja; si las capas de un nivel no coinciden, indica «mixto» y no se pueden crear elementos en él hasta igualarlas. Con el nivel bloqueado, las órdenes del plugin no editan sus elementos, tampoco un muro que pase por él. Apagar o inutilizar solo afecta a la vista: la exportación conserva el modelo completo.

Las capas de cada nivel llevan `@` y el código fijo del nivel (`ARQ-MUROS@P00`, `ARQ-MUROS@P01`, `ARQ-MUROS@S01`…; P00 es el nivel más próximo a la cota 0); su descripción tiene el nombre, que se puede cambiar sin afectarlas. Las capas de versiones anteriores, con clave hexadecimal, se renombran solas al primer cambio del modelo o al aceptar `NIVELES`. Esta organización se activa desde `NIVELES`; abrir un dibujo no cambia sus capas. Con la barra oculta se usa la orden `NIVELES ESTADO <id> on|frozen|locked 0|1`.

### Copiar una planta a otras: COPIARPLANTA

`COPIARPLANTA` (abreviatura `CN`) repite una planta, o parte de ella, en otros niveles. Las plantas deben estar definidas antes en `NIVELES`.

![Ficha de COPIARPLANTA.](figuras/v14935/ficha_copiar.png)

1. Si quiere copiar solo algunos elementos, selecciónelos antes. Sin selección se propone la planta activa entera.
2. Marque las plantas de destino.
3. Desmarque lo que no quiera copiar. Las carpinterías van siempre con su muro.
4. Acepte. Un solo `Deshacer` retira todas las copias.

- **Cada copia es un elemento nuevo**, con su propia identidad BIM. Cambiar la planta baja no cambia las demás.
- **Alturas.** Si la planta de destino es más alta o más baja, los muros y pilares que llegan al techo, los recintos y las escaleras se ajustan a ella. Los antepechos y los muretes no cambian. Para conservar todas las medidas, desmarque «Ajustar las alturas».
- **Muros ligados a una planta superior.** La copia se liga a la planta que tiene encima. En la última planta quedan con altura fija, y la orden lo avisa.
- **Lo que ya esté en el destino no se repite.** Puede volver a ejecutar la orden sin duplicar muros.
- **No se copian** las cubiertas, los ascensores ni las bajantes, que son de todo el edificio. Los recintos copiados no pertenecen a ninguna vivienda: asígnela con `UNIDADUSO`.
- Si una ventana no cabe en la planta de destino, la orden lo dice y no copia nada.

`-COPIARPLANTA` pregunta lo mismo por la línea de órdenes.

**CAPASARQ** crea de una vez las capas `ARQ-*`. **CAPASAUTO** reparte lo seleccionado en las capas que le corresponden.

## Guías de construcción: GUIA y GUIAS

Las **guías** son rectas infinitas, y círculos, que ayudan a dibujar: se trazan antes que los muros (ejes de fachada, crujías, el replanteo de una medianera) y luego se dibuja forzando sobre ellas y sobre sus cruces. Son rectas de construcción (XLINE) y círculos (CIRCLE) de IngeCAD en capas que **no se imprimen** y **no son elementos BIM**: no se exportan, no se miden y no aparecen en las vistas.

Cada guía pertenece a un **grupo**, con su capa y su color: **General** (`ARQ-GUIA-GENERAL`, cian), **Estructura** (rojo), **Distribución** (verde), **Fachadas** (azul) y **Replanteo** (magenta). Así se pueden ocultar o borrar las de estructura sin tocar las demás.

`GUIA` dibuja guías una tras otra hasta Intro. Por defecto pide **dos puntos**. Opciones:

| Opción | Qué hace |
| --- | --- |
| `H` Horizontal, `V` Vertical | Guía por cada punto señalado |
| `A` Ángulo | Pide el ángulo en grados y luego puntos de paso |
| `PE` Pendiente | Pide la pendiente en % (8 = 8 %, la de una rampa) y luego puntos de paso |
| `PA` Paralelas | Pide una serie de distancias **acumuladas** (`3 4 2,5` coloca guías a 3, 7 y 9,5 m), designe la recta de partida (una guía, una línea, un tramo recto de polilínea o la cara de un muro) y señale el lado |
| `N` Normal | Perpendicular a una recta designada, por el punto que se señale |
| `D` Dividir | Pide el número de partes y dos puntos: pone guías perpendiculares en cada división |
| `E` Elemento | Guía sobre la cara de un muro recto (la más próxima al clic, o su línea de referencia), sobre una línea o sobre un tramo de polilínea |
| `S` Simétricas | Pide el ángulo a cada lado, en grados (`30`) o como pendiente (`8%`), designe la recta de referencia (guía, línea, tramo de polilínea o cara de muro) y señale el punto de paso: dos guías, una a cada lado de la referencia (un faldón a dos aguas, un par de rampas). Se puede designar otra referencia y seguir |
| `C` Círculo | Señale el centro y el radio, con un punto o escrito (`2,5`); `Intro` repite el último radio. Sirve para distancias desde un punto: el alcance de una manguera, un radio de giro, una distancia de evacuación |
| `G` Grupo | Grupo de las guías siguientes |

Cada guía, cada círculo, cada par simétrico o cada serie de paralelas o divisiones es **un Deshacer**. Los valores elegidos (grupo, ángulo, pendiente, distancias, partes, valor simétrico, radio) se recuerdan para la siguiente vez.

`GUIAS` informa de cuántas guías (rectas y círculos) hay en cada grupo y si están visibles, y permite **Mostrar**, **Ocultar** o **Borrar** las de un grupo o todas (un Deshacer). Una guía suelta se borra como cualquier objeto, con `ERASE` o Supr.

**Límite conocido.** IngeCAD sigue forzando sobre las guías de un grupo oculto (su forzado de objetos no mira si la capa está apagada). Mientras no lo cambie, para dibujar sin ellas, bórrelas con `GUIAS Borrar` (se recuperan con Deshacer) o desactive el forzado de intersección.

## Muros rectos

**Ficha de un muro seleccionado.** A la izquierda se definen tipo, espesor, altura y cara de referencia; a la derecha aparece un esquema de esos parámetros. Desplace el panel izquierdo para ver todos los campos. La longitud se edita con la paleta o las cotas seleccionadas; el esquema de esta ficha no sustituye al plano.

![MURO / FICHAARQ: geometría y referencia de un muro en el modo 2D.](figuras/auditoria14960/muro_2d.png)

*MURO / FICHAARQ: geometría y referencia de un muro en el modo 2D.*

`MURO` dibuja muros encadenados como una polilínea; cada tramo es un muro BIM (IfcWall) con sus encuentros ya resueltos.

**MURO.** Antes del primer punto, un número se lee como el **espesor total** y el programa ofrece los tipos de muro que lo tienen. Después, un número es la longitud del tramo en la dirección del cursor. `Intro` empieza un tramo nuevo; otro `Intro` termina. Al empezar, la ficha de muro permite elegir un tipo del catálogo: muestra sus capas y fija el espesor; «Genérico» deja el espesor libre.

**Escribir el espesor.** En IngeCAD, `x,y` es un punto y los decimales llevan punto. El plugin acepta también la coma decimal para el espesor (`0,25`), pero solo cuando el valor es un espesor razonable, hasta 1,5 m. Si no lo es, se toma como punto: `3,4` empieza el muro en el punto (3, 4). Un número sin coma mayor de 1,5 se entiende en **centímetros** hasta 100 (`25` = 0,25 m) y en **milímetros** hasta 1500 (`250` = 0,25 m), y el programa dice cómo lo ha leído. Un valor fuera de esos márgenes se rechaza con un aviso. Lo mismo vale en `MUROPARALELO` y `MUROCURVO`.

| Opción | Efecto |
| --- | --- |
| `T` | Elige un tipo del catálogo (ver TIPOSMURO) |
| `E` / `A` / `C` | Espesor, altura y cota de la base |
| `R` | Referencia: eje, izquierda o derecha |
| `I` o `F5` | Invierte la cara por la que se dibuja |
| `G` | Toma espesor, altura, tipo y material de otro muro que se designa |
| `U` | Cuatro muros por dos esquinas (solo antes del primer punto) |

**Cuatro muros por dos esquinas.** Con `U`, antes del primer punto, se dibuja una estancia rectangular de una vez:

1. Marque una esquina.
2. Marque la opuesta, o escriba las medidas: `5x4`, o `5`, `Intro`, `4`. Con decimales, `5,20x3,80`.

La referencia del muro decide qué se mide: a ejes, por fuera (cuerpo a la izquierda) o por dentro (cuerpo a la derecha). `I` o `F5` la cambia y el mensaje lo dice. `Giro` inclina el rectángulo. Si un lado coincide con un muro que ya existe, no se dibuja otra vez: dos estancias contiguas comparten su muro. `Intro` sale de la opción.

**Cotas temporales al dibujar.** Tras el primer punto, `MURO` muestra junto al tramo su longitud y su ángulo (`2,24 y un arco con 0,0°`), en naranja, y en azul la distancia desde el extremo del tramo hasta la cara paralela más cercana de otro muro a cada lado. Escribir un número da la longitud del tramo en la dirección del cursor (la distancia directa de IngeCAD). Las cotas tienen el mismo tamaño en pantalla con cualquier zoom y no se dibujan.

**Fijar cotas con Tab.** Tras el primer punto, `Tab` activa la longitud del tramo y, pulsado otra vez, el ángulo (`Mayús+Tab` vuelve a la anterior). La cota activa va en naranja. Si escribe un valor antes de pulsar `Tab` (`5`, `3,60`, `360cm`; el ángulo en grados, `90` o `<90`), esa cota queda **fijada**: se muestra en verde y entre corchetes y se activa la siguiente. Lo que no está fijado sigue al cursor: con la longitud fijada, el tramo apunta hacia el cursor; con el ángulo fijado, su longitud es la proyección del cursor sobre esa dirección. `Intro`, un valor e `Intro`, o un clic colocan el tramo con lo fijado, y el tramo siguiente empieza sin nada fijado. Ejemplo: `5` `Tab` `90` `Intro` dibuja un tramo de 5 m hacia arriba. Sin pulsar `Tab`, un número sigue siendo la distancia directa de IngeCAD.

**Encuentros al dibujar.** Si un muro termina en la cara **cercana** de otro, se forma una **T**. Si termina en la cara **alejada**, se forma una **L**: el otro muro se recorta y conserva su parte más larga. Al empezar un muro en una cara o en una esquina interior, el programa elige la cara que no invade el muro existente; `F5` lo corrige.

**Órdenes de edición.** Todas conservan la identidad BIM del muro y sus carpinterías, y se deshacen en un paso.

| Orden | Qué hace |
| --- | --- |
| `MUROPARALELO` | Muro paralelo a una cara, una línea o un arco: distancia, línea base, lado de la paralela y lado del espesor. Sobre un muro curvo, un ARC o un CIRCLE crea un muro concéntrico (un círculo da dos medias circunferencias), y sus extremos llegan a las caras de los muros vecinos, rectos o curvos. Un clic en vacío encadena otro paralelo desde la cara alejada del último. Abre la ficha «Muros paralelos» (tipo, espesor, distancia, número de muros, altura y cota base); por texto, `Número` y `Ficha` |
| `ESTIRAMURO` | Alarga o acorta el extremo designado hasta un punto, una línea o la cara de otro muro (T o L) |
| `ESQUINAMURO` | Cierra dos muros rectos en esquina (L) de una vez. Designe cada uno por la parte que se conserva: los dos llegan al cruce de sus líneas de referencia, el que no alcanza se alarga y el que se pasa se recorta. Un solo Deshacer |
| `PIVOTAMURO` | Mueve un extremo; el otro queda fijo |
| `DIVIDEMURO` | Divide el espacio entre dos puntos en N partes iguales con muros perpendiculares (radiales, si los dos puntos están en la misma cara o eje de un muro curvo); con `L` fija su longitud, sin ella llegan al muro de enfrente |
| `BORRATRAMO` | Borra el tramo de muro entre dos cruces (o entre un cruce y el extremo) |
| `PARTEMURO` | Abre un vano a toda altura entre dos puntos: el muro queda en dos |
| `UNIRMURO` | Une dos muros alineados del mismo espesor; el primero conserva su identidad y recibe las carpinterías del segundo |

Si una edición dejaría una carpintería fuera del muro, la orden se detiene y no cambia nada.

**Propiedades.** `PROPIEDADESARQ` abre la ficha BIM del muro, pilar, carpintería o recinto designado; se designa por su contorno, su símbolo o su rótulo. Los cambios conservan la identidad del elemento y se deshacen en un paso. `EDITARARQ` hace lo mismo y, sin ficha disponible, edita los datos del muro por la línea de órdenes.

**Cota a los muros vecinos y candado.** Al seleccionar un muro recto salen, además de su longitud y su espesor, sus cotas **Vecino A** y **Vecino B**: la distancia libre, de cara a cara, hasta el muro paralelo más próximo de cada lado (A, a la izquierda del sentido del muro). Pulse la cota y escriba otra medida: el muro se traslada, y sus esquinas y los muros que acometen a él en T le siguen, en un solo `Deshacer`.

![Cotas de un tabique a sus dos vecinos.](figuras/v14943/cotas_vecinos_planta.png)

El botón del **candado**, junto a cada cota a vecino, la bloquea: desde entonces el muro **sigue a ese vecino**. Si el vecino se mueve, con sus cotas, la paleta, sus agarres o las órdenes de IngeCAD, el muro se mueve lo mismo, en el mismo `Deshacer`. Si se mueven los dos juntos, no cambia nada. Para cambiar una medida bloqueada, quite antes el candado. Una copia del muro no lleva el candado. `COTAVECINO` hace lo mismo por la línea de órdenes: designe el muro, elija el lado y escriba la distancia, `C` (candado) o `Q` (quitarlo).

**Ficha única: FICHAARQ.** Una sola orden para lo que tenga seleccionado:

- **un elemento**: su ficha completa, la del doble clic;
- **varios iguales** (muros, pilares, puertas o ventanas del mismo tipo, recintos): la ficha del primero. Al aceptar, **solo lo que cambie** se aplica a todos; lo demás de cada uno se conserva;
- **una mezcla**: un cuadro con los grupos de la selección. **Editar…** abre la ficha del grupo; **Solo este grupo** deja seleccionados solo esos elementos.

![Ficha de una selección con un muro y cinco ventanas.](figuras/v14943/ficha_mezcla.png)

`-FICHAARQ` pregunta lo mismo por la línea de órdenes.

**Menú del botón derecho.** Con elementos del plugin seleccionados, el menú de IngeCAD lleva arriba la sección **Arquitectura**, con las órdenes que valen para lo seleccionado: la ficha, la cota a los vecinos, crear otro igual, dividir el muro, copiar a otras plantas, etiquetar, la resistencia al fuego, la fase de reforma o los puntos de una escalera. Cada entrada lanza la orden con la selección.

![Menú del botón derecho con un muro seleccionado.](figuras/v14943/menu_contextual.png)

**Categoría del muro.** `MURO`, su ficha y `TIPOSMURO` ofrecen **Fachada**, **Partición**, **Medianera** y **Muro de sótano**, que van a las capas `ARQ-MUROS`, `ARQ-PARTICIONES`, `ARQ-MEDIANERAS` y `ARQ-SOTANO`. Cambiar la categoría cambia la capa y conserva la identidad BIM. Al exportar, la partición es `IfcWall` PARTITIONING; la fachada, USERDEFINED con ObjectType EXTERNALWALL; la medianera, USERDEFINED con PARTYWALL; y el muro de sótano, USERDEFINED con BASEMENTWALL, como los escribe un modelador IFC de referencia y como los piden los programas de cálculo energético. Fachada, medianera y sótano son exteriores (`IsExternal`), y medianera y sótano llevan su marca (medianera, contacto con el terreno). `LINEASAMURO` usa las mismas categorías.

**Muro hasta un nivel.** Por defecto, el muro tiene **altura fija**, como siempre. En su ficha se puede elegir **Hasta un nivel**, con nivel base, nivel superior y un desfase en cada uno; la altura resultante se muestra sin poder editarla:

`altura = elevación superior + desfase de coronación − elevación base − desfase de base`

Si cambia la elevación de un nivel, se recalculan los muros, forjados y recintos afectados con un solo `Deshacer`. No se acepta una altura nula o negativa, un nivel eliminado ni un cambio que deje sin cabida a una carpintería. Un muro que atraviesa varias plantas se dibuja en cada una, con los huecos de esa planta, y cada recinto toma solo su tramo. Las carpinterías de ese muro se sitúan respecto a su arranque: en una planta alta, indique el antepecho medido desde la base del muro.

## Barandillas, antepechos y vallados: DEFENSA

`DEFENSA` dibuja barandillas, balaustradas, barandillas de vidrio, antepechos (petos) y vallados igual que un muro: por puntos, por una cara o por el eje. Forma encuentros con los muros y **cierra recintos**, por ejemplo una terraza limitada por su barandilla. Empieza como barandilla de 0,05 m de espesor y 1,10 m de altura. Opciones:

- `Barandilla`, `baLaustrada`, `VIdrio`, `antePecho` y `MAlla` cambian el tipo y sus valores de partida. El antepecho es macizo, de 0,15 m.
- **Barandilla de listones** (`LIstones`): listones verticales de 8 cm de ancho bajo el pasamanos, con el 55 % de huecos de partida (`Huecos` lo cambia).
- **Barandilla de vidrio** (`VIdrio`): un vidrio continuo de 2 cm bajo el pasamanos, a lo largo de toda la defensa. No tiene huecos.
- **Vallado de malla** (`MAlla`): el de simple torsión de una parcela. Empieza con 2,00 m de altura, postes de 5 × 5 cm cada 2,50 m como mucho y la malla entre ellos. Como no es una barrera de protección, no avisa del DB-SUA 1. En el IFC es un `IfcRailing` USERDEFINED «Vallado de malla de simple torsión».
- **Albardilla** (`ALbardilla`, solo en un antepecho): `Ninguna`, `Plana` o con caída a la `Izquierda` o a la `Derecha`, mirando en el sentido en que se dibujó. Vuela 3 cm a cada lado (`VUelo` lo cambia, hasta 20 cm); en una esquina en inglete, las albardillas de los dos antepechos se encuentran sin solaparse. 5 cm de canto si es plana, y de 5 a 3 cm si tiene caída. En el IFC es un `IfcCovering` propio (USERDEFINED «Albardilla») sobre su antepecho, con su medición; la ficha del antepecho la indica.
- `Huecos` fija la proporción de huecos del alzado, en %. En 3D, la barandilla se construye con pasamanos y montantes dentro de la misma huella que se ve en planta.
- `Altura`, `Espesor`, `Cota` y `Referencia` funcionan como en MURO. Si la altura no llega a 1,10 m, avisa de lo que pide el DB-SUA 1: 0,90 m si el desnivel no supera 6 m, y 1,10 m en los demás casos.

Una defensa va en la capa `ARQ-DEFENSAS` y no admite carpinterías. Es un muro con la categoría «Defensa», así que se edita con las mismas órdenes que un muro. Se exporta como `IfcRailing` (GUARDRAIL o BALUSTRADE); el antepecho, como `IfcWall` PARAPET.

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

## Pilares

Revise sección, dimensiones, giro y cota. **El recubrimiento con partición se ofrece en 2D**; los datos de aislamiento se ofrecen en el modo con normativa. Cambiar de modo conserva los datos del pilar.

![PILAR: ficha con vista previa en el modo 2D.](figuras/auditoria14960/pilar_2d.png)

*PILAR: ficha con vista previa en el modo 2D.*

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
- **`P` a distancia de dos paramentos:** se designan dos caras de muro (o líneas) y se hace clic en la esquina; las caras del pilar quedan a las distancias indicadas. Es el caso habitual de fachada, con 0,05 m. Basta con un solo clic en la esquina exterior de dos muros: el pilar queda dentro de los muros, a las distancias indicadas de las dos caras, con el ángulo de una de ellas. Salvo con aislamiento por el exterior, en fachada el pilar no se enrasa con la cara exterior, para no crear un puente térmico; se retranquea al menos 5 cm hacia dentro. En una esquina interior o en cualquier otro punto, se siguen designando las dos caras.
- **`U` a distancia de un paramento:** una cara y un punto a lo largo de ella.
- **`C` recubrimiento:** añade un forro alrededor de la sección. Un pilar aislado se recubre entero; si corta un muro, solo la parte que queda fuera de él, y el muro ocupa el resto. En fachada, el forro se dibuja solo en las caras libres hacia el interior: un pilar centrado en una fachada no lleva partición por fuera del edificio. El criterio respeta la cara por la que se dibujó el muro, los patios declarados y las fachadas curvas; en un edificio abierto en el que no se pueda decidir el lado interior, se avisa y no se adivina. En el IFC, el revestimiento mide su superficie vista.

Cada pilar es un solo paso de `Deshacer`, con los muros y recintos ya actualizados. En el cálculo de superficie útil, los pilares de hasta 100 cm² de sección no se descuentan.

**Partición de recubrimiento.** La ficha de `PILAR` y `-PILAR` ofrecen la partición que forra el pilar: un tipo de partición o un espesor a mano, y su material. Para los pilares nuevos, el valor inicial es 7 cm. La partición ocupa las caras libres del pilar sin invadir los muros, y los recintos se recalculan al editarla. La orden y su regeneración se deshacen en un solo paso. En el perfil Modelo Térmico se ofrece además el aislamiento del pilar. Al trabajar en Planos 2D, los valores de aislamiento que ya tenga un pilar se conservan aunque no se vean.

**Pilares metálicos.** Un perfil (`HEB 200`, `IPE 300`…) tiene siempre las medidas del catálogo. Si escala un conjunto, el pilar se mueve y cambia de altura con él, pero conserva su sección y la orden lo avisa. Para cambiarla, elija otro perfil en la ficha.

## Ejes estructurales: rejillas

**EJES** (o `REJILLA`) dibuja la malla de ejes de una vez: origen, ángulo y separaciones en cada dirección, como lista o en la forma `3x5,40 4,20` (tres vanos de 5,40 y uno de 4,20). Una dirección se numera (1, 2, 3…) y la otra con letras mayúsculas, saltando I, O y Ñ; después de Z siguen AA, AB… Admite prefijo y sufijo. Los ejes sobresalen del contorno, llevan burbuja (círculo o hexágono) con su identificador en uno o ambos extremos y van en la capa `ARQ-EJES`, en trazo y punto gris fino. La opción «Suelto» crea un eje por dos puntos. Se acotan solos (cadena y total) y las cotas se regeneran al mover un eje.

**Ficha de la rejilla.** Indique primero cuántos ejes hay en X y en Y; aparece una tabla con la distancia de cada vano, que puede ser distinta en cada uno, con el total de cada dirección y el botón «Todas iguales». Al aceptar, la malla completa sigue al cursor: pulse el punto de inserción (con referencias a objetos o escribiendo coordenadas) y, si lo desea, dé el giro. En `EDITAREJE`, la opción «Separaciones» cambia la distancia de un vano y desplaza los ejes siguientes junto con sus pilares, en un solo `Deshacer`.

**EDITARCOTA** edita una sola **cota** de la rejilla: designe los dos ejes contiguos que la limitan, teclee la nueva separación en metros y elija **a qué lado** afecta el cambio: `Siguiente` mueve el eje posterior y los que le siguen (el valor por defecto), `Anterior` mueve el eje anterior y los previos hacia el otro lado, y `Repartir` mantiene fijos los dos extremos de la rejilla y reparte el cambio entre los demás vanos. Todo en un solo `Deshacer`, con burbujas, ejes y cotas regeneradas. **BORRARREJILLA** borra la rejilla completa de una vez, sin designar eje por eje: retira todas las entidades de la capa `ARQ-EJES` en un solo `Deshacer`, sin tocar otras capas ni los pilares (que están en su propia capa). Si hay varias rejillas, designe un eje de la que quiere borrar o elija «Todas». Si la única rejilla está bloqueada, la orden informa y termina sin modificarla.

**EDITAREJE** mueve un eje, cambia sus extremos y su burbuja o renumera desde él. **PILARESENEJES** coloca pilares de la sección elegida en todas las intersecciones o en las de una zona, en un solo `Deshacer`. Un pilar colocado en una intersección guarda su **marca** (por ejemplo `B-3`), que se ve en su ficha y se exporta; al mover el eje, sus pilares lo siguen. Si mueve ejes con órdenes genéricas de IngeCAD y algún pilar no los sigue, `ACTUALIZAEJES` los pone al día. IngeTrazo no admite todavía rejillas en el IFC: viajan como datos en el `.arqbim` y la marca del pilar aparece en su nombre (`[B-3]`).

**Copiar.** Al copiar una rejilla entera, con o sin el edificio, la copia es otra rejilla con las mismas marcas y sus pilares se vinculan a ella. Al copiar solo ejes de una dirección, se añaden a la misma rejilla con la siguiente marca libre.

## Puertas, ventanas y huecos

**Hoja y hueco no son la misma medida.** Elija la apertura y escriba las medidas de hoja; el cerco y los fijos determinan el hueco resultante. Compruebe juntos el alzado, la planta, la hoja principal y el lado de apertura. Para llegar al cerco, los tapajuntas y los herrajes, desplace la zona de campos hacia abajo.

![PUERTAARQ: medidas de hoja, hueco resultante y vistas de la misma puerta.](figuras/auditoria14960/puerta.png)

*PUERTAARQ: medidas de hoja, hueco resultante y vistas de la misma puerta.*

![VENTANAARQ: apertura, dimensiones y antepecho de la ventana.](figuras/auditoria14960/ventana.png)

*VENTANAARQ: apertura, dimensiones y antepecho de la ventana.*

`CARPINTERIA` inserta puertas (IfcDoor), ventanas (IfcWindow) y huecos sin carpintería en un muro o partición. Cada una abre su hueco en el muro, en planta y en 3D, y lo acompaña si el muro se mueve. El tipo se elige en su ficha o con las opciones `P`, `V` y `H`; el tipo **Armario** (o la opción `AR`) pasa la orden a `ARMARIOBIM`, que tiene su propia ficha. `PUERTAARQ`, `VENTANAARQ` y `HUECOARQ` son la misma orden con ese tipo de partida: no están en el menú, pero se pueden escribir.

**Representación en planta.** Las puertas se dibujan con las jambas del cerco con su rebaje, la hoja con su grueso (4 cm) y el arco de giro. Las ventanas se dibujan con el cerco visto desde arriba, de jamba a jamba y con su fondo real (7 cm si no se indica otro, o el espesor del muro si es menor), las jambas, los perfiles de cada hoja con su vidrio, la marca de encuentro entre hojas y el alféizar cerrando el hueco. Las correderas muestran sus carriles. El símbolo se regenera con la carpintería: si cambia el muro o la ficha, cambia el dibujo. En 3D, la carpintería se construye con sus piezas reales, a partir de los mismos datos: el marco (un anillo alrededor del hueco; en las puertas, con un umbral de 5 mm), las hojas donde cierran, los perfiles y el vidrio de cada hoja de ventana y el alféizar. Cada pieza lleva su material; el vidrio se ve translúcido en IngeTrazo.

**Elegir la apertura.** Arriba de la ficha hay un dibujo de cada apertura: fija, abatible, oscilobatiente o corredera, con sus hojas. Pulse uno y se rellenan los campos «Apertura» y «Hojas». Para otro número de hojas, escríbalo en su campo.

![Ficha de una ventana con mallorquina: arriba, los dibujos de apertura y de protección.](figuras/v14936/ficha.png)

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

**Valores de partida.** Puerta de una hoja de 825 mm, cerco de 3 cm (hueco de 0,885 m) y 2,10 m de altura. Ventana de 1,20 × 1,20 m, dos hojas abatibles, cerco de 5 cm de ancho y 7 cm de fondo, antepecho de 0,90 m y alféizar. Hueco de 0,90 × 2,10 m.

**Hojas y accesibilidad.** UNE 56803 normaliza las hojas de 625, 725 y 825 mm; la de 925 mm es una medida comercial y el programa lo avisa. Al crear una puerta se muestra su paso libre: el DB-SUA pide 0,80 m en el marco y 0,78 m con la hoja abierta para un itinerario accesible. El valor real depende del cerco del fabricante.

**En muros curvos** la carpintería es plana: va sobre la cuerda entre las dos jambas, que son radiales. El ancho que se indica es el de la carpintería (la cuerda). Si la curva es tan cerrada que el cerco no cabe en el espesor del muro, el programa lo avisa.

En planta, el símbolo (hoja y giro, cerco, vidrio, alféizar) se dibuja en la capa ARQ-CARPINTERIA y se agrupa con la carpintería.

**Manillas.** En las puertas abatibles, cada hoja activa lleva manillas por las dos caras. En las puertas de dos hojas, la opción «Hojas con manillas por ambas caras» permite ponerlas solo en la hoja activa (por defecto) o en las dos; la hoja principal se conserva. En las ventanas abatibles y oscilobatientes se elige una o dos manillas interiores en la hoja principal. Con dos, la altura que se escriba es la del centro de la pareja; con 0 se reparten a tercios de la hoja. Si no caben, la ficha lo dice y no acepta esas medidas. Las correderas conservan un solo herraje, también representado con la L compartida. Las mismas opciones están en `-CARPINTERIA`, `-PUERTAARQ` y `-VENTANAARQ`. Las manillas aparecen también en las secciones, los alzados y el modelo 3D. Los brazos de 5 y 12 cm se miden sobre el eje de la L; la sección cuadrada es de 12 mm. La caja que la rodea es mayor y solo sirve de referencia: su volumen no se utiliza como volumen de material. La manilla conserva las medidas de sus brazos; si no cabe en la hoja, se rechaza la combinación y se explica el motivo. La puerta conserva la palanca perpendicular al canto libre. La ventana cerrada (0°) lleva la palanca vertical; al abrirla se representa como la de puerta. La altura indica el pivote de accionamiento, no el centro de su caja envolvente. En las hojas curvas, la L se coloca en su tangente y no se curva con el marco.

**Precisión de la curva.** «Precisión de la curva (flecha máxima)» es la separación admitida entre el arco y los segmentos que lo representan. Solo se activa, o se pregunta por la línea de órdenes, al elegir geometría curva; no afecta a una carpintería plana.

**Carpintería en muros curvos.** La ficha de carpintería permite elegir **plana** (en la cuerda entre las jambas) o **curva**: la ventana fija, la ventana corredera y la puerta corredera siguen el arco del muro, con el mismo facetado en planta y en 3D. Las puertas y ventanas abatibles curvas no se admiten (aviso). El ancho y la posición se miden sobre el arco, por el eje o por una cara. La posición en el espesor admite también **«a distancia»**: un retranqueo desde la cara de apertura o la opuesta, que debe caber en el espesor. `CURVAMURO` conserva las carpinterías y su posición. El IFC de IngeTrazo todavía no conserva las dimensiones ni las relaciones de los huecos curvos.

### Contraventanas, mallorquinas y persianas

La segunda fila de dibujos de la ficha añade una protección exterior a la puerta o la ventana. Es un elemento propio del modelo: se ve en planta, alzados y 3D, se mide y sale en el IFC.

![Mallorquina, persiana a media altura y contraventana corredera, en alzado y en planta.](figuras/v14936/alzado_planta.png)

| Campo | Qué hace |
| --- | --- |
| **Elemento** | Contraventana (tablero ciego), mallorquina (lamas) o persiana enrollable |
| **Apertura** | Abatible o corredera, en contraventanas y mallorquinas |
| **Hojas** | «Según el ancho» pone una hasta 0,70 m (1,00 m en correderas) y dos si es mayor. Abatibles, hasta 4; correderas, 1 o 2 |
| **Se dibuja** | Abierta o cerrada. No cambia la medición ni la marca |
| **Bajada** | De 0 % a 100 %, en persianas |
| **Cajón** | Compacto: va dentro del hueco y el cerco baja esa altura. Exterior: cajón y guías sobre la fachada. En el dintel: no se dibuja |
| **Material** | Madera en contraventanas y mallorquinas; aluminio en persianas, salvo que escriba otro |

- **Sitio para la persiana.** Con cajón compacto o en el dintel hacen falta 3 cm entre el cerco y la cara exterior. Si no los hay, la ficha lo dice: retranquee el cerco o elija el cajón exterior.
- **Hojas abiertas.** Si una hoja choca con otra carpintería del mismo muro o sobresale de su extremo, `ARQVALIDAR` y `EXPORTARBIM` lo avisan. Con tres o cuatro hojas, se pliegan sobre la fachada a cada lado.
- **Con una sola hoja**, la contraventana abre hacia la jamba de la bisagra.
- **DB-HE 1.** El campo «Protección móvil» se rellena solo con lo que haya dibujado. El factor solar del conjunto lo da el fabricante.
- **Quitarla:** elija «Ninguna».

Para cambiarla en una ventana ya colocada use `PROPIEDADESARQ`. `-CARPINTERIA` y `-VENTANAARQ` preguntan lo mismo por texto. Para ponerla en muchas a la vez, guárdela en una tipología de `TIPOLOGIAS` y aplíquela.

### Tapajuntas y espesor del muro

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
La ficha muestra las caras realmente construidas antes de aceptar.

### Fijos laterales y montante

En el grupo **Fijos laterales y montante superior** de la ficha de una puerta o ventana se escriben las medidas de los fijos de cada lado y del montante, desde el borde del hueco y con su cerco. Cero es sin fijo. El hueco crece con ellos; la hoja no cambia.

![Puerta con dos fijos laterales y montante.](figuras/v14939/ficha_puerta.png)

- Todo va en un mismo cerco, con un vidrio en cada fijo. La parte que se abre conserva su apertura, su manilla, su contraventana o persiana y sus tapajuntas.
- **En planta** se ven los fijos laterales; el montante, no, porque queda por encima del corte.
- Iluminan pero no ventilan. Una puerta con fijos cuenta como puerta de vidrio en el DB-SUA 2.
- En el plano de carpintería, en las mediciones y en el IFC (`PartitioningType` definido por el usuario) se describen sus medidas.
- No se admiten en carpinterías curvas, en vanos ni en armarios.

### Lamas fijas, aletas y toldo

En el grupo **Lamas fijas, aletas y toldo** de la ficha de una puerta o ventana se añaden los elementos de sombra que van delante del hueco. Cada uno se dibuja en planta, alzado y 3D, se mide y llega al IFC como `IfcShadingDevice` de su carpintería.

![Ventana con lamas verticales, aleta y toldo.](figuras/v14940/ficha_sombras.png)

- **Lamas fijas**, horizontales o verticales, sobre dos montantes a la distancia de la fachada que elija. En las horizontales el ángulo β las inclina hacia abajo por fuera; en las verticales, σ las gira desde la normal a la fachada, en sentido horario visto desde arriba. Su sombra sale de la tabla 18 del DA DB-HE/1.
- **Aletas** a uno o a los dos lados, con su fondo. Su sombra se calcula con la geometría cuando hay clima de referencia (véase «Sombra de los huecos»).
- **Toldo** sobre el hueco, dibujado desplegado con su salida e inclinación. Es una protección móvil: entra en el g con la protección, como la persiana.
- No caben con una contraventana delante, ni el toldo con el cajón exterior de una persiana: la ficha dice por qué.

## Armarios: ARMARIOBIM

La ficha distingue la colocación del frente, la división de hojas y el maletero. En el modo de tramo designado, el frente utiliza el espacio libre entre mochetas; la longitud máxima actúa como un tope. Los herrajes del armario son tiradores, no manillas de puerta.

![ARMARIOBIM: frente en partición, hojas y maletero.](figuras/auditoria14960/armario.png)

*ARMARIOBIM: frente en partición, hojas y maletero.*

`ARMARIOBIM` tiene tres modos. El inicial es **Frente en partición**.

**Frente en partición.** Designe la cara frontal para llenar el tramo libre entre mochetas con hojas iguales. El tamaño objetivo determina cuántas hojas caben; puede forzar número par. «Longitud máxima» limita el ancho desde el extremo más próximo al clic, sin mover las mochetas: el sobrante sigue siendo partición. El maletero añade una fila hasta la coronación del muro, con división inicial a 2,10 m, y conserva un único recinto con el dormitorio. Ficha y `-ARMARIOBIM` ofrecen las mismas opciones. Para cambiar apertura o maletero de varios objetos, use «Modificar selección»; `MEMORIACARP` → «Armarios» permite editarlos en tabla y después actualizar el plano. Los modos Adosado y Nicho se conservan. La ficha muestra la altura resuelta y rechaza las combinaciones sin cabida.

**Adosado.** Designe la cara del muro y la posición, y fije ancho, fondo, altura, material y hojas (abatibles o correderas). Ocupa planta delante del muro, **no lo corta**. Según el criterio de PARAMETROSARQ > General, «Armarios en la superficie útil», cuenta como superficie útil («Computan», por defecto: el Decreto 10/2019 de Extremadura solo descuenta tabiques y divisiones, pilares y conductos de más de 100 cm², el suelo de menos de 1,50 m de altura libre y la escalera; los armarios los trata como mobiliario) o se descuenta («Descuentan», como división interior fija). El espacio IFC del recinto llega siempre hasta los muros, con el armario dentro, porque así lo exigen los generadores del modelo analítico para el cálculo energético. El modo **Empotrado / nicho** rebaja el espesor del muro. Un nicho en una fachada, medianera o muro de sótano quita espesor al muro y debilita su aislamiento térmico y acústico, así que ARMARIOBIM y la exportación avisan. Ambos modos requieren un muro recto. Se exporta como `IfcBuildingElementProxy` (tipo ARMARIO\_FIJO), con sus frentes como `IfcDoor`. El mobiliario del catálogo conserva sus clases físicas declaradas, entre ellas `IfcFurniture`.

**Empotrado o nicho.** Designe el muro o la partición anfitriona y rellene la ficha: ancho, fondo, altura, cota de base, número de hojas y apertura (corredera o abatible). El armario es un **nicho** que no atraviesa el muro: este conserva el espesor restante en planta, en 3D y en sus cantidades, y los frentes se exportan como puertas de armario. Si después reduce el espesor del muro, la orden avisa antes de que el nicho llegue a atravesarlo.

## Forjados

La **cara superior** se mide respecto del nivel; el espesor se desarrolla hacia abajo. Por ejemplo, con cara superior 0,00 m y espesor 0,20 m, la cara inferior queda 0,20 m por debajo del nivel. Los contornos y huecos se designan después en planta.

![FORJADO: clase, espesor y cara superior respecto del nivel.](figuras/auditoria14960/forjado.png)

*FORJADO: clase, espesor y cara superior respecto del nivel.*

`FORJADO` crea un forjado **horizontal**: indique nombre, material, espesor y desfase de la **cara superior** respecto al nivel activo (el espesor crece hacia abajo). Dibuje el contorno en planta y pulse Intro; con la opción `Hueco` dibuje cada hueco y ciérrelo con Intro; otro Intro confirma todo. Esc cancela; `Retroceder` o `U` quita el último punto. Se admiten contornos cóncavos con huecos interiores que no se corten. `HUECOFORJADO` añade un hueco a un forjado existente. `BORDEFORJADO` cambia el **borde de un lado**: designe el forjado cerca de ese lado. **Escalonado**: el canto se retranquea en cada escalón, de arriba abajo, como una cornisa (`eScalones` y `Retranqueo` por escalón). **Descolgado**: un descuelgue (zuncho o frente) bajo la cara inferior, de la altura de `Descuelgue` y el ancho de `Retranqueo`. **Recto** lo devuelve a canto recto. Cada lado es un Deshacer; el 3D, el volumen y el IFC salen de ese borde, y la ficha del forjado los resume en `ARQ_Forjado`. Cada forjado tiene clase: forjado entre plantas (se exporta como IfcSlab FLOOR), solera apoyada en el terreno (BASESLAB, exterior y en contacto con el terreno) o cubierta plana (ROOF, exterior); se elige en la ficha o, antes del primer punto, con las opciones Forjado, Solera o Cubierta.

Las propiedades (nombre, material, clase, espesor, desfase, quitar huecos) se cambian con `PROPIEDADESARQ`. El sombreado del forjado guarda su contorno real: no lo borre como si fuera auxiliar. FORJADO sigue siendo horizontal; la cubierta inclinada se crea con CUBIERTAARQ. El falso techo se define en el recinto y se representa y exporta desde ese límite superior. La ficha de `FORJADO` se abre con los valores de PARAMETROSARQ > Forjados, y CUBIERTAARQ crea la cubierta plana o inclinada según PARAMETROSARQ > Cubiertas.

### Doble carpintería

En rehabilitación es habitual dejar la ventana existente y poner otra por fuera, casi siempre corredera. En el grupo **Doble carpintería** de la ficha marque «Añadir la segunda carpintería»: elija su apertura (corredera, abatible o fija), sus hojas, su cerco, sus materiales y, para el DB-HE, su U y la resistencia de la cámara entre las dos (Rs).

![Ficha con la doble carpintería.](figuras/v14941/ficha_doble.png)

- La segunda va enrasada con la cara exterior del muro, en el mismo hueco. Mueva la existente hacia el interior con su posición en el espesor; si no caben las dos, la ficha lo dice.
- En planta se dibujan las dos; en 3D y en el IFC son dos ventanas que rellenan el mismo hueco.
- **U del conjunto** (UNE-EN ISO 10077-1, a la que remite el DA DB-HE/1): U = 1 / (1/U1 − 0,13 + Rs − 0,04 + 1/U2). Sin U2 o sin Rs, la U queda pendiente y el panel lo dice.
- **g del conjunto**: decláralo en la pestaña DB-HE 1. Para dos vidrios sencillos, la tabla 11 del DA da 0,68.
- La sombra se calcula desde el vidrio de la exterior.
- No se combina con una persiana de guías en el hueco.

### Obstáculos remotos: OBSTACULOARQ

Los edificios de enfrente, un muro de la parcela o un arbolado denso dan sombra. Dibuje su contorno en planta con una polilínea cerrada, ejecute `OBSTACULOARQ`, indique su altura, la cota de arranque y un nombre, y designe la polilínea. Se convierte en un prisma, en la capa `ARQ-OBSTACULOS`. La polilínea original se borra, todo en un `Deshacer`.

![Bloque de enfrente al sur de la casa.](figuras/v14941/emplazamiento.png)

El obstáculo cuenta en la sombra de los huecos y en el perfil de obstrucción; llega al IFC como `IfcShadingDevice` «Obstáculo remoto», colgado de la parcela y no de una planta, y no se mide ni se presupuesta. `-OBSTACULOARQ` hace lo mismo por la línea de órdenes.

### Balcones: BALCON

`BALCON` crea un balcón o voladizo: elija en su ficha el vuelo, el canto, la cota y la defensa, y señale dos puntos del frente sobre la cara de la fachada y el lado hacia el que vuela. Crea un forjado de la clase «balcón» y una barandilla, balaustrada o antepecho en sus tres bordes libres, en un solo `Deshacer`. Después se edita como forjado y como defensa.

![Balcón de la planta primera sobre una ventana, y lamas con aleta en otra.](figuras/v14940/planta.png)

El balcón sombrea las ventanas de la planta de debajo: véase «Sombra de los huecos» en el DB-HE 1.

## Cubiertas, estructura y pluviales

**Lea primero la planta y la sección de la derecha.** La pestaña Cubierta contiene nivel, desfase, espesor y pendiente general. Active «Ajustar cada faldón por separado» para definir sus lados. Las coordenadas de paños manuales son locales al contorno.

| Pestaña | Qué se decide |
| --- | --- |
| Cubierta | Modo, nivel, pendiente general, vuelo y espesor |
| Lados | Papel, pendiente, arranque y vuelo de cada borde |
| Contorno y paños | Fuente y definición manual cuando procede |
| Representación | Apariencia de la planta, acabados y opciones de dibujo |

![CUBIERTAARQ: cubierta a cuatro aguas del ejemplo, con pendiente del 50 %.](figuras/auditoria14960/cubierta.png)

*CUBIERTAARQ: cubierta a cuatro aguas del ejemplo, con pendiente del 50 %.*

![CUBIERTAARQ: edición por lados y su correspondencia con el esquema.](figuras/auditoria14960/cubierta_2.png)

*CUBIERTAARQ: edición por lados y su correspondencia con el esquema.*

![PLUVIALCUBIERTA: datos de dimensionado y distribución de la red.](figuras/auditoria14960/pluviales.png)

*PLUVIALCUBIERTA: datos de dimensionado y distribución de la red.*

`CUBIERTAARQ` toma un contorno cerrado y los patios que correspondan. También
permite el tipo plano; no transforme un FORJADO horizontal para suponer un
forjado inclinado. Los valores de partida están en PARAMETROSARQ > Cubiertas.

- Revise el tipo, la planta, el desfase de arranque, el espesor y el vuelo.
- Para la inclinada, empiece por la pendiente general. El detalle por lado
  permite resolver pendientes distintas o lados sin faldón (medianeras/piñones).
- La pendiente admite porcentaje o relación m/m en los campos preparados para
  ello: 32 % equivale a 0,32 m/m. Revise la figura y la unidad del campo; no
  interprete 32 como 32 m/m.
- El resultado se deriva del contorno real y de sus lados. Patios, arranques y
  combinaciones incompatibles se rechazan con un motivo; no se rellena el patio
  con una cubierta supuesta ni se cambia el modelo para forzar una solución.
- `CUBEDIT` edita la misma cubierta conservando su identidad. Sus curvas,
  flechas, cotas, rótulos y cuadros se regeneran desde esa definición.
- `CUBCSV` exporta el cuadro a una ruta elegida; `-CUBCSV` recibe la ruta por texto.

Para un muro hasta la cubierta, elija esa restricción en la ficha del muro y
su cubierta de referencia. La altura procede de la superficie inferior real;
no escriba una altura máxima rectangular para sustituir un hastial. El recinto
usa sus límites reales y el alzado o sección proyecta las mismas caras.

`PLUVIALCUBIERTA` ofrece el trazado y cuadro de evacuación de cubierta según
los parámetros admitidos. Revise intensidad, superficie servida, pendiente y
capacidad de las secciones elegidas. Una propuesta rechazada no debe sustituirse
por un diámetro inventado. Las funciones de cálculo son ayudas del alcance
implementado, no una revisión completa del DB-HS ni de una instalación real.

`ESTRUCTURACUBIERTA` y `ESTRUCTURAVERIFICAR` pertenecen a los modos que las
ofrecen. La comprobación de barras no sustituye al cálculo estructural completo,
a sus apoyos o uniones ni al criterio del técnico. El cambio de modo no modifica
una cubierta ya guardada ni elimina su subestructura.

**Ventanas de tejado y buhardillas.** `VENTANATEJADO` (abreviatura `VJ`) y `BUHARDILLA` (`BH`) abren una ficha con sus medidas y después piden el sitio: el centro de la ventana, o el centro del frente de la buhardilla. La pieza se orienta sola con su faldón. Puede colocar varias seguidas; `Intro` termina.

![Planta de la cubierta con una buhardilla y tres ventanas de tejado, y su alzado con cotas de alturas.](figuras/v14938/planta_alzado.png)

- **Mientras mueve el cursor se ve la pieza en su sitio.** Si ahí no cabe, se ve un aspa; al pulsar, la orden dice por qué.
- **Se manejan como cualquier dibujo.** Muévalas, cópielas o bórrelas con las órdenes de IngeCAD, o arrástrelas con su agarre central. El hueco de la cubierta las sigue, en el mismo `Deshacer`.
- **Doble clic abre su ficha**, no la de la cubierta. Por texto, use `-PROPIEDADESARQ`.
- **Si mueve, gira, refleja o copia la cubierta, van con ella.** Si cambia la cubierta y una pieza deja de caber, no se borra: queda en rojo, sin abrir hueco y sin exportarse, y `ARQVALIDAR` dice el motivo.

![Fichas de la buhardilla y de la ventana de tejado.](figuras/v14938/fichas.png)

| Pieza | Qué se elige |
| --- | --- |
| Ventana de tejado | Ancho, largo medido por el faldón, apertura (proyectante, giratoria o fija), marco, material |
| Buhardilla | Ancho, altura del frente, cubierta (a dos aguas, a un agua o plana), pendiente, vuelo, espesores y su ventana |

El antepecho de la buhardilla se mide desde el faldón, en la cara exterior del frente. Una cubierta a un agua debe tener menos pendiente que el faldón. La buhardilla entera debe caber en un solo faldón: no puede pasar de la cumbrera ni cruzar una lima.

**En el modelo.** La ventana es un `IfcWindow` (SKYLIGHT) que rellena su hueco de la cubierta. La buhardilla son sus paredes, su ventana y su cubierta, apoyadas exactamente en el faldón. Todo entra en las mediciones, y la superficie de la cubierta se mide sin los huecos.

**En el DB-HE 1.** El alero de la cubierta cuenta como voladizo de las ventanas de debajo. La K del edificio cuenta las ventanas de tejado y las buhardillas con la U que escriba en su ficha. Sin ella, la comprobación queda pendiente. El plugin no calcula la ganancia solar de los huecos de la cubierta: si los hay, el qsol,jul queda pendiente.

**En la estructura.** Si la estructura lleva brochales, cada hueco tiene dos, arriba y abajo, que recogen los pares cortados y los llevan a los pares enteros de los lados. `ESTRUCTURAVERIFICAR` comprueba los brochales y esos pares con la carga añadida. Sin brochales, o si a un lado no hay un par entero cerca, los pares cortados salen «SIN DATOS» y `ARQVALIDAR` lo avisa. El peso de la buhardilla no se calcula: sus brochales y los pares que la reciben quedan «SIN DATOS» hasta que usted lo compruebe.

![Brochales de una buhardilla y dos ventanas de tejado.](figuras/v14939/brochales.png)

**En el plano de carpintería y en la habitabilidad.** Las ventanas de tejado llevan la marca T; las de buhardilla, una V propia. Cuentan para la iluminación y la ventilación del recinto que tienen debajo, si no hay un forjado entre los dos; si una coge dos recintos, se reparte. Una ventana de tejado fija ilumina pero no ventila.

**Peto.** En la ficha de la cubierta indique la altura del **peto** sobre la cubierta (0 = sin peto) y su espesor (0,15 m). Vale para cubiertas planas e inclinadas, con vuelo o sin él:

- Va en **todo el contorno** o solo en los lados marcados con «Lado n: con peto» (active «Detallar por lado»), como el peto de la fachada principal de una nave. Donde dos lados con peto se encuentran, se unen en inglete; donde el peto acaba, termina en un testero recto.
- Va por el borde de la cubierta, **con su vuelo**, hacia dentro de ese borde; en planta se dibujan su cara interior y sus testeros.
- Se apoya en la **cara superior de cada faldón**: en una inclinada, su base sigue la pendiente.
- La coronación es **horizontal**, a la altura indicada sobre el punto más alto de la cubierta bajo el peto: delante de un alero, sobre su cara interior; en un piñón, sobre lo más alto del piñón.
- Se exporta como un `IfcWall` PARAPET propio de la cubierta, con su medición y los lados que ocupa.

En una cubierta inclinada el peto es poco habitual; en Portugal se usa en ciertos lados como límite, de 0,25 m como mucho. Por eso la comprobación y el IFC avisan («REVISAR») cuando en una inclinada el peto pasa de 0,25 m o está delante de un alero: el agua vierte contra él y necesita un **canalón oculto** tras el peto, punto conflictivo que conviene resolver y revisar con cuidado. En una cubierta plana no se avisa.

**Formación de pendientes de la cubierta plana.** La cubierta mal llamada plana no es horizontal: sobre el forjado, una capa de formación de pendientes lleva el agua a las **cazoletas** con planos de poca pendiente, del 1 al 5 % en el DB HS 1 (tabla 2.9). Con `CAZOLETA` designe, sobre una cubierta plana, el punto de cada cazoleta; puede ir contra el peto. Cada punto es un Deshacer:

- Cada cazoleta recoge la parte de la cubierta que tiene más cerca. La superficie sube desde ella con la pendiente indicada (1,5 % por omisión; opción `Pendiente`) y se resuelve en paños planos: las **limahoyas** llegan a la cazoleta y las **limatesas** separan lo que vierte a cada una, a la misma cota por los dos lados. Ningún paño queda más inclinado que la pendiente × 1,41.
- Las cazoletas quedan a la cota de arranque de la cubierta. La cara inferior es horizontal, a su espesor bajo ellas, y la formación añade su cuña: el volumen y la medición la incluyen, y la orden dice cuánto sube en su punto más alto.
- En planta se dibujan las limas y cada cazoleta con su aspa. El IFC lleva la pendiente, el número de cazoletas y el espesor máximo de la formación en el juego `ARQ_Cubierta`.
- `Quitar` retira la cazoleta más cercana; sin ninguna, la cubierta vuelve a ser horizontal. En la ficha, «Formación de pendientes» cambia la pendiente; con 0 se quita la formación.
- `PLUVIALCUBIERTA` dimensiona entonces una cazoleta y su bajante por cada punto de recogida, con el área que recoge (DB HS 5, tabla 4.8), y comprueba el número mínimo de sumideros de la tabla 4.6. Mientras falten cazoletas, la red queda pendiente con su aviso, sin impedir la cubierta.
- Se avisa («REVISAR») si la pendiente queda fuera del 1 al 5 %.
- Limitaciones: cada cazoleta debe ver entera el área que recoge (en un contorno muy quebrado, añada otra) y aún no se admiten patios en una cubierta con formación de pendientes.

**Pavimento horizontal sobre plots.** En una cubierta plana transitable, el pavimento puede ir flotante sobre soportes regulables (plots), horizontal, mientras el agua sigue corriendo por debajo hacia las cazoletas. En la ficha de la cubierta plana, «Pavimento sobre plots» pide el espesor de la baldosa (0,03 m; 0 = sin pavimento), la altura mínima del plot (0,03 m), el lado de la baldosa (0,60 m) y su material:

- Ocupa la cubierta por dentro del peto. Su cara superior queda horizontal, a la altura mínima del plot más el espesor de la baldosa sobre lo más alto de la cubierta que cubre; los plots crecen hacia las cazoletas.
- En planta se rotula «PAVIMENTO SOBRE PLOTS» con su cota.
- Se exporta como `IfcCovering` FLOORING, con la cota del pavimento, la altura mínima y máxima de los plots, el lado de la baldosa y una estimación del número de plots.
- Avisa («REVISAR») si el peto queda por debajo de la protección del DB SUA 1 sobre el pavimento (0,90 m; 1,10 m si el desnivel pasa de 6 m) y si el pavimento llega a lados sin peto, que necesitan otra protección (`DEFENSA`).

Los canalones y bajantes de cubierta se exportan como `IfcPipeSegment` y las cazoletas como `IfcWasteTerminal`, ya no como `IfcBuildingElementProxy`.

**Tejas en planta.** En la pestaña «Representación», «Tejas en planta» dibuja en cada faldón un **rayado** en el sentido de la pendiente o la **trama de tejas**, con las filas paralelas al alero (capa `ARQ-CUB-TEJAS`). «Material delante de la pendiente» rotula las flechas como «TEJA CERÁMICA · 30 %», con el material de la cubierta. Se rehacen al editar la cubierta.

**Formas que resuelve sola.** Rectangulares, en L, en U, en T (también con los dos hombros alineados) y en cruz, con aleros y piñones, giradas y en coordenadas UTM. Si una combinación no tiene solución, la orden dice por qué.

**Reparto de bajantes.** Si el agua de un alero supera lo que admite un solo bajante, la orden propone repartirla entre varios y pide que lo acepte. Esa aceptación se conserva al mover, girar, reflejar o copiar la cubierta. Cambiar la superficie, la intensidad de lluvia, la pendiente, la sección del canalón o la distancia máxima obliga a aceptar otra vez.

Mientras el reparto está pendiente **no se dibuja ni se exporta ninguna pieza de la red**. Se avisa al cambiar la cubierta, en `ARQVALIDAR` y en `EXPORTARBIM`.

**Piñones oblicuos.** Si un piñón no es perpendicular a su alero, parte del agua llega a su borde, donde no hay canalón. Dibújelo perpendicular o declare ese lado como medianera con canalón.

**Estructura.** `ESTRUCTURACUBIERTA` genera pares, correas y vigas a partir de la cubierta. `ESTRUCTURAVERIFICAR` comprueba flexión y flecha, propone perfiles y exporta a CSV; dice «SIN DATOS» si faltan densidades, clase resistente o apoyos.

## Escaleras

En la ficha, seleccione la forma, la anchura, el desnivel y el reparto de peldaños. La vista previa permite revisar el sentido de subida antes de colocar la escalera. Una advertencia de esta ficha es una comprobación parcial: no sustituye al estudio del itinerario y de la evacuación.

![ESCALERAARQ: geometría, número de contrahuellas y vista previa.](figuras/auditoria14960/escalera.png)

*ESCALERAARQ: geometría, número de contrahuellas y vista previa.*

`ESCALERAARQ` coloca una escalera BIM (IfcStair) en la capa `ARQ-ESCALERAS`
del nivel activo. Se pide el **arranque**, el centro del primer peldaño, y
la **dirección de subida**; la vista previa sigue al cursor.

![Cuatro escaleras hechas con la orden: en L y en U compensadas, por recorrido compensada y por recorrido con mesetas.](figuras/v14937/formas.png)

**Tipos.** **Recta**: un tramo. **En L**: dos tramos con una meseta
cuadrada en la esquina. **En U**: dos tramos que suben en sentidos opuestos,
separados por un ojo de 0,10 m, con una meseta de media vuelta. La meseta
está a la mitad de los peldaños. `Giro` decide si el segundo tramo gira a
la izquierda o a la derecha.

**Esquinas.** En L, en U y por recorrido puede elegir **meseta** o
**peldaños compensados**. En la compensada, los peldaños giran poco a poco
desde antes de la esquina hasta después. `Compensar` fija cuántos peldaños
se reparten a cada lado: con más, el lado estrecho es más ancho. Si los
peldaños se juntan demasiado, la orden lo dice y no la dibuja.

**Meseta partida (en L y en U).** La meseta puede partirse en peldaños que
suben contrahuellas, así que cada tramo tiene menos.

- **En L**, desde la esquina interior: **en diagonal** (dos peldaños) o
  **en abanico** (tres, a 30° y 60°). Se exporta como QUARTER_WINDING_STAIR.
- **En U**, desde el centro del extremo del ojo: **en diagonal** (tres
  peldaños, con contrahuellas a las dos esquinas exteriores) o **en abanico**
  (cinco, cada 36°). La meseta toma un fondo igual a la anchura. Se exporta
  como HALF_WINDING_STAIR.

Se comprueba como un tramo compensado (huella a 50 cm del borde interior,
en el lado ancho y en el estrecho). Con 1 m de
anchura no cumple el DB-SUA en uso general; es una solución habitual en
vivienda, que la ficha deja elegir y la comprobación señala.

**Medidas.** `Anchura` del tramo (1,00 m por defecto), `Desnivel` total,
`Peldaños` (contrahuellas) y `Huella` (0,28 m). El desnivel inicial es la
distancia del nivel activo al nivel superior. Al cambiarlo, la orden
propone el menor número de peldaños con contrahuella de 0,175 m o menos.
La contrahuella es el desnivel dividido entre los peldaños, sin redondear.
La orden recuerda las últimas medidas usadas en el dibujo.

**Planta.** Se dibuja como un bloque: contorno de tramos y meseta, una
línea por contrahuella, la línea de huella con la flecha de subida y una
marca en el arranque. Las órdenes de IngeCAD `DESPLAZA`, `GIRA` y
`SIMETRÍA` la mueven con sus datos. `ESCALA` uniforme cambia anchura,
huella, mesetas, ojo, desnivel y losa, y conserva el número de peldaños:
revise después el DB-SUA. Una escala distinta en X e Y, o una inversión
vertical, no da una escalera válida: `ARQVALIDAR` la señala y no se exporta;
deshágala y cambie las medidas en la ficha. Toda la inserción se deshace en
un paso.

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
- **Tramos compensados, uso general**: huella ≥ 0,28 m a 50 cm del borde
  interior y ≤ 0,44 m en el lado ancho; 2C + H a 50 cm de los dos bordes; y
  anchura útil, sin la zona con huella menor de 0,17 m. En zona pública queda
  para revisar: no se admiten en hospitalización ni en centros infantiles, de
  primaria o de secundaria.
- **Tramos compensados, uso restringido**: huella ≥ 0,05 m en el lado
  estrecho y ≤ 0,44 m en el ancho.
- **Pasamanos**: con más de 0,55 m de desnivel se comprueban los lados que
  lo llevan (los dos si la anchura pasa de 1,20 m o no hay ascensor), su
  altura (de 0,90 a 1,10 m) y su prolongación. Si falta alguno queda en
  «REVISAR», porque puede no estar dibujado.

Una compensada es un solo tramo: sin ascensor no puede salvar más de 2,25 m.

Una escalera recta de 2,80 m sin ascensor no cumple: salva más de 2,25 m
en un solo tramo. En L o en U, con la meseta a media altura, sí cumple.

**CUMPLIMIENTOCTE** añade la fila «SUA 1 · Escaleras» con el detalle de
cada escalera; el doble clic la selecciona.

**Exportación.** Llega a IngeTrazo e IFC como **IfcStair**, con el tipo
IFC según la forma (por ejemplo STRAIGHT_RUN_STAIR, QUARTER_TURN_STAIR o
HALF_WINDING_STAIR) y material hormigón armado. El sólido es escalonado: cada
huella con su contrahuella y el espesor de losa por debajo (0,15 m), y la
meseta con el espesor de losa. Pset_StairCommon (peldaños, contrahuella y
huella) y la longitud de recorrido viajan en el `.arqbim` y en el IFC del
plugin. El IFC de IngeTrazo escribe el tipo, el material y sus cantidades.

### Dibujar la escalera por su recorrido

1. En la ficha, elija la forma **Por su recorrido** y acepte.
2. Pulse los puntos por los que pasa, como en una polilínea. La vista previa enseña los peldaños que ya caben y la línea de órdenes, cuántos faltan.
3. Termine con `Intro`, o con `J` para que el último tramo tenga el largo justo.

| Opción | Efecto |
| --- | --- |
| `L` (Lado), antes del primer punto | Pulsar por el centro, por el lado izquierdo o por el derecho. El lado sirve para apoyarla en una pared |
| `J` (Ajustar) | Alarga o acorta el último tramo para que la huella sea la pedida |
| `C` / `M` | Compensar las esquinas o poner mesetas |
| `R` (Retroceder) | Quita el último punto |

- **Compensada, con `Intro`:** la huella sale de repartir el recorrido entre los peldaños.
- **Con mesetas:** se usa la huella pedida, o la mayor que quepa. Lo que sobra de cada tramo alarga su meseta. Un lado corto entre dos esquinas queda como una sola meseta.
- La huella se mide en la línea de huella: el centro de la escalera o, si mide más de 1 m, a 50 cm del lado estrecho.

![Escalera por recorrido junto a dos paredes, en planta y en sección, con su hueco en el forjado.](figuras/v14937/planta_seccion.png)

### Pasamanos, barandillas y hueco del forjado

![Ficha de la escalera.](figuras/v14937/ficha.png)

- **Pasamanos interior y exterior.** El interior es el del lado del giro; en las rectas, el izquierdo al subir. Cada lado puede llevar un **pasamanos** para la pared o una **barandilla** con barrotes cada 10 cm. La altura inicial es de 0,95 m, con 0,30 m de prolongación en los extremos.
- **Hueco en el forjado de arriba.** Se abre al colocar la escalera, si hay un forjado a la cota de llegada. **Todo** abre lo que ocupa la escalera y, en U, también el ojo. **Solo donde faltan 2,20 m** deja el forjado sobre los primeros peldaños.
- El hueco **sigue a la escalera**: si la mueve, la cambia o la borra, el forjado se corrige en el mismo `Deshacer`. Si coloca antes la escalera y después el forjado, también se abre.
- Los huecos que usted dibuje no se tocan. Si uno ya cubre la escalera, no se abre otro. Si el hueco cruza el borde del forjado u otro hueco, la orden lo avisa y hay que abrirlo con `HUECOFORJADO`.

### Cambiar el recorrido con los agarres

Designe una escalera por su recorrido: cada punto tiene un agarre, y otro en el centro de su lado más largo la mueve entera. Al arrastrar se ve la escalera que saldrá; si ahí no cabe, solo se ve el recorrido. Al soltar se guarda, con su hueco del forjado, en un solo `Deshacer`, y la línea de órdenes da la nueva huella y lo que no cumple. Si no se puede construir, no cambia nada y se dice por qué. Llevar un punto sobre el de al lado lo quita.

![La escalera tras arrastrar su último punto.](figuras/v14939/escalera.png)

**Puntos nuevos.** En el centro de cada lado hay un agarre de **punto nuevo** (en el lado más largo, a un cuarto, porque el centro mueve toda la escalera): arrastrarlo añade un punto. `PUNTOESCALERA`, también en el menú del botón derecho, hace lo mismo señalando sitios: cada uno se añade al lado más cercano y, antes del arranque o más allá de la llegada, prolonga la escalera; con `Quitar`, borra el punto más próximo. Cada cambio es un `Deshacer`.

### Escalera de caracol

En la ficha, elija la forma **De caracol** e indique la **anchura** del peldaño (del núcleo al borde), el **radio del núcleo**, el **giro total** y las contrahuellas. El arranque es el centro del primer peldaño y la dirección, la de subida; sube girando a la izquierda, o a la derecha con **Giro a la derecha**.

![Ficha de una escalera de caracol de 300°.](figuras/v14943/ficha_caracol.png)

- Los peldaños son sectores iguales, con las contrahuellas hacia el centro. La **huella** se mide en la línea de huella: en el centro del peldaño o, si mide más de 1 m, a 50 cm del núcleo.
- Se comprueba como **tramo curvo** del DB-SUA 1: huella a 50 cm del borde interior y en el borde exterior, 2C + H y anchura útil. En uso general es difícil que cumpla; en uso restringido, más fácil.
- El giro es **menor que una vuelta**, para que la planta no se solape consigo misma.
- Lleva pasamanos y hueco en el forjado como las demás, y sale en el IFC como `IfcStair` `SPIRAL_STAIR`.
- Por texto, `-ESCALERAARQ` con `Tipo` caracol y las opciones `Vuelta` y núcleo (`K`).

![Escalera de caracol y escalera por recorrido con un punto añadido.](figuras/v14943/planta.png)

## Rampas

La pendiente se expresa en **%**. Revise también las mesetas, las superficies horizontales inicial y final, los pasamanos y los lados libres; una rampa no queda definida solo por su pendiente.

![RAMPAARQ: trazado, pendiente, mesetas y protecciones.](figuras/auditoria14960/rampa.png)

*RAMPAARQ: trazado, pendiente, mesetas y protecciones.*

`RAMPAARQ` coloca una rampa BIM (IfcRamp) en la capa `ARQ-RAMPAS`: **recta**, **en L**, **en U** o **curva**. Pide el **arranque del primer tramo**, en el eje de la rampa, y la **dirección de subida**. Con ficha, se abre antes un cuadro con todos los datos y la sección longitudinal dibujada; `-RAMPAARQ` pregunta cada dato en la línea de órdenes.

**La pendiente manda.** Usted indica el desnivel y la pendiente, y la longitud en planta sale sola: 0,50 m al 6 % son 8,33 m. Si esa longitud pasa de la longitud máxima de tramo, la rampa se parte en **tramos iguales** con **mesetas** entre ellos. La longitud máxima es de 9 m en un itinerario accesible y de 15 m en los demás casos (DB-SUA 1, 4.3.2); en un aparcamiento con vehículos y personas, fuera de un itinerario accesible, no se limita. Puede fijar otra más corta con la opción `Tramo`.

| Opción | Dato |
|---|---|
| `TI` Tipo | Recta, en L, en U o curva; con la U pide el ojo entre los brazos, y con la curva el radio de su eje |
| `A` Anchura | Anchura útil de la rampa |
| `D` Desnivel | Altura que salva |
| `PE` Pendiente | En % (6 = 6 %) |
| `AC` Accesible | Si pertenece a un itinerario accesible |
| `U` Uso | Personas, o aparcamiento con vehículos y personas |
| `T` Tramo | Longitud máxima de tramo; 0 = la de la norma |
| `M` Mesetas | Meseta entre tramos y superficies horizontales al principio y al final |
| `PA` Pasamanos | Ninguno, en un lado o en ambos; sobre montantes o barandilla de barrotes; su altura y su prolongación |
| `Z` Zócalo | Zócalo de protección: ninguno, en un lado o en ambos, y su altura (0,10 m) |
| `TR` Transversal | Pendiente transversal, en % |
| `E` Espesor | Espesor de la losa, en vertical |

**Con giro.** En **L**, la rampa se reparte en dos brazos iguales; entre ellos va una meseta cuadrada de lado igual al mayor de la anchura y la meseta, con el segundo brazo enrasado por fuera. En **U**, la meseta de media vuelta tiene el fondo de la meseta y abarca los dos brazos y el ojo; el segundo brazo vuelve en sentido contrario. Las dos giran a la izquierda al subir; para girar a la derecha, use `SIMETRÍA`. Si un brazo pasa de la longitud máxima de tramo, se parte en tramos con mesetas, igual en los dos. La **curva** sigue un arco con el radio de su eje, con sus tramos y mesetas a lo largo de él, y no puede dar una vuelta entera.

**Pasamanos en 3D.** Siguen los bordes de la pisada, a 7 cm hacia dentro y a la altura indicada (0,95 m por defecto), también por las mesetas, y se prolongan en horizontal en los extremos (0,30 m). En un itinerario accesible llevan además un segundo pasamanos a 0,70 m. «En un lado» pone el izquierdo al subir, que es el del interior del giro. Los sostienen **montantes** de 4 cm cada 1,50 m como mucho o, si elige **barandilla**, **barrotes** de 16 mm con 10 cm libres entre ellos como mucho; unos y otros van de la pisada a la cara inferior de cada pasamanos, sin atravesarlo. Cada lado es un `IfcRailing` que pertenece a la rampa (`HANDRAIL` o `BALUSTRADE`).

**Zócalo de protección.** Una banda de 5 cm de ancho y 10 cm de alto (o la altura indicada), pegada al borde, sobre la pisada de los tramos y las mesetas. En planta se dibuja su cara interior. Es un `IfcRailing` propio (`USERDEFINED`, «Zócalo de protección»), porque puede ir sin pasamanos.

**Pendiente transversal.** Es un dato de la rampa, que se comprueba y se exporta en `ARQ_Rampa`; el sólido 3D se dibuja con la pisada horizontal a lo ancho.

**En planta** se dibuja el contorno con una diagonal en cada tramo, para distinguirlo de las mesetas, y la flecha de subida. Las superficies horizontales del principio y el final se dibujan con una cruz: son suelo de la planta, no parte de la rampa. **En 3D** la rampa es una losa del espesor indicado bajo la pisada, que no baja del suelo de arranque. DESPLAZA, GIRA, SIMETRÍA y ESCALA la conservan, y el doble clic abre su ficha.

**Comprobación (DB-SUA 1, 4.3).** Al insertarla, la línea de órdenes avisa de lo que no cumple, y `CUMPLIMIENTOCTE` la incluye en la fila «SUA 1 · Rampas»:
- **pendiente:** como máximo el 12 %; el 16 % en aparcamientos con vehículos y personas. En itinerario accesible, el 10 % en tramos de menos de 3 m, el 8 % en los de menos de 6 m y el 6 % en los demás;
- **longitud de cada tramo** (9 o 15 m) y **mesetas** entre tramos de 1,50 m como mínimo;
- **anchura:** 1,20 m como mínimo en itinerario accesible; en los demás casos depende de la evacuación (DB-SI 3) y sale «REVISAR»;
- **superficies horizontales** de 1,20 m al principio y al final, en itinerario accesible;
- **pasamanos:** en ambos lados, con las mesetas, si es accesible, la pendiente llega al 6 % y salva más de 18,5 cm; en los demás casos, al menos en un lado, si la pendiente llega al 6 % y salva más de 55 cm. Altura de 0,90 a 1,10 m y, en itinerario accesible, prolongación de 0,30 m;
- **con giro:** la meseta de cambio de dirección no estrecha la rampa y, en itinerario accesible, deja un giro de 1,50 m;
- **curva:** la pendiente se mide en el borde interior, que es el más desfavorable, y en itinerario accesible el radio debe ser de 30 m como mínimo;
- **pendiente transversal:** el 2 % como máximo en itinerario accesible;
- **zócalo:** en itinerario accesible, de 10 cm como mínimo en los lados libres. Como el programa no sabe qué lado va contra un paramento, sin zócalo, o con zócalo en un solo lado, sale «REVISAR»;
- **barrera de protección:** si salva más de 55 cm, los lados libres necesitan barandilla (DB-SUA 1, 3.1). Con barandilla en ambos lados cumple; si no, sale «REVISAR».

**IFC.** Se exporta como `IfcRamp`, con `STRAIGHT_RUN_RAMP` (un tramo), `TWO_STRAIGHT_RUN_RAMP` (dos), `QUARTER_TURN_RAMP` (en L), `HALF_TURN_RAMP` (en U), `SPIRAL_RAMP` (curva) o `USERDEFINED` con su descripción (con más tramos), `Pset_RampCommon` (pendiente y si es accesible) y el grupo `ARQ_Rampa`. En las mediciones se mide por la superficie de pisada.

## Ascensores

Defina por separado el hueco, la cabina y el paso libre de las puertas. Revise el recorrido y las plantas a las que sirve antes de insertarlo.

![ASCENSORARQ: dimensiones de hueco y cabina, puertas y recorrido.](figuras/auditoria14960/ascensor.png)

*ASCENSORARQ: dimensiones de hueco y cabina, puertas y recorrido.*

`ASCENSORARQ` coloca un ascensor BIM (IfcTransportElement) en la capa `ARQ-ASCENSORES`. Un solo elemento sirve a todas las plantas de su recorrido.

1. Dibuje antes el **hueco** con sus muros en cada planta, y en el muro delantero, el paso con `HUECOARQ`.
2. Active la planta **más baja** en la que para y escriba `ASCENSORARQ`. Se abre la ficha, con las medidas, la planta y el resultado de accesibilidad.
3. Señale el **centro del embarque**, en la cara interior del muro delantero del hueco, y después la dirección **hacia dentro**.

| Dato | Por defecto | Qué es |
| --- | --- | --- |
| Hueco | 1,60 × 1,75 m | Ancho y fondo entre muros |
| Cabina | 1,10 × 1,40 × 2,20 m | Ancho, fondo y altura interiores |
| Puerta | 0,80 m | Paso libre |
| Embarques | Uno | Uno, dos enfrentados o dos en ángulo |
| Recorrido | Hasta la planta más alta | Del suelo de la primera parada al de la última |

Si la cabina y sus puertas no caben en el hueco, la ficha lo dice y no deja aceptar.

**Paradas.** Para en todas las plantas de `NIVELES` que quedan dentro del recorrido. Con las capas repartidas por planta, se dibuja en cada una. Si cambia la cota de la planta más alta, el recorrido la sigue; si añade una planta encima, cambie el recorrido en la ficha.

**Editar.** Doble clic o `PROPIEDADESARQ`. `DESPLAZA`, `GIRA`, `SIMETRÍA`, `COPIA` y `ESCALA` uniforme conservan sus datos. `-ASCENSORARQ` pregunta lo mismo por línea, sin ficha.

**Superficies y forjados.** El hueco no computa como superficie útil en ninguna parada. Los forjados que atraviesa necesitan su hueco (`HUECOFORJADO`): si falta, `ARQVALIDAR` lo señala.

Qué se comprueba está en «Comprobaciones del CTE», apartados 10 y 11.

## Bajantes de aguas residuales

`BAJANTEARQ` coloca una bajante BIM (IfcPipeSegment) en la capa `ARQ-SANEAMIENTO`. Un solo elemento sirve a todas las plantas que atraviesa.

1. Active la planta **más baja** de la bajante y escriba `BAJANTEARQ`. Se abre la ficha.
2. Señale el **centro** de cada bajante. La orden sigue hasta Intro y el nombre avanza solo: B1, B2…

| Dato | Por defecto | Qué es |
| --- | --- | --- |
| Diámetro nominal | 110 mm | Uno de los de la tabla 4.4 del DB-HS 5 |
| Altura | Hasta el muro o el forjado más alto | De su planta a la cubierta |
| Ventilación | Primaria | Primaria, secundaria, terciaria o válvulas de aireación |
| Prolongación | 1,30 m | Lo que sale sobre la cubierta; si es transitable, 2,00 m como mínimo |

![Bajante junto al inodoro, con su rótulo.](figuras/v14931/bajante_planta.png)

Con las capas repartidas por planta, el símbolo y el rótulo se dibujan en cada una. Para editarla, doble clic o `PROPIEDADESARQ`. `DESPLAZA`, `GIRA`, `SIMETRÍA` y `COPIA` conservan sus datos; `ESCALA` no, porque el diámetro es nominal. `-BAJANTEARQ` pregunta lo mismo por línea, sin ficha.

Las bajantes de **pluviales** no se dibujan aquí: salen de la cubierta (`PLUVIALCUBIERTA`).

Qué se comprueba está en «Comprobaciones del CTE», apartado 18.

## Recintos y superficies útiles

**El recinto se mide hasta las caras interiores de muros y particiones**, no hasta sus ejes. El nombre, el uso y la condición interior/exterior afectan al cuadro de superficies; el límite superior determina la altura libre. En un recinto por polilínea, el contorno debe representar ese mismo límite interior.

![RECINTO: identificación, uso, condición del espacio y altura libre.](figuras/auditoria14960/recinto.png)

*RECINTO: identificación, uso, condición del espacio y altura libre.*

Un recinto (IfcSpace) se crea con un clic dentro de la estancia y sigue a los muros: si se mueve un muro, su contorno y su superficie se recalculan al regenerar.

**Ficha de recinto.** Al empezar RECINTO se abre una ficha para los recintos que se van a crear: nombre, número, uso, tipo (interior o exterior cubierto), altura libre, falso techo y nivel. La opción `D` la vuelve a abrir. Para cambiar un recinto existente, use `PROPIEDADESARQ` sobre su contorno o su rótulo.

**Clasificación normativa.** La ficha del recinto tiene un grupo con **una etiqueta por documento**: CTE DB SI (uso y ocupación), DB SUA 4 (alumbrado), DB SUA 9 (uso del recinto y unidad de uso accesible), DB HE, DB HE 3 (iluminación), DB HR (recinto protegido, habitable, de actividad…), DB HS 2, DB HS 3, DB HS 6 (radón) e ITC-BT-25 (puntos de utilización). Deje en «—» los que no apliquen. El botón **«Proponer según el uso (vivienda)»** rellena lo que se deduce del uso: un dormitorio es recinto protegido (DB HR), dormitorio en DB HS 3 y en la ITC-BT-25, habitable acondicionado (DB HE)… Revise la propuesta: en edificios que no son viviendas la clasificación depende de la actividad y la elige usted. Se guarda en el recinto, se cambia con `PROPIEDADESARQ` o con doble clic y se guarda en el `.arqbim` y en el IGZ, en el grupo `ARQ_ClasificacionCTE`. El IFC que escribe IngeTrazo no lo incluye. La clasificación **no comprueba el cumplimiento** de ninguna norma.

**Altura por envolvente y recinto por polilínea.** Si hay forjados, `RECINTO` calcula la altura libre por defecto: el suelo es la cara superior del forjado inferior y el techo, la cara inferior del forjado superior del nivel activo, o el falso techo si lo hay. Un forjado horizontal bajo la cubierta sigue limitando el recinto; si la cubierta es el límite superior real se toma su perfil. Sin forjado superior se usa la altura de la ficha. La opción `Altura` fija una altura manual y `Envolvente` vuelve al cálculo. Los recintos anteriores conservan su altura manual. Si el forjado tiene huecos o no cubre todo el recinto, se calcula por zonas: la ficha muestra el límite superior, la altura libre **máxima** y el volumen neto exacto. La opción `Polilínea` dibuja el recinto punto a punto (puede ser cóncavo; sin arcos), con la longitud junto al cursor; Intro cierra, `Retroceder` quita el último punto y `Clic` vuelve a la detección por muros. Ese contorno sigue a la polilínea si se mueve o se editan sus vértices.

**RECINTO.** Haga clic dentro de una estancia cerrada por muros, particiones o pilares. Opciones:

| Opción | Efecto |
| --- | --- |
| `N` Nombre | Nombre del siguiente recinto; si no se da, se numeran (Recinto 1, 2…) |
| `A` Altura | Altura libre |
| `F` Falso techo | Altura libre bajo el falso techo; `0` vuelve a «hasta el forjado». Se exporta un IfcCovering de techo |
| `T` Tipo | Interior o exterior cubierto (terraza, balcón, porche, galería, tendedero) |
| `U` Uso | Uso de la estancia (texto) |

**PARTICIONVIRTUAL.** Separa dos recintos que no tienen muro entre ellos, como la cocina abierta y el salón. Se dibuja por puntos, como una polilínea, e `Intro` termina. Conviene que empiece y acabe sobre un muro, en su cara o en su eje: si se queda corta, no separa nada. RECINTO la usa como borde, y la suma de las superficies de los dos lados es exactamente la de la estancia completa. Es una línea de trazos en la capa `ARQ-PARTICIONES-VIRTUALES`, del nivel activo, y se edita con las órdenes de IngeCAD (pinzamientos, DESPLAZA…): los recintos se rehacen solos. No tiene volumen ni aparece en 3D. En la exportación viaja como límite de los recintos, con su identidad y sus recintos vinculados; revise en el IFC final las relaciones que necesite la aplicación receptora.

El rótulo muestra el nombre y la superficie útil, y «(computa X)» cuando la superficie computable es distinta.

**SUPERFICIES** escribe el cuadro de superficies en la línea de órdenes y lo dibuja en la planta, con la esquina superior izquierda en el punto que se indique. El cuadro tiene las columnas Nº, Recinto, Uso, superficie útil, coeficiente, superficie computable, altura y habitable, los totales y el criterio de cómputo, y va en la capa ARQ-CUADROS. La opción A actualiza en su sitio el cuadro ya dibujado y T cambia la altura del texto (0,20 m a escala 1:100). La opción **P (Por planta)** agrupa los recintos por su planta (NIVELES), ordenadas por cota, con un subtotal por planta y una fila de **TOTAL EDIFICIO** al pie; es el mismo cuadro, sólo presentado por plantas (no recalcula nada). Dibujarlo se deshace en un paso. Aplica el Decreto 10/2019 de Extremadura (art. 2.3 y 2.4):

- **Superficie útil:** la cerrada por la cara interior de los cerramientos. No incluye tabiques ni puertas, ni pilares o conductos de más de 100 cm² de sección; los de hasta 100 cm² sí se cuentan.
- **Altura libre menor de 1,50 m:** no computa.
- **Espacio exterior cubierto** de 0,50 m de fondo o más: computa el 50 %; con menos fondo, nada.
- **Superficie útil habitable:** la de altura libre de al menos 2,50 m; en baños, aseos, vestíbulos, pasillos y distribuidores basta con 2,20 m (el tipo de estancia se reconoce por su uso o por su nombre, según las opciones generales).

El cuadro da la superficie útil interior, la de espacios exteriores al 50 %, la computable total y la habitable. Cada recinto lleva estos valores en el grupo `ARQ_Recinto` del `.arqbim` y del IGZ; el IFC que escribe IngeTrazo solo incluye sus cantidades propias. 

**Escalera y huecos de forjado.** La escalera interior (`ESCALERAARQ`) se descuenta de la superficie útil desde el primer peldaño hasta el último: en la planta de arranque, toda su proyección; en la de llegada, el hueco. La meseta de llegada sí computa. También se descuentan los huecos dibujados en el forjado que pisa el recinto. El valor descontado se guarda en el recinto (`SuperficieEscalera`).

**Superficie construida.** Se calcula por planta con la norma 11.3 del Real Decreto 1020/1993 y sale en el cuadro, en el cuadro por planta y en la línea de órdenes:

- hasta la cara exterior de los muros, y hasta el eje en las medianeras;
- los porches, terrazas y balcones cubiertos computan al 50 %, o al 100 % si están cerrados por tres de sus cuatro orientaciones;
- los patios no computan: márquelos con un recinto de tipo exterior descubierto;
- un recinto de menos de 1,50 m de altura no computa.

**Círculo libre.** Al terminar, la línea de órdenes da el diámetro del mayor círculo que cabe en cada recinto, fuera del barrido de las puertas, de las escaleras y de los muebles dibujados. La comprobación de habitabilidad está en el panel del CTE.

**Normativa por defecto: Extremadura.** El cómputo de superficies aplica el Decreto 10/2019 de la Junta de Extremadura y, con él, que los armarios computan como superficie útil. La accesibilidad se comprueba con el DB-SUA 9 en el panel del CTE; el Decreto 135/2018 de Extremadura remite a él para el interior de las viviendas.

## Mobiliario: BLOQUE

Busque una familia, elija la pieza y compruebe su tamaño en la vista previa. El **aspa roja** indica el punto de inserción; para arrimar un mueble a una pared, suele convenir una esquina posterior situada en el suelo. Planta y altura de montaje son datos distintos: revise ambos en muebles altos.

![BLOQUE: biblioteca, medidas, planta y aspa roja del punto de inserción.](figuras/auditoria14960/biblioteca.png)

*BLOQUE: biblioteca, medidas, planta y aspa roja del punto de inserción.*

`BLOQUE` inserta camas, sofás, mesas, cocinas, sanitarios, electrodomésticos y otras piezas, en planta y en 3D. No cambia superficies ni recintos.

El punto de inserción se elige entre cuatro esquinas del suelo, con preferencia
por la posterior izquierda. La ficha y la línea comparten ese valor por defecto.
El aspa roja de la miniatura señala el punto de inserción.

En las mesas, las sillas miran hacia la mesa: el respaldo queda hacia fuera.

Módulos se ofrece según la capacidad de la pieza: los muebles con frente admiten
hasta 12 por lado; librerías y estanterías, 24; mesas de ordenadores y racks de
bobinas, 4. Al cambiar de tipo, el control actualiza su máximo y cantidad de
partida. -BLOQUE usa el mismo validador e informa si la pieza no admite módulos.
La edición mediante órdenes nativas conserva la identidad y la planta,.

**Apoyar en una pared.** En la ficha, «Ajustar trasera a una cara de pared» coloca el mueble contra la cara que designe, con la separación que indique. Respeta huecos y esquinas.

### Amueblar un recinto por su uso

Con la opción `Recinto`, o marcando en la ficha «Amueblar un recinto por su uso al señalarlo», pulse dentro de una estancia y el plugin propone los muebles de su uso: dormitorio, salón o comedor, cocina, baño o aseo, y lavadero.

- Cada mueble queda **con la trasera en una pared** y con espacio libre delante: 60 cm si los hay, 40 cm como mínimo.
- La cama y el sofá se centran en su pared; la mesita va junto a la cama y la mesa de centro, delante del sofá.
- Respeta el barrido de las puertas, los pilares y los muebles que ya haya. Funciona igual en estancias giradas.
- **No tapa ventanas:** un mueble más alto que el antepecho nunca se pone delante. Uno bajo que no va fijo, como la cama o el sofá, solo se coloca bajo una ventana si no cabe en otra pared.
- Lo que no cabe se omite y se dice. Todo se deshace en un paso.
- Si hay un elemento con datos dañados, no amuebla: podría ser un obstáculo. El mensaje dice cuál es.

Es una propuesta. Un recinto de uso «baño accesible» tiene su propia distribución, con los espacios de giro y transferencia.

## Convertir un plano de líneas: LINEASAMURO

`LINEASAMURO` convierte un plano antiguo dibujado con líneas en muros, puertas, ventanas y vanos BIM, con un solo `Deshacer`.

**Cuadro de clasificación.** Al lanzar `LINEASAMURO` se abre un cuadro con las capas del plano. Asigne cada capa a muros, medianeras, particiones, pilares, puertas, ventanas, vanos, rejas, barandillas o escaleras, o déjela sin convertir. Con «Designar gráficamente en el plano» puede asignar objetos sueltos con clics (pulse Intro para volver al cuadro); esas asignaciones prevalecen sobre la capa. Después enmarque la zona: verá los ejes previstos y el recuento de muros, huecos y pilares sin que el dibujo cambie. Intro o «Confirmar» aplica la conversión; «Cancelar» la descarta. También se leen rellenos y rayados simples y la geometría de los bloques, sin explotarlos. Rejas, barandillas y escaleras se clasifican pero todavía no se convierten. La opción «Diálogo» vuelve a abrir el cuadro.

**Carpintería en una sola capa.** Si puertas y ventanas están en la misma capa, asígnela a **«Carpintería (puerta o ventana según el dibujo)»**: cada hueco se lee por lo que tiene dibujado. Un giro (arco o polilínea con curva) hace una puerta, de una o dos hojas, con su mano y su cara de apertura; las líneas de marco y vidrio dentro del espesor del muro hacen una ventana; sin nada dibujado, es un vano. No hace falta separar puertas y ventanas en capas. Asignar la capa a «Puertas» o a «Ventanas» es una orden: convierte **todos** sus huecos en ese tipo. Las excepciones que el dibujo no distingue (puertas correderas o balconeras sin arco, que se leerían como ventanas) se corrigen con «Designar gráficamente», asignando esas líneas a «Puertas». La primera vez, el cuadro propone la categoría de cada capa por su nombre (*pared*, *pilar*, *carp*, *escal*…; las de *cámara* y *cota* quedan sin convertir), y lista también las capas de las entidades que están dentro de bloques: si la planta es un bloque, cada línea se clasifica por su propia capa. En LINEASAMURO, la altura de puertas (2,10 m) y la de ventanas (1,20 m con antepecho de 0,90 m) son valores iniciales propios de la conversión. Las ventanas nuevas de CARPINTERIA toman las medidas de PARAMETROSARQ (sin configuración guardada, antepecho de 0,90 m). Ajuste los elementos convertidos con `PROPIEDADESARQ`.

**Antes de convertir.** El plano debe estar **a escala real y en metros**: un muro de 25 cm debe medir 0,25. Muchos planos antiguos están dibujados a otra escala (1/4, 1/5…). Si los giros de las puertas miden menos de 0,35, `LINEASAMURO` se detiene sin tocar el dibujo y propone el factor. Lo mismo hace si el plano está en milímetros o en centímetros. Escale el dibujo con `ESCALA` desde un punto y repita. Las capas **apagadas o inutilizadas no se leen**: apague las de mobiliario, textos, sanitarios, escaleras o referencias en lugar de borrarlas. En «Designar gráficamente» puede pulsar objetos uno a uno o, pulsando en vacío, abrir una **ventana**: hacia la derecha toma lo que queda dentro; hacia la izquierda, lo que toca. También se reconocen huecos en muros curvos (dos arcos concéntricos interrumpidos), con carpintería plana en la cuerda.

**Corregir con un clic.** En la vista previa, pulse sobre lo que salga mal:

- **Un hueco** pasa a ventana, a vano, a nada (muro macizo) y vuelve a lo que se leyó en el plano.
- **Un muro** se quita de la conversión; otro clic lo repone. Sus líneas siguen a la vista.

**Revisar la previsualización.** Antes de confirmar, la planta muestra cada hueco con su símbolo: las puertas con su giro, las ventanas con su vidrio y los vanos con una X. Compruebe sobre todo las puertas dobles, las puertas de las particiones finas y los pasos abiertos entre machones. Lo que no se arregle con un clic se corrige con «Designar gráficamente» antes de confirmar, o después con `PROPIEDADESARQ`.

**Puertas dobles, jambas y correderas.** Dos giros con bisagras opuestas que abren hacia el mismo lado forman una puerta de dos hojas, también si son desiguales. El ancho del hueco se mide entre las jambas dibujadas (con 5 mm de tolerancia), no por el radio del giro. Las hojas paralelas solapadas de una corredera pueden ser de puerta o de ventana: si el dibujo no lo aclara, la vista previa avisa y deja un vano; desígnelas como «Puertas» o «Ventanas». Lo mismo ocurre con la corredera de bolsillo. Los encuentros oblicuos en L, T o X se distinguen mejor de los huecos.

**Zona de lectura visible.** Al elegir la zona, se dibuja el rectángulo desde la primera esquina y se resaltan las líneas de las capas clasificadas que se van a leer: hacia la derecha, las que quedan dentro; hacia la izquierda, las que toca. En `TIPOSMURO` se ve el **espesor total** de cada tipo, suma de sus capas; la ficha del muro avisa si su espesor no coincide con el del tipo.

**Ventanas, correderas y armarios.** De cada ventana se lee el marco entre las jambas: profundidad y retranqueo respecto a la cara. El lado exterior sale del contorno del edificio o de un alféizar claro. Los arcos de giro reconocidos se retiran del dibujo original con la conversión. Las correderas de dos hojas aparcadas por fuera del muro se detectan, pero hay que confirmarlas como «Puertas». Los **armarios empotrados** tienen categoría propia (`ARQ-ARMARIOS`): por ahora su dibujo se conserva y en su zona no se corta el muro de lado a lado; para crearlo use `ARMARIOBIM`. Las **escaleras** clasificadas se conservan como dibujo, con un aviso de cuántos objetos hay; para crear una escalera paramétrica use `ESCALERAARQ`. En dibujos nuevos conviene separar capas: `ARQ-MUROS`, `ARQ-PARTICIONES`, `ARQ-PUERTAS`, `ARQ-VENTANAS` y `ARQ-ARMARIOS`, que el cuadro reconoce; las particiones se exportan como particiones (`IfcWall` PARTITIONING). La capa de pilares se llama `ARQ-PILARES`.

1. Dibuje o importe el plano con líneas, polilíneas (también las de dibujos R12 y anteriores) y arcos en capas que no empiecen por ARQ.
2. Ejecute `LINEASAMURO` y enmarque con dos clics la zona que quiere convertir.
3. Revise el resultado con `PROPIEDADESARQ` y `ARQVALIDAR`.

**Qué reconoce.**

- Dos líneas paralelas separadas un espesor de muro son las caras de un muro recto.
- Dos arcos concéntricos separados un espesor de muro son un muro curvo. Valen entidades ARC y tramos curvos de polilínea; si abarcan más de media circunferencia, se crean dos muros.
- Una puerta o una ventana dibujada sobre un muro **sin interrumpir** abre su hueco, también si es un bloque. La puerta se lee por su giro y la ventana, por las líneas que quedan dentro del muro. La vista previa avisa de cuántas son.
- Una multilínea, una polilínea con grosor de muro o un relleno que rodea un recinto también son muros.
- Cuatro o más líneas iguales y equidistantes (entre 20 y 36 cm) son peldaños: no se leen como muros.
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

- **Capas por nombre.** Reconoce las capas por su nombre: *pared*, *muro* o *fábrica* para las caras, *pilar* para los pilares, *carp*, *puerta* o *ventana* para la carpintería. También en inglés, francés, italiano, alemán y portugués, y con los códigos `A-WALL`, `A-DOOR`, `A-GLAZ`, `S-COLS`… Las opciones `K`, `L` y `R` las fijan. Así, las escaleras, las cotas, el mobiliario y las líneas de cámara (capas con *cámara* o *aislamiento*) no se leen como muros.
- **Bloques.** Si la planta está dentro de un bloque, la lee sin modificarlo.
- **Dibujos antiguos.** Lee la polilínea «pesada» (POLYLINE) de los dibujos R12 y anteriores igual que las líneas y las polilíneas actuales: tramos rectos, arcos por abombamiento y pilares de contorno cerrado. Las polilíneas 3D se dejan para revisión manual. Si no encuentra muros pero sí los encuentra con los espesores en centímetros, milímetros o decímetros, lo dice y propone el factor de `ESCALA` (por ejemplo, 0,01 para un plano en centímetros).
- **Medianeras.** Una medianera dibujada con su cara interior se cierra con la línea paralela de otra capa que recorre más longitud de su cara (los tramos de un mismo límite se suman), normalmente el límite con el vecino. Si dos líneas a distinto espesor empatan, toma la más próxima y lo avisa.
- **Pilares.** Los dibujados como contorno cerrado se convierten en `PILAR`.
- **Caras poco paralelas.** En un plano levantado o dibujado a mano, si muchas caras se quedan sin pareja por esa razón, la vista previa dice cuántos metros se ganarían con un paralelismo de 0,03 m.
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

**Bloques reflejados.** Un plano o una puerta insertados como bloque en espejo (escala −1) se leen igual que los demás: la puerta conserva su mano y su lado de apertura. Vale también para bloques dentro de bloques.

**Bloques deformados.** Si una puerta se insertó con escalas distintas en X e Y, su giro es una elipse. Si la deformación es pequeña, se lee como puerta y se avisa de que la hoja es aproximada; si es grande, queda para revisar.

Cuando algo no se puede leer, el aviso dice **cuántos objetos son y en qué capa** están.

En `LINEASAMURO` puede activar **rangos de espesor independientes** para muros, medianeras y particiones, para que no se emparejen caras de categorías distintas.

## Importar una planta por ejes

`ARQIMPORTAPLANTAGEN` (modos BIM y Térmico) crea muros, huecos y recintos a partir de un fichero JSON de planta por ejes. Elija el archivo, o use `-ARQIMPORTAPLANTAGEN` para escribir la ruta. Si vuelve a importar el mismo plano, sustituye los elementos de esa procedencia y conserva lo que haya dibujado a mano. Todo se deshace en un paso.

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

**Los cuatro alzados de una vez.** En `ALZADOARQ`, escriba `U` y marque dónde empieza la serie. Se dibujan los cuatro alzados del edificio, uno al lado de otro, en un solo `Deshacer`.

![Los cuatro alzados de un edificio de tres plantas.](figuras/v14935/alzados.png)

- Las direcciones salen de la fachada más larga, aunque el edificio esté girado.
- Cada alzado lleva el nombre de su orientación (NORTE, SURESTE…), según el norte de `PROYECTOARQ` o `PARAMETROSARQ`.
- Al `Actualizar`, la línea vuelve a situarse por fuera de todo lo construido, aunque el edificio haya crecido.
- Si mueve la línea o cambia su profundidad, la vista pasa a ser una vista por línea normal.

**Opciones.** `Nombre` cambia la letra o el número que se propone. `Profundidad` limita lo que se ve detrás de la línea, en metros (`Todo`, por defecto, lo ve todo).

**Sección quebrada.** En `SECCIONARQ`, escriba `Q`. El primer tramo da la dirección; después pulse cada esquina de la línea. Cada punto avanza o salta, según hacia dónde mueva más el cursor, así que no hace falta afinar. `R` quita la última esquina e `Intro` termina. Luego indique el lado hacia el que se mira y dónde va la vista.

![Línea de corte quebrada en planta y su sección, con cotas de alturas.](figuras/v14938/seccion_quebrada.png)

- La sección sale seguida: los saltos no se dibujan, y lo que continúa al otro lado es una sola línea.
- En planta, cada esquina lleva su ángulo en trazo grueso.
- Seleccione la guía para mover cada salto y cada tramo con su agarre. Al mover o girar la guía entera, la línea conserva su forma.
- En la ficha de la vista, `Quiebros` admite los datos escritos: `4,50:1,20; 8:0` significa que a 4,50 m la línea pasa a 1,20 m hacia donde se mira, y a 8 m vuelve a su sitio. `Recta` los quita.

**Cotas de alturas.** Con la opción `O` de `SECCIONARQ` y `ALZADOARQ`, las vistas nuevas llevan sus cotas a la izquierda. Se recuerda mientras el dibujo esté abierto. Para las vistas ya hechas, use `COTASVISTA` (`CV`): designe la vista, o `D` para todas. `Quitar` las retira.

| Fila, de dentro afuera | Qué mide |
| --- | --- |
| Huecos | Antepechos y dinteles de las puertas y ventanas que se ven de frente o se cortan |
| Plantas o forjados | En un alzado, las plantas. En una sección, las caras de los forjados y los techos: alturas libres y cantos |
| Total | Del suelo a lo más alto |

Las filas se eligen en la orden o en la ficha de la vista. Las cotas son parte del dibujo de la vista, no cotas editables: se rehacen con `Actualizar` y van en la capa `ARQ-VISTA-COTAS`. Las distancias menores que la «cota mínima» de `PARAMETROSARQ` se unen a la siguiente.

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

**Isometrías: ISOMETRIAARQ.** Marque dónde empieza la serie y se dibujan las isometrías **NE, NO, SE y SO** del edificio, una al lado de otra, con las líneas ocultas quitadas y en un solo `Deshacer`. `Esquinas` elige cuáles (`NE SO`, o `Todas`).

- Las direcciones salen de las fachadas del edificio, como en los cuatro alzados: los tres ejes del edificio forman 120° en la imagen aunque esté girado. Cada esquina se nombra por el norte de `PROYECTOARQ` o `PARAMETROSARQ`.
- Es un dibujo isométrico: las medidas **a lo largo de los ejes del edificio son las reales** a la escala del dibujo. Las diagonales no lo son.
- Cada isometría es una vista más: `VISTASARQ` la lista y `Actualizar` la regenera desde el modelo, conservando las notas independientes.

**Límites.** Los muros curvos se ven en proyección, no desarrollados. Entre dos muros o forjados que forman un mismo paramento no se dibuja la junta. Las cubiertas inclinadas existentes se proyectan desde sus piezas reales. ESCALERAARQ genera una escalera BIM recta, en L o en U con su ficha; la orden ESCALERA heredada está retirada.

## Guías, flechas y profundidad de vista

Para editar una vista existente, abra la ficha de su guía. Revise **dirección de mirada y profundidad** antes de actualizar. La guía pertenece al modelo de la vista; no dibuje flechas independientes para intentar cambiarla.

![Ficha de edición de una sección existente: guía, dirección y alcance.](figuras/auditoria14960/vista_derivada.png)

*Ficha de edición de una sección existente: guía, dirección y alcance.*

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

## Alzados interiores y gestor de vistas

El gestor reúne los dibujos ya generados. Seleccione una fila para localizar su dibujo o su guía, editarla o actualizarla. Crear una vista y actualizar una existente son acciones distintas.

![VISTASARQ: una perspectiva y una sección del edificio sintético.](figuras/auditoria14960/gestor_vistas.png)

*VISTASARQ: una perspectiva y una sección del edificio sintético.*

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

## Editar el modelo desde un alzado o sección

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
El capítulo siguiente describe la edición y el recorrido de la cámara vigente.

## Editar la cámara y recorrer el edificio

La ficha se abre al editar una perspectiva existente. El observador es el punto desde el que mira; el objetivo, el punto hacia el que mira. El recorrido en la vista previa es provisional hasta pulsar **Aplicar**. **Cancelar** conserva la cámara guardada.

![Edición de cámara: observador, objetivo, alturas y navegación provisional.](figuras/auditoria14960/camara.png)

*Edición de cámara: observador, objetivo, alturas y navegación provisional.*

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

## Cuándo se queda anticuada una vista

La guía define la vista; el ancla define dónde se coloca su dibujo. Mover el
**grupo completo de papel** conserva su validez y deja la guía en planta.
Cambiar la guía o la cámara regenera la representación, sin cambiar el edificio.
Editar un elemento desde el alzado sí cambia su fuente y actualiza esa vista;
las demás se diagnostican según sus dependencias.

Las piezas generadas no son un segundo modelo editable. Si se mueve una línea
suelta, se altera el contorno de un relleno o un título, se borra una pieza o se copia un detalle,
el estado queda **obsoleta**. El gestor y ARQVALIDAR lo indican. Actualizar
reconstruye los trazos desde el modelo y conserva las notas independientes.
Hasta entonces, no se permite editar la fuente desde esa proyección alterada.

La comparación usa tolerancia geométrica, sin redondear para decidir identidad.
Cambiar el color no altera la geometría. Las notas independientes, las guías y
las marcas en planta no se confunden con los trazos de papel. La comprobación
se conserva en el DXF y acompaña a Deshacer/Rehacer. No valida el contenido
arquitectónico de una anotación libre ni convierte el dibujo en una vista asociativa.

Para cambiar el nombre, use la ficha de vista; para desplazarla, seleccione el
grupo completo. Girar o deformar los trazos no redefine una cámara: vuelva a
la guía o a la ficha y Actualizar. Una representación de otra versión se
reconstruye al actualizar; no se promete compatibilidad de dibujos antiguos.

### Límites de las vistas

- Las guías ortogonales son horizontales en planta. No son secciones oblicuas 3D.
- Las caras curvas no se desarrollan automáticamente para una serie interior;
  use una proyección por línea y conserve esa distinción en el rótulo.
- Un borde libre o compartido cuyo contorno cambie necesita redefinirse.
  Las identidades ambiguas y las capas bloqueadas rechazan el cambio.
- El recorrido de perspectiva no tiene colisiones. Cancelar no cambia la cámara;
  Aplicar conserva su identidad y regenera el mismo dibujo.
- Las vistas derivadas y sus anotaciones no son el modelo transferido a IngeTrazo.
  El contrato lleva las caras y parámetros físicos; el PDF es una salida gráfica.

## Proyecciones de plantas vecinas: PROYECCIONESARQ

En la planta que está dibujando puede mostrar en trazos el forjado vinculado a la planta inmediatamente superior, con su desfase si queda por encima, sus huecos y los aleros que quedan por encima, hasta esa planta superior. También puede mostrar la escalera que llega desde abajo: su cota de llegada debe coincidir con la planta que recibe la proyección. Los tramos y contornos proceden del mismo modelo del edificio.

1. Abra *Documentación > Proyecciones de plantas vecinas* o escriba `PROYECCIONESARQ`.
2. Elija la planta que recibe el dibujo auxiliar.
3. Active lo que está encima, la llegada desde abajo, o ambas cosas.
4. Confirme *Generar o actualizar*. Puede volver a abrir la ficha para consultar su estado o eliminar el conjunto.

![Ficha de proyecciones de plantas vecinas](figuras/v14966/proyecciones.png)

*La ficha elige la planta receptora y separa las proyecciones superiores de la llegada inferior.*

Las capas `ARQ-PROYECCION-SUPERIOR@…` y `ARQ-PROYECCION-INFERIOR@…` son propias de cada planta. **No se imprimen por defecto**. Puede activar *Imprimir las proyecciones* en la ficha o configurar sus capas. Tampoco viajan en la planta de referencia de IngeTrazo ni al IFC.

El dibujo auxiliar se regenera al pedirlo; no cambia el modelo al mover el ratón. Después de cambiar un vuelo, un hueco o la escalera, consulte *Estado* o `ARQVALIDAR` y ejecute *Actualizar*. La actualización conserva la identidad del conjunto y las notas independientes y deja un solo paso de Deshacer. Deshacer y Rehacer restauran el trazado correspondiente.

La variante textual no abre fichas ni selectores:

```text
-PROYECCIONESARQ actualizar nivel="Planta baja" encima=Sí debajo=Sí imprimible=No
-PROYECCIONESARQ estado
-PROYECCIONESARQ eliminar nivel="Planta baja"
```

La escalera se muestra por su huella de tramos y mesetas; esta herramienta no representa una segunda escalera ni decide cómo debe construirse. Si no hay planta superior, puede mostrar el alero de cubierta que quede por encima. No se hace una proyección general de todos los elementos de otras plantas.

## Plano de carpintería: MEMORIACARP

Revise qué plantas y carpinterías entran, cómo se agrupan y si desea sección y rótulos. Después de cambiar una carpintería, use **Actualizar** para conservar la posición del plano ya colocado.

![MEMORIACARP: selección, agrupación y opciones de representación.](figuras/auditoria14960/memoria_carpinteria.png)

*MEMORIACARP: selección, agrupación y opciones de representación.*

`MEMORIACARP` (menú Arquitectura > Documentación) dibuja el plano de carpintería a partir de las puertas, ventanas, huecos y frentes de armario BIM del dibujo. No hay que preparar nada: lee las mismas piezas con las que se construye el 3D, de modo que las medidas del plano y las del modelo son siempre las mismas.

**Generar el plano.** Pulse Intro para abrir la ficha y elija:

- **Contenido:** Todo, solo la Tabla o solo las Fichas.
- **Planta:** una planta o todas.
- **Agrupar:** por marca o por planta.
- **Escala:** 1:20, 1:25 o 1:50. La inicial es la de `PARAMETROSARQ` > General > Escala.
- **Huecos sin carpintería, rótulos de marca en planta y sección horizontal:** sí o no.

Después indique el punto superior izquierdo del plano. Si en lugar de pulsar Intro designa directamente un punto, el plano se genera con las opciones por defecto.

**Marcas.** Las piezas iguales comparten marca: P (puertas), V (ventanas), H (huecos), A (frentes de armario) y T (ventanas de tejado). La ventana de una buhardilla es una V, distinta de las de los muros. Dos piezas son iguales cuando coinciden su tipo, material, apertura, hojas, medidas, cerco, antepecho, contraventana o persiana y forma (plana o curva); la posición y la mano no cuentan. Las marcas se guardan en el dibujo y no cambian al regenerar: si modifica una puerta, recibe la marca de otro tipo igual o una nueva. Para poner una marca a mano, escríbala en la ficha de `PROPIEDADESARQ` (o en `-PROPIEDADESARQ`): se aplica a todas las piezas iguales, y se rechaza si ya la usa otro tipo distinto. Una marca vacía vuelve a la numeración automática.

**Fichas.** Cada marca tiene una ficha con el alzado visto desde el exterior, el símbolo de apertura, cotas reales (con el estilo de cota activo), la sección horizontal con el espesor de muro más frecuente, el número de unidades y sus plantas, las manos, los materiales del cerco, la hoja y el vidrio, la superficie del hueco y los recintos a los que da. Las carpinterías curvas se dibujan desarrolladas y se rotulan «desarrollo». Las ventanas fijas y los huecos figuran «sin mano».

**Tabla.** Resume marca, unidades, tipo, ancho por alto, número y ancho de las hojas, apertura, manos, materiales, superficie por unidad y total, y plantas y recintos. Se dibuja con la tabla de IngeCAD, en líneas y textos, para que se conserve igual en DXF y DWG.

**Transmitancia.** Si el vidrio y el marco de la carpintería figuran con esos nombres en `BIBLIOTECAHE`, la ficha da una U estimada por áreas y la rotula «sin ψ», porque no incluye el puente térmico lineal del fabricante. Si falta algún dato, pone «sin datos». No sustituye al cálculo de la certificación energética.

**Ventanas de la cubierta.** La ficha de una ventana de tejado la dibuja vista de frente sobre el faldón, con su pendiente; la de una buhardilla mide el antepecho desde el faldón. Su rótulo de marca va con el dibujo de la cubierta.

![Plano de carpintería con fijos, ventanas de tejado y la ventana de una buhardilla.](figuras/v14939/memoria.png)

**Actualizar.** El plano queda en capas bloqueadas para no estropearlo por accidente. Si después cambia alguna carpintería, `ARQVALIDAR` avisa de que el plano está desactualizado. Escriba `MEMORIACARP Actualizar`: todos los planos del dibujo se rehacen en su sitio, con sus opciones, sin preguntar nada y en un solo Deshacer. Para mover el plano, desbloquee sus capas, desplácelo y vuelva a bloquearlas: Actualizar lo rehace donde esté. Los rótulos de marca en planta se mueven con su carpintería.

**Por la línea de órdenes.** `-MEMORIACARP` pregunta las mismas opciones sin cuadros de diálogo, y `-MEMORIACARP Actualizar` no pregunta nada.

**Actualizar las manillas del plano.** La representación actual de MEMORIACARP es la 6. Si el dibujo tiene un plano con una representación anterior —incluida la 4—, `ARQVALIDAR` lo avisa; `MEMORIACARP Actualizar` lo rehace en su sitio, con la misma identidad.

**Ventana oscilobatiente.** `VENTANAARQ` (y `-VENTANAARQ`) ofrece la apertura Oscilobatiente, con mano izquierda o derecha. La planta y el alzado muestran sus dos aperturas; en 3D la ventana se ve cerrada.

## Leyenda de capas y materiales: LEYENDAARQ

**LEYENDAARQ** (abreviatura `LY`) dibuja en la planta, en el punto que se indique, una leyenda que explica qué representa cada capa `ARQ-` **con contenido** en el dibujo —con su **muestra de color**— y qué **materiales constructivos** hay en uso (los de los tipos de muro y del catálogo del dibujo, con su clase constructiva). Solo lista las capas que de verdad tienen entidades: no inventa capas vacías; lo que no interese se borra o se apaga. Va en la capa `ARQ-LEYENDA`, la opción A la actualiza en su sitio y T cambia la altura del texto; dibujarla se deshace en un paso. Es documentación derivada del propio dibujo: ahorra rotularla a mano y la mantiene al día.

## Cotas automáticas: COTAMUROS

`COTAMUROS` acota con dos clics:

- **A través de los muros.** Si la línea atraviesa muros, acota en cadena todas las caras, pilares y jambas que cruza.
- **Por fuera, junto a una fachada.** Si la línea va por fuera, paralela a una fachada y a menos de 3 m, acota las esquinas y los huecos de esa fachada. La línea de cota queda donde se dibujó.

Añade la cota total más allá de la cadena; la opción `O` la quita o la vuelve a poner. La opción `T` cambia la altura del texto (0,20 m a escala 1:100). La orden sigue pidiendo líneas hasta pulsar Intro, y cada línea se deshace en un paso.

Los puntos salen del mismo contorno que el modelo 3D, así que las cotas miden las caras reales. Son cotas normales de IngeCAD, que se editan con sus herramientas. Van en la capa `ARQ-COTAS` con el estilo `ARQ`: metros, dos decimales con coma y trazo oblicuo.

**Siguen a los muros.** Si mueve, estira, añade o borra un muro, un pilar o un hueco, la cadena se vuelve a medir en el mismo paso: un solo Deshacer devuelve el muro y sus cotas. Además:

- las cotas que no cambian se quedan como están;
- una cota que usted haya borrado no vuelve;
- una cota cuyos puntos haya cambiado a mano se respeta y deja de seguir a los muros;
- el texto que haya escrito en una cota se conserva si la cadena mantiene el número de tramos;
- si mueve, gira o copia la planta con sus cotas, cada copia sigue a sus propios muros.

Si un muro sale de la línea que trazó, la línea se prolonga hasta 8 m para alcanzarlo.

**Varias plantas.** Las plantas están una encima de otra en el dibujo. `COTAMUROS` acota solo la planta activa y deja las cotas en la capa de esa planta (`ARQ-COTAS@P00`), que se apaga con ella. Las cadenas hechas antes de la 1.49.35 siguen midiendo todas las plantas: en un edificio de varias, bórrelas y vuelva a acotar.

### Cota de pendiente: COTAPENDIENTE

1. Designe una cubierta o una rampa por su dibujo.
2. Pulse un punto interior del faldón o del tramo cuya pendiente quiere expresar. Evite las limas, las cumbreras y los huecos; si el punto pertenece a dos pendientes distintas se solicita otro.
3. Pulse dónde colocar la cota.

El porcentaje sale de la superficie superior real del modelo. En una rampa curva puede variar a lo ancho; al pulsar una meseta horizontal, el resultado es 0 %. La cota es una `DIMENSION` de IngeCAD con el estilo `ARQ` y texto en porcentaje. Su longitud gráfica sirve para colocar el símbolo: no mide una longitud del edificio.

`COTAPENDIENTE Estado` consulta su vigencia. Si cambia la fuente, `ARQVALIDAR` y la revisión de impresión la señalan como obsoleta; `COTAPENDIENTE Actualizar` regenera las cotas obsoletas en un Deshacer. Si el punto original ha quedado fuera de la fuente, se informa y se debe designar de nuevo: no se inventa una pendiente. La variante `-COTAPENDIENTE` usa el mismo recorrido sin cuadros.

### Continuar una cadena: COTACADENA

Designe una cota lineal o alineada y pulse los extremos siguientes. Los puntos se proyectan sobre su dirección. **Intro confirma toda la cadena en un solo Deshacer**; Esc cancela los puntos pendientes y *Deshacer* retira el último punto aún sin dibujar. La cota de partida permanece y las nuevas son dimensiones nativas con el estilo del plugin. La variante `-COTACADENA` comparte el mismo comportamiento. No se continúa una cota angular.

Para acotar por barrido siga usando `COTAMUROS`: el segmento de dos puntos corta las caras reales de los muros, las mochetas y los pilares de la planta; de ahí sale la cadena. No se vuelven a medir los ejes como si fueran caras interiores.

![Recorrido en ventana de las nuevas herramientas](figuras/v14966/ventana.png)

*Modelo sintético, cotas nativas y auxiliares de proyección en la ventana de IngeCAD.*

## Cotas de todo el exterior: COTAEXTERIOR

`COTAEXTERIOR` (abreviatura `CX`) e `Intro` acotan todas las fachadas de la planta activa. No hay que designar nada.

![Planta acotada con COTAEXTERIOR y rotulada con ETIQUETAARQ.](figuras/v14935/planta.png)

Cada lado lleva hasta tres filas, de dentro afuera:

1. **Huecos:** las jambas de puertas y ventanas, con las esquinas.
2. **Quiebros:** las esquinas de la fachada, si tiene entrantes o salientes.
3. **Total:** la medida de ese lado del edificio.

Una fila que repetiría la anterior no se dibuja.

| Opción | Efecto |
| --- | --- |
| `D` | Distancia de la fachada a la primera fila (1,00 m) |
| `T` | Altura del texto (0,20 m, para escala 1:100) |
| `H` | Con huecos o sin ellos |

**Siguen al edificio**, como las de `COTAMUROS`: se vuelven a medir en el mismo `Deshacer`. Las que borre no vuelven y las que cambie a mano no se tocan. Si aparta una fila, las cotas nuevas de esa fila salen en la misma línea.

Repetir la orden rehace todas las cotas exteriores de la planta, también las borradas.

## Etiquetas: ETIQUETAARQ

`ETIQUETAARQ` (abreviatura `ET`) rotula carpinterías, muros y pilares. El texto no se escribe: se lee del elemento.

| Elemento | Etiqueta completa | Etiqueta breve (`B`) |
| --- | --- | --- |
| Puerta, ventana o hueco | Marca, ancho y alto | Marca |
| Muro | Tipo, espesor y sus capas, una por línea | Tipo y espesor |
| Pilar | Marca en la rejilla y sección | Sección |

1. Designe el elemento.
2. Marque el sitio del texto. Si queda lejos, se dibuja una línea con flecha.

**`T` rotula de una vez todas las carpinterías** de la planta activa que aún no tengan etiqueta. `A` cambia la altura del texto.

- Las marcas (P1, V2…) son las de `MEMORIACARP`. Una carpintería con etiqueta no repite el rótulo automático de ese plano.
- La etiqueta se mueve con su elemento, cambia si cambian sus datos y desaparece si lo borra. Todo entra en el mismo `Deshacer`.
- Al copiar un elemento con su etiqueta, la copia señala al elemento copiado.
- Si escribe otro texto a mano, se respeta y deja de actualizarse. Para recuperar el automático, borre la etiqueta y póngala otra vez.
- Doble clic en la etiqueta abre la ficha de su elemento.

## Parcela: VERTPOLY

`VERTPOLY` (o `VERTICES`) es la herramienta de parcelario. Designe la polilínea cerrada de la parcela y, si quiere, las de sus colindantes (por ejemplo, las del DXF de la cartografía de la Sede del Catastro insertado en el dibujo). Se abre una ficha con:

- **Datos:** la polilínea que es la parcela (si se designaron varias), su referencia catastral, el sistema de referencia (ETRS89 / UTM 28 a 31, o REGCAN95 en Canarias) y la superficie catastral.
- **Tabla de vértices** (Nº, X, Y y lado al siguiente), editable. Se añaden y quitan vértices, se elige el vértice 1 y se invierte el sentido.
- **Figura** con la parcela (azul), la parcela catastral importada (naranja, a trazos), las colindantes (gris) y, en rojo, los vértices señalados.
- **Validación gráfica:** contorno cerrado y simple; superficie y perímetro; diferencia con la superficie catastral (aviso por encima del 10 %); superficie fuera de la parcela catastral y sin incluir; vértices que no coinciden con uno catastral y su desplazamiento; solapes con las colindantes (error) y holguras de hasta 0,50 m entre linderos (aviso).
- **GML de Catastro:** *Importar GML de Catastro…* lee el GML de parcela descargado de la Sede (referencia, superficie, sistema y contorno) para compararlo; *Usar la geometría catastral* copia ese contorno en la tabla; *Exportar GML de la parcela…* escribe el GML INSPIRE de parcela catastral (anillo exterior cerrado y en sentido antihorario, coordenadas completas) que se usa en una representación gráfica alternativa.
- **Enclaves interiores:** una polilínea cerrada que queda dentro de la parcela es un enclave, es decir, suelo que la parcela rodea y que no es suyo. Se descuenta de la superficie, entra en la validación y se escribe en el GML como borde interior. Desígnela junto con la parcela, o téngala en la capa `ARQ-PARCELA`, donde se reconoce sola. *Usar la geometría catastral* trae también los enclaves del GML importado y, al aceptar, se dibujan. Para quitar uno, borre su polilínea. En el cuadro de coordenadas, sus vértices son E1.1, E1.2… Un enclave que sale de la parcela, se corta a sí mismo o pisa a otro impide escribir el GML, y se dice cuál es.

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

Se dibujan los lados nuevos con su medida rotulada fuera del triángulo y legible, y la superficie del triángulo en su centro (`Superficie` lo activa o desactiva; `Altura` cambia la altura de los textos). La línea de órdenes informa de la superficie, de los tres ángulos y del total acumulado. Si el ángulo en el **vértice nuevo** es menor de 20° o mayor de 160°, avisa de que el triángulo es poco fiable e indica cuánto movería el vértice un centímetro de error en la cinta. Los ángulos de los otros dos vértices no amplían el error.

- `1` y `2` **encadenan** el siguiente triángulo sobre los lados nuevos (A–C y C–B), sin designarlos.
- `Control` compara la distancia entre dos vértices con una **medida de control** tomada en obra (una diagonal no usada); admite 5 cm o el 1 % de la medida.
- `Deshacer` quita el último triángulo y lo descuenta del total.
- Intro, con la línea base pendiente, da la **superficie total** y pide un punto para rotularla (Intro otra vez: sin rótulo).

Todo va a la capa `ARQ-SOLAR`; cada triángulo es un paso de Deshacer. El cálculo no cambia el SCP del dibujo y trabaja en doble precisión, también con coordenadas UTM.

## Preparar el plano y obtener un PDF

**Antes de imprimir.** Abra `VISTASARQ`: compruebe el estado de alzados,
secciones e interiores y actualice los pendientes. Revise también las cámaras.
Actualice `MEMORIACARP`, el cuadro de superficies y la leyenda cuando corresponda.
Ejecute `ARQVALIDAR`, localice sus incidencias y guarde el dibujo.

**Una planta por hoja.** Elija el nivel activo y apague las capas de las otras
plantas con los controles de nivel. No cambie las elevaciones para separar las
plantas en papel. Apagar una capa cambia la presentación, no elimina el modelo.
Para vistas derivadas, seleccione su grupo y prepare una ventana de impresión
que incluya títulos, niveles y anotaciones.

1. Ejecute la orden nativa `PRINT` de IngeCAD (o Impresión en el menú Archivo).
2. Elija papel, orientación y área. Para una hoja de ejemplo se usa A3 horizontal.
3. Indique las unidades: el modelo se dibuja en metros; la impresión convierte
   metros a milímetros de papel. Elija una escala, por ejemplo 1:50 en planta
   o 1:100 para una sección. «Ajustar» no equivale a una escala normalizada.
4. Revise grosores, colores y la tabla de estilos. `monochrome.ctb` convierte
   colores a negro; conserve los grosores que distinguen corte, visto y tierra.
5. Compruebe la vista previa y el encuadre. Use el botón PDF, escriba la ruta
   y guarde. Abra el fichero resultante y revise papel, escala, textos y geometría.

La capa `ARQ-VISTA-GUIAS` es auxiliar **no imprimible**. Las marcas de sección
sí se pueden imprimir en planta. No apague las marcas para ocultar una guía
si desea conservar sus flechas y referencias en el plano.

Una perspectiva es una proyección central **sin escala métrica**: no la acote
ni le atribuya una escala 1:n. Puede imprimirla ajustada al papel, con su nombre
y cámara, como vista geométrica de apoyo. Para medir utilice planta, alzado,
sección o los parámetros del elemento original.

El PDF es documentación gráfica: no contiene el contrato BIM editable. Guarde
el DXF/DWG y, cuando proceda, el `.arqbim` junto a la entrega. El recorrido de
esta versión utiliza la impresión y el selector reales del anfitrión; no un
exportador paralelo que dibuje otra geometría.

![Impresión nativa del alzado interior: área, papel y escala. Modelo sintético propio.](figuras/v14923/impresion_interiores.png)

![Hoja de alzados interiores obtenida del PDF nativo de IngeCAD.](figuras/v14923/pdf_interiores.png)

### Revisión informativa antes de imprimir

Al empezar `FORMATO` se muestran avisos en la línea de órdenes. En el cuadro nativo de impresión se muestra también una revisión informativa: vistas y proyecciones obsoletas, pendientes sin actualizar, capas visibles que no se imprimirán, datos de nivel incoherentes y carpinterías sin muro anfitrión. Los criterios de integridad son los mismos que usa `ARQVALIDAR`.

![Avisos en el cuadro nativo de impresión](figuras/v14966/revision_impresion.png)

*Los avisos no bloquean la salida a PDF ni a la impresora. Puede volver al dibujo, corregirlo y abrir de nuevo el cuadro.*

Revise sobre todo las ayudas y proyecciones: que se vean en pantalla no significa que se impriman. La revisión de capas se refiere a su visibilidad en el modelo; no sustituye la comprobación de cada ventana gráfica o presentación. Si el diagnóstico no se puede completar, lo dice y mantiene disponible la impresión. Los datos no se reparan automáticamente al sacar un plano.

## Mediciones en BC3: MEDICIONESARQ

`MEDICIONESARQ` mide el modelo y escribe un fichero BC3 (FIEBDC-3) que abren los programas de presupuestos. Puede asignar a cada elemento las partidas de su base de precios. El fichero lleva las mediciones, sin precios: los pone su programa al cargar la misma base.

![Mediciones de un edificio de ejemplo con una base inventada. La columna «Descuenta huecos» sigue el texto de cada partida.](figuras/v14933/mediciones.png)

### Asignar las partidas

1. Escriba `MEDICIONESARQ`. Arriba aparecen los elementos del modelo, agrupados por tipo, con su cantidad.
2. La primera vez, pulse **Elegir base…** y busque el `.bc3` de su base. También vale el `.zip` descargado, sin descomprimir. La ruta se recuerda para los demás proyectos.
3. Señale un elemento. Puede señalar varios con Ctrl o Mayús si llevan la misma partida.
4. Escriba palabras o un código y pulse **Buscar**. Al señalar una partida se lee su texto completo.
5. Pulse **Asignar** o haga doble clic en la partida. Repita con las demás: un muro puede llevar la fábrica, el aislamiento y el enfoscado.
6. Pulse **Guardar**. Las asignaciones quedan en el dibujo, con un solo Deshacer.

**Exportar BC3…** guarda y pide el nombre del fichero. Lo que no tenga partida sale con un código propio en su capítulo: nada se queda fuera.

Para cambiar una partida ya asignada, señálela en la tabla central, corrija **Veces** o **Huecos** y pulse **Asignar** otra vez. **Veces** multiplica la medición: por ejemplo, 2 para un enfoscado por las dos caras.

### Huecos que se descuentan

Cada partida dice en su texto cómo se mide, y el plugin lo aplica:

| El texto de la partida dice | Se descuentan |
| --- | --- |
| «deduciendo huecos superiores a 2 m²» | Los de más de 2 m² |
| «deduciendo huecos» | Todos |
| «a cinta corrida», «sin deducir huecos» | Ninguno |
| Nada, u otra regla | Los de más de la superficie general de la ficha, con un asterisco |

Si no está de acuerdo, elija otra opción en **Huecos** antes de asignar. La superficie general empieza en cero: se descuentan todos.

### Cómo se mide cada cosa

| Elemento | Unidad | Otras posibles |
| --- | --- | --- |
| Muros y particiones | m², por el eje de la pared ya resuelta: una esquina no se cuenta dos veces | m³, m, ud |
| Pilares | m³; los de acero, kg | m, ud |
| Forjados y cubiertas | m² | m³; los forjados, también ud |
| Estructura de cubierta | m³ la madera, kg el acero | m, ud |
| Solados, techos y paredes | m² de cada recinto, por zonas secas, húmedas, garajes y exteriores | — |
| Rodapié | m en zonas secas, sin los huecos que llegan al suelo | — |
| Puertas, ventanas y armarios | ud | m² |
| Peldaños | m, uno por peldaño | — |
| Barandillas, bajantes y canalones | m | ud |
| Aparatos, muebles y ascensores | ud | Los muebles, también m |

Solo se asignan partidas cuya unidad tenga el elemento. Si no casa, la ficha lo avisa.

- **Reforma:** lo que se conserva no se mide. Lo que se derriba va al capítulo Demoliciones.
- **Revestimiento exterior:** asígnelo al muro de fachada. El de paredes es solo el interior.
- **Cada línea lleva el identificador del elemento** detrás del signo `#`: el mismo del `.arqbim`. Es también el del IFC que escribe el plugin, de modo que la medición se puede enlazar con el modelo. El IFC de IngeTrazo pone otros.

Las asignaciones son por tipo. Si cambia el espesor o el tipo de un muro, pasa a ser otro elemento y hay que asignarle partida. Vuelva a exportar cuando cambie la planta.

`-MEDICIONESARQ` hace lo mismo por línea, con las opciones `Lista`, `Base`, `Partida`, `Quitar`, `Descuento` y `Exportar`.

## Seleccionar por atributos: SELECCIONARQ

Esta orden sirve, por ejemplo, para seleccionar todos los muros de fachada de 30 cm o las ventanas de un tipo concreto. Combina los filtros que rellene: clase, tipo, categoría del muro, nivel, espesor del muro y fase. Un campo vacío no limita la búsqueda.

![Selección de muros por atributos](figuras/v14966/seleccionar.png)

*Ejemplo sintético: clase Muro y espesor de 0,30 m. Las coincidencias se entregan a la selección nativa de IngeCAD.*

El espesor se compara con tolerancia. La fase de una carpintería sin fase propia se toma de su muro. Seleccionar no cambia el dibujo ni deja un paso de Deshacer; las operaciones posteriores sobre la selección siguen siendo las de IngeCAD. Las capas bloqueadas y los filtros nativos de selección conservan su efecto.

```text
-SELECCIONARQ clase=muro categoria=fachada espesor=0,30
-SELECCIONARQ clase=ventana tipo="Ventana del proyecto"
-SELECCIONARQ nivel="Planta primera" fase=demoler
```

Los nombres de tipos y niveles con espacios se escriben entre comillas. La búsqueda compara el nombre completo del tipo. `FICHAARQ` sigue editando la selección con sus validadores habituales.

## Comprobaciones y reparación

Antes de exportar, ejecute `ARQVALIDAR`; si avisa de algo, `UNIONESARQ` suele repararlo.

`ARQVALIDAR` **localiza** las incidencias que señalan un elemento concreto (muro, pilar, hueco, cubierta, contorno): las **numera** al final del listado y, escribiendo `ARQVALIDAR N`, va a la incidencia N y **selecciona** su elemento en el dibujo (IngeCAD lo encuadra), para no tener que buscarlo a mano. Sigue siendo una lectura: no modifica nada.

**Interferencias.** `ARQVALIDAR` busca también elementos que ocupan el mismo sitio, con la geometría que se exporta (los muros ya recortados por los pilares). Dos elementos chocan si se solapan en planta (más de 1 mm²) y también en altura; tocarse no es un choque. Se revisan estos casos:

- un **pilar** que invade una puerta, una ventana o un hueco, o que se solapa con otro pilar, con un mueble o con una escalera;
- un **mueble** que invade un muro, otro mueble, una escalera o una puerta o ventana;
- una **escalera** que invade un muro o un hueco;
- un **forjado** que atraviesa una puerta, ventana o hueco, o que cruza una escalera: falta el hueco de forjado.

Cada interferencia dice los dos elementos, el área común en planta y su lado aproximado, y se localiza con `ARQVALIDAR N`, que selecciona los dos. El recuento sale en la primera línea. No se comparan muros entre sí (sus encuentros los resuelve el plugin), ni pilares con muros o forjados, ni recintos, cubiertas o armarios.

| Orden | Qué hace | ¿Modifica el dibujo? |
| --- | --- | --- |
| `ARQVALIDAR` | Cuenta muros, pilares, huecos, segmentos e interferencias y avisa de incidencias: líneas de contorno sin muro BIM (copiadas o movidas solas), contorno desactualizado, datos dañados, elementos que se solapan | No |
| `UNIONESARQ` | Lee el dibujo, da identidad nueva a las copias, actualiza los datos BIM desde la geometría CAD y regenera contornos, símbolos y recintos | Sí, en un paso de `Deshacer` |
| `DIAGNOSTICOARQ` | Cuenta muros, pilares y huecos y muestra los avisos del motor de encuentros | No |
| `ARQDIAG` | Muestra la versión cargada y el estado del plugin | No |

Que `ARQVALIDAR` no avise de nada no garantiza que el 3D o el IFC sean válidos: comprueba la integridad del dibujo y de sus datos, no la geometría final en IngeTrazo.

**Validación del IFC.** Para comprobar el fichero IFC final hay un programa aparte, `scripts/validar_ifc.py`, en el ZIP de fuentes. Usa IfcOpenShell, que no necesitan ni IngeCAD ni IngeTrazo (`pip install ifcopenshell`):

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

Escribe un informe y termina con error si algo falla. Avisa, sin darlo por error, de los elementos sin tipo: la presencia y clasificación de tipos debe comprobarse en el fichero IFC final.

### Datos incompletos o dañados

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

Un número imposible (NaN o infinito) en un elemento ya no impide trabajar con el resto: se conserva su dibujo, se excluye del modelo y el aviso dice qué elemento es y en qué capa está.

### Archivos y catálogo de niveles

Los contratos .arqbim y los JSON de catálogos se guardan mediante un temporal
propio y sustitución atómica; un fallo no trunca el archivo anterior. Los CSV
conservan su codificación. Los JSON se escriben en UTF-8 sin BOM.

Si ARQVALIDAR detecta un catálogo de niveles corrupto, informa una sola incidencia
del documento. Las comprobaciones que necesitan elevaciones fiables quedan
pendientes. EXPORTARBIM cancela antes de escribir y -EXPORTARBIM termina antes
de pedir ruta: no se ofrece omitir entidades ni se inventan alturas. Restaure
una copia válida del catálogo o del dibujo antes de exportar. No hay reparación
automática ni cambios del modelo al diagnosticar.

### Informe para pedir ayuda

ARQDIAG incluye las incidencias recuperables recientes de la sesión, con su
operación, entidad o identificador, tipo de error y ubicación. Permite copiar
el informe para reproducir el problema. El diario conserva un máximo de 64
avisos y no se guarda en el dibujo. Los avisos de una entidad se filtran por
el dibujo activo; los cálculos sin entidad se identifican como avisos de sesión.

## Comprobaciones del CTE

Este capítulo corresponde al modo **Modelo Térmico**. Son ayudas para proyectar: no sustituyen a los programas reconocidos ni al criterio del técnico.

### 1. Datos de partida: PROYECTOARQ

`PROYECTOARQ` pide la **provincia**, el **municipio**, la **altitud**, el norte y los usos del edificio. Con la provincia y la altitud deduce la zona climática por la tabla del Anejo B del DB-HE; también puede fijarla a mano. Al terminar, lista lo que falta.

**El municipio decide la zona de radón** (DB-HS 6). La ficha ofrece los municipios de la provincia que figuran en el apéndice B y dice la zona debajo. Si el suyo no está en la lista, escríbalo.

**En Extremadura, el municipio decide también la zona climática.** La Junta de Extremadura tiene un documento reconocido del CTE (CTE-DR-052/16) con la zona de cada uno de sus 387 municipios, que prevalece sobre la tabla del Anejo B. En Badajoz y Cáceres, la ficha ofrece todos los municipios; al elegir uno, la zona sale del documento y no hace falta la altitud. Sin municipio, se usa la tabla con la altitud. La zona del documento y la de la tabla no siempre coinciden: manda la del documento.

![Zona climática por el municipio en Extremadura.](figuras/v14943/ficha_proyecto.png)

**La provincia es necesaria**: de ella salen el clima de los doce meses para las condensaciones, la radiación solar y la norma de habitabilidad.

### 2. Panel de cumplimiento: CUMPLIMIENTOCTE

Una fila por exigencia, con su valor, su límite, su apartado y un color:

| Estado | Significado |
| --- | --- |
| CUMPLE (verde) | Cumple en lo que el plugin comprueba; lea la columna de alcance |
| INCUMPLE (rojo) | No llega al límite |
| REVISAR (ámbar) | Hay un motivo para mirarlo, pero decide usted |
| PENDIENTE (ámbar) | Falta un dato; se dice cuál |
| NO APLICA (gris) | Esa exigencia no afecta a este elemento o proyecto |
| NO COMPROBADO (gris) | El plugin no lo mira. Nunca sale en verde |

Doble clic en un elemento lo selecciona y lo encuadra. *Actualizar* repite el cálculo después de editar. *Exportar informe* guarda la justificación en HTML imprimible o en CSV.

**Expediente para la memoria: EXPEDIENTEARQ.** Guarda junto al dibujo un fichero `.arqexp` (`casa.dxf` → `casa.arqexp`) con lo que el plugin sabe del proyecto: datos de partida, niveles, cuadro de superficies, tipos con sus capas y cuántos elementos los usan, la U de cada elemento de la envolvente y todas las filas de este panel, con su estado, su origen y la edición de la norma. Es el formato de intercambio destinado al módulo independiente MEMORIAS-CTEX. No cambia el dibujo.

- Los elementos van por su identidad BIM, que no cambia al guardar y abrir el dibujo.
- Cada tipo constructivo lleva su masa superficial y su aislamiento acústico (RA, RA,tr y las mejoras de trasdosados, suelos flotantes y techos). Lo declarado en `TIPOLOGIAS` prevalece; si no, la masa se calcula con las capas y la biblioteca térmica, o se toma la que declara el catálogo. El aislamiento solo figura si está declarado: el plugin no lo calcula. Las filas del DB-HR del panel van con las demás comprobaciones.
- Cada norma citada lleva su edición cuando está registrada. Habitabilidad identifica el Decreto 10/2019, pero mantiene pendiente el cotejo completo; no se inventa una fecha de revisión.
- Lleva dos huellas. La *huella del modelo* resume los metadatos BIM, los parámetros y el catálogo de niveles del dibujo. La *huella del contenido* resume todo lo exportado, así que también cambia si cambia un resultado sin tocar el dibujo, por ejemplo al cambiar la biblioteca térmica. La memoria está al día solo si coinciden las dos.
- Lo que el plugin no comprueba va como «NO COMPROBADO». Un bloque que no se puede leer va como incompleto, con su motivo. Una entidad con datos BIM ilegibles no se exporta, pero queda declarada con su manejador y su capa para que la encuentre (`ARQVALIDAR` la repara). El fichero no certifica el proyecto.
- El dibujo tiene que estar en metros: si no, EXPEDIENTEARQ no escribe nada y le pide que convierta las unidades.
- No lleva aún los agentes, la referencia catastral, el urbanismo, las instalaciones calculadas ni las mediciones: el fichero lo dice, para que la memoria los pida.
- `-EXPEDIENTEARQ ruta.arqexp` lo guarda donde se indique.
- Desde la 1.49.73, cada recinto conserva su identidad BIM, unidad de uso y uso deducido del nombre si no está declarado. Los totales se separan por unidad; los recintos sin asignar tienen un grupo propio. Las superficies se siguen midiendo por las caras interiores.
- Cada elemento de envolvente enlaza su tipo constructivo con la lista de soluciones. Si no tiene tipo, se exportan sus capas; si tampoco hay capas, se explica el motivo.
- El expediente añade las alturas de evacuación y la demanda de ACS como números del mismo cálculo del panel. Un dato desconocido queda en `null`, con su motivo: no significa cero. Las pérdidas globales no se convierten en un reparto mensual supuesto. Un dormitorio supuesto por el cálculo queda identificado.
- El contrato completo, los dos ejemplos sintéticos reproducibles y las limitaciones están en `docs/CONTRATO_ARQEXP_v1.md`. No se añade una nueva comprobación normativa ni una certificación.

### 3. Transmitancia de cada elemento

La U sale de las capas del tipo de muro y de la biblioteca térmica. El nombre del material se reconoce aunque cambien las mayúsculas, las tildes o los espacios. Si coincide con dos materiales, no elige: avisa.

**Medianeras.** Se comparan con su límite de la tabla 3.1.1.a. Si lo superan, el resultado es «REVISAR»: el plugin no sabe si al otro lado hay un edificio habitable. No entran en el coeficiente K.

### 4. K y control solar del edificio: HEGLOBAL

`HEGLOBAL` mide la envolvente por la cara interior de los recintos de tipo interior y calcula K y q_sol;jul.

- **Fachadas.** Cada lado de un recinto se divide donde cambia lo que hay detrás: otra estancia, una medianera o el exterior. Así, en una planta en L, solo cuenta como fachada la parte que da fuera.
- **Techos.** Si a una estancia la cubren varias cubiertas, cada una aporta su U en la superficie que tapa. La parte sin cubierta dibujada usa la U que usted declare.
- **Puentes térmicos.** Usa los valores Ψ del DA DB-HE/3. Si no indica el grupo de un encuentro, toma el más desfavorable.
- **Lo que hay que declarar:** tipo de intervención, grupo de cada encuentro y U de suelos y cubiertas sin capas. Un dato que falta deja el resultado «PENDIENTE»; nunca se toma como cero.

### 5. Condensaciones

Se comprueban los muros de **fachada** con sus capas declaradas desde el exterior, en las condiciones del DA DB-HE/2: 20 °C y 55 % de humedad dentro, y la media de cada mes en la capital de la provincia fuera. Si el proyecto está a más altitud que la capital, se corrige la temperatura (1 °C menos cada 100 m) y la humedad.

Primero se mira enero. Si condensa, se hace el **balance anual**: cuánta agua se acumula en los meses fríos y cuánta se evapora después.

| Resultado | Qué significa |
| --- | --- |
| CUMPLE | No condensa dentro del muro, o lo que condensa se evapora en el año sin llegar al aislante. Se da el máximo acumulado, en g/m² |
| INCUMPLE | El agua no se evapora en el año: se acumula de un año a otro |
| REVISAR, aislante mojado | Se evapora, pero llega al aislante. El DA no lo admite salvo que se justifique que no le afecta |
| REVISAR, riesgo de mohos | El factor de temperatura fRsi no llega al mínimo de la zona |

Los muros en contacto con el terreno están exentos. Los puentes térmicos no se comprueban aquí.

Fuente: [DA DB-HE/2, edición de octubre de 2013](https://www.codigotecnico.org/). Compruebe si hay una edición posterior.

### 6. Bibliotecas de materiales

**BIBLIOTECAHE** guarda la biblioteca térmica del usuario: materiales (λ, densidad, calor específico, difusión de vapor o resistencia), composiciones por capas, vidrios (U y g⊥), marcos y huecos. El plugin **no distribuye** el catálogo de la Herramienta Unificada LIDER-CALENER: cada usuario lo importa una vez desde su instalación, como hacen otros programas de cálculo.

| Orden | Qué hace |
| --- | --- |
| `BIBLIOTECAHE descargar` | **Descarga e importa** el catálogo público de la Herramienta Unificada que mantiene el IETcc-CSIC: 761 materiales, 428 composiciones (177 fachadas, 188 cubiertas, suelos, medianeras y particiones), 258 vidrios y 17 marcos. Hace falta conexión a internet. Conserva los materiales añadidos desde el catálogo autonómico |
| `BIBLIOTECAHE importar` | Importa el `BDCatalogo.bdc` de la instalación (si hay uno en `C:\ProgramasCTEyCEE`) o el que se elija; también acepta el `.bdc.utf8.gz` del IETcc o un ZIP |
| `BIBLIOTECAHE importar <ruta>` | Importa ese fichero |
| `BIBLIOTECAHE complementar <ruta>` | Añade los materiales de otro `.bdc` que falten en el catálogo importado, p. ej. la librería genérica `LibreriaMatCALENERGT.bdc` de CALENER-GT. El catálogo importado prevalece: un material del mismo nombre no se toca. Vuelva a complementar después de cada `importar`, que sustituye la biblioteca entera |
| `BIBLIOTECAHE buscar <texto>` | Materiales que contienen el texto, sin distinguir tildes ni mayúsculas |
| `BIBLIOTECAHE u <composición>` | U de una composición del catálogo como muro; con `/ techo` o `/ suelo`, como cubierta o como suelo sobre el exterior (resistencias superficiales del DA DB-HE/1) |
| `BIBLIOTECAHE zona <X>` | Fija la zona climática de invierno (α, A, B, C, D, E) **guardada en el dibujo** (viaja con el DXF, como el norte). Sin fijarla, la comprobación DB-HE 1 de la ficha de muro avisa en vez de suponer una zona |
| `BIBLIOTECAHE verano <1…4> [g_objetivo]` | En Modelo Térmico, fija la severidad de verano y un objetivo solar del proyecto. No supone un g límite reglamentario. `sin_fijar` retira el dato |
| `BIBLIOTECAHE envolvente <ruta.csv>` | En Modelo Térmico, exporta U de muros y cubiertas y los tres criterios de huecos, incluidos pendientes y motivos. Ruta escrita, sin selector |
| `BIBLIOTECAHE climas [carpeta]` | Elige la carpeta de los `.MET` de los climas de referencia del CTE, para todos los proyectos; sin carpeta, dice cuál está elegida |
| `BIBLIOTECAHE perfil <ruta.csv>` | Perfil de obstrucción de cada hueco, cada 10° de azimut, para los programas de certificación |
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

**Sombra de los huecos.** Con la opción «Del modelo: cálculo geométrico con el clima, o tablas», el Fsh;obst sale del dibujo.

*Cálculo geométrico.* Es el método que describe la Guía de aplicación del DB-HE: la parte de la radiación que los elementos fijos bloquean antes de llegar al vidrio. Para cada hora de julio del clima de referencia de la zona se proyecta sobre el vidrio la sombra de todo lo que hay delante, y se **suma como superficie**. La parte en la que dos sombras coinciden se cuenta una sola vez: un balcón y una aleta juntos no se multiplican ni se toma el menor. Entran:

- las **jambas y el dintel**, según el espesor del muro y la posición de la carpintería;
- balcones, forjados que vuelan, aleros, lamas y aletas;
- los **obstáculos remotos** (`OBSTACULOARQ`) y el resto del propio edificio: un ala que sombrea a la otra.

Cuentan la radiación directa, la difusa del cielo y la reflejada por el suelo. El toldo, las persianas y las contraventanas son **protecciones móviles**: no entran aquí, sino en el g con la protección. La pestaña DB-HE 1 muestra el Fsh y lo que quita cada elemento por sí solo; el listado de la envolvente añade `Fsh_geometrico`, `Fsh_directa`, `Fsh_difusa`, `sombra_de` y `clima`.

*El clima.* Hacen falta los ficheros `.MET` de los climas de referencia del CTE, que se descargan del portal del CTE. Descomprímalos en una carpeta y elíjala una vez con `BIBLIOTECAHE climas <carpeta>`: vale para todos los proyectos. Se usa el de la zona climática y la provincia de `PROYECTOARQ`: `zonaC3.met` en la península, Baleares, Ceuta y Melilla, y `zonaC3c.met` en Canarias (`zonaAlfa3c.met` en las zonas α). Con el clima C3 real, la sombra de las jambas de una ventana con el cerco centrado en un muro de 30 cm da 0,67, lo mismo que la tabla 17 del DA.

*Sin clima*, el Fsh sale de las tablas del DA: retranqueo (tabla 17), voladizo medido (tabla 16) y lamas (tabla 18), tomando la que más sombra da. El panel dice por qué no se calculó.

*Perfil de obstrucción.* `BIBLIOTECAHE perfil ruta.csv` escribe, para cada hueco, la elevación del horizonte tapado cada 10° de azimut, para el patrón de sombras de los programas de certificación. Cuenta los obstáculos y el resto del edificio, no las jambas del propio hueco, que esos programas piden como retranqueo.
Contraste las condiciones del producto y el DB-HE oficial en el portal CTE.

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

La biblioteca se guarda en la carpeta de configuración del usuario (en Windows, `%APPDATA%\IngeCAD\arquitectura_ingecad\biblioteca_termica.json`) y sirve para todos los proyectos; no se copia al dibujo. Las referencias rotas del propio catálogo se avisan al importar. La U que calcula sirve para tantear tipos de muro mientras se dibuja; no sustituye a los programas reconocidos.


**Preselección por clima (PRESELECCIONHE).** Muestra las soluciones multicapa de sus bibliotecas que pueden cumplir el DB-HE en una zona climática y descarta las demás, con el motivo:

- **Qué recorre:** las composiciones del catálogo del Ministerio (BIBLIOTECAHE) y las soluciones del catálogo autonómico importado (CATALOGOEC), por elemento: fachadas, cubiertas, suelos, en contacto con el terreno, medianeras y particiones con espacios no habitables, y huecos.
- **Plantillas del Ministerio.** Sus composiciones traen el aislante por definir («AT», «Aquí va el aislante»). La orden calcula el **espesor de aislante que necesita cada una en la zona**, en escalones de 1 cm, con el aislante que elija (EPS de λ 0,037 por omisión). Descarta las que no tienen capa de aislante y no cumplen, y las que necesitarían más del máximo (20 cm por omisión).
- **Qué comprueba:** U frente a U límite (DB-HE 1, tabla 3.1.1.a), el factor fRsi frente al riesgo de mohos y, con la provincia del proyecto (PROYECTOARQ), las condensaciones con su balance anual (DA DB-HE/2). En las soluciones autonómicas de cubierta y forjado, cuyo orden de capas no está confirmado, solo U y fRsi.
- **Soluciones del catálogo autonómico.** Sus materiales se emparejan con los del Ministerio, que prevalece. Si alguno no tiene equivalente, se usan los datos del propio catálogo, con aviso y sin tocar su biblioteca. Si ni así se puede recalcular, porque el IFC no trae la resistencia de las fábricas («T»), se juzga con la U que declara el catálogo, señalada como tal y sin evaluar condensaciones.
- **Huecos:** cada vidrio con cada marco, con la fracción de marco indicada (0,25 por omisión): U_H = (1 − FM)·U_g + FM·U_m.
- **Resultado:** APTA, DESCARTADA (con el motivo) o SIN DATOS. Las aptas salen primero y, entre ellas, las más delgadas; en los huecos, las de menor U.
- «Crear tipo de muro con la elegida» la convierte en tipo de muro del dibujo (fachada, medianera o muro en contacto con el terreno), con un Deshacer.
- `-PRESELECCIONHE fachada zona D todas` da la lista por línea; `aislante «nombre»`, `max 15` y `marco 0,3` cambian el aislante, el máximo en cm y la fracción de marco.

Es una preselección elemento a elemento: el edificio cumple, o no, con el coeficiente global K (HEGLOBAL) y, en verano, con qsol;jul.

### 7. A qué vivienda pertenece cada recinto: UNIDADUSO

En un bloque, el panel necesita saber qué recintos forman cada vivienda y cuáles son zonas comunes. En una vivienda unifamiliar no hace falta: todo es la misma vivienda.

1. Escriba `UNIDADUSO` y designe los rótulos de los recintos, o pulse Intro y haga clic dentro de ellos. `Todos` toma los del dibujo.
2. Elija `Vivienda`, `Comun`, `Otro` o `Quitar`.
3. Escriba el nombre de la unidad, por ejemplo `1.º A`. Si ya existe, los recintos se añaden a ella.
4. En una vivienda, diga si **debe ser accesible**. Márquelo solo en las que obligue la reserva.

Se guarda en los recintos, se deshace en un paso y viaja en el `.arqbim`. Mientras haya recintos sin asignar en un bloque, las filas que lo necesitan quedan «PENDIENTE».

### 8. Particiones entre viviendas y cambio de aire (DB-HE 1)

- **Particiones** (tabla 3.2). Cada muro entre dos viviendas, o entre una vivienda y una zona común, se compara con su límite. 

  Entre plantas, **cada forjado tiene su propia U**, calculada con las capas de su tipología y el flujo de calor ascendente, que es el desfavorable. Para dar capas a un forjado, asígnele una tipología en `TIPOLOGIAS` o cree una desde el catálogo con `CATALOGOEC tipo`. Si un forjado no tiene capas, se usa la U que declare en `HEGLOBAL` como «U de los forjados entre unidades que no tienen capas»; sin ella, queda «PENDIENTE».
- **Cambio de aire n50** (tabla 3.1.3.b). Se calcula sin ensayo, con el método del Anejo H: la parte opaca con su valor de referencia y cada hueco con su clase de permeabilidad. Solo se exige en edificios nuevos de uso residencial privado de más de 120 m² útiles. Un hueco sin clase declarada lo deja «PENDIENTE».

### 9. Ventilación de las viviendas (DB-HS 3): VENTILACIONARQ

`VENTILACIONARQ` calcula los caudales de cada vivienda con la tabla 2.1, según sus dormitorios, e iguala la admisión y la extracción subiendo la menor. Da también las aberturas de admisión, extracción y paso de la tabla 4.1.

- `Adoptar` guarda los caudales en los recintos; `Quitar` los borra.
- El panel comprueba los caudales guardados. Si después cambia los usos o añade un dormitorio, lo señala.
- La **ventilación natural complementaria** de cocinas, comedores, dormitorios y salas se comprueba sola: las ventanas deben abrir al menos 1/20 de la superficie útil. Una corredera de dos hojas abre la mitad.
- En trasteros y garajes, el panel da el caudal exigible.
- No se comprueban conductos, extractores ni la campana de la cocina (50 l/s).

El uso de cada recinto decide su papel. Revíselo en su ficha, o elija su clasificación DB HS 3.

### 10. Incendio (DB-SI)

| Fila | Qué mira |
| --- | --- |
| Superficie del sector | La construida de todo el edificio frente a 2500 m² |
| Muros y forjados que separan | La clase declarada frente a la exigida entre zonas |
| Puertas entre zonas separadas | Clase EI2 con cierre C5, y si hace falta vestíbulo de independencia |
| Ascensores entre sectores | Puertas E 30, y vestíbulo donde abre a un aparcamiento o local de riesgo |
| Medianeras | EI 120 en los muros de categoría medianera |
| Resistencia de la estructura | R de pilares, forjados y muros de carga, según uso y altura (SI 6, tabla 3.1) |
| Ocupación | Personas por recinto, con la tabla 2.1. Fuera de las viviendas necesita la clasificación DB SI de la ficha |
| Salidas y recorridos | De la puerta de cada vivienda a la escalera o a la calle, rodeando escaleras y huecos |
| Escaleras y puertas | Anchura de la escalera común y de las puertas de las zonas comunes, y si la escalera debe ser protegida por su altura |

**Declarar la resistencia al fuego: FUEGOARQ.** Designe muros, puertas, pilares, forjados o ascensores y escriba la clase: `EI 60`, `REI 120`, `R 90`, `E 30` o, en puertas, `EI2 60-C5`.

- Por defecto se guarda en lo designado. Con `Tipo` se guarda en su **tipología** y vale para todos sus elementos, también los que dibuje después. Es lo más cómodo.
- La clase propia de un elemento prevalece sobre la de su tipología. `Quitar` la borra.
- También puede escribirla en la ficha de `TIPOLOGIAS`. Las soluciones del catálogo constructivo la traen cuando declaran una sola clase.
- Se exporta como `FireRating` y llega al IFC en muros, forjados, pilares y puertas.

**Qué se exige entre zonas**

| Entre… | Muros y forjados | Puerta |
| --- | --- | --- |
| Dos viviendas | EI 60 | EI2 30-C5 |
| Una vivienda y las zonas comunes | Nada, dentro del mismo sector | — |
| Otro uso y el resto del edificio | EI 60 a 180, según uso, altura y si está bajo rasante | La mitad del tiempo del muro, C5 |
| Garaje de una vivienda, o de hasta 100 m² | EI 90 | EI2 45-C5 |
| Aparcamiento de más de 100 m² | EI 120 | Vestíbulo de independencia |
| Trasteros de más de 50, 100 o 500 m² | EI 90, 120 o 180 | EI2 45-C5, o vestíbulo desde 100 m² |
| Escalera que debe ser protegida | EI 120 | EI2 60-C5 |

En los forjados se pide además la R (`REI`). Un muro que separa varias zonas responde a la más exigente. Un establecimiento docente, administrativo o de residencial público de hasta 500 m² en un edificio de viviendas no tiene que ser sector aparte.

### 11. Fachadas, instalaciones y bomberos (DB-SI 2, 4 y 5): DATOSCTE

Parte de estas exigencias se lee del modelo. El resto no está en un plano de planta: se declara en `DATOSCTE`, una ficha con diez pestañas que se guarda con un solo Deshacer. Lo que deje sin declarar sale «PENDIENTE». En «De dónde salen estos datos» anote el certificado, la medición o el plano: aparece en el informe.

| Fila del panel | Se lee del modelo | Se declara |
| --- | --- | --- |
| Separación entre huecos de fachada | Distancia y ángulo entre huecos de sectores distintos, y franja entre huecos superpuestos | Clase EI 60 de la fachada, con `FUEGOARQ` |
| Reacción al fuego de las fachadas | Altura y superficie de cada tipo de fachada | Clase de la fachada y del aislamiento de la cámara ventilada; si el público llega al arranque |
| Instalaciones de protección | Superficie construida, ocupación y alturas de cada uso | Instalaciones previstas, hidrantes y potencia de las cocinas |
| Aproximación y espacio de maniobra | Altura de evacuación | Vial, espacio de maniobra y zona forestal |
| Accesibilidad por fachada | Huecos de cada planta en la fachada de la puerta del edificio | Nada |

**Separación entre huecos.** Solo cuenta entre sectores distintos, locales de riesgo especial alto y escaleras protegidas. Las viviendas y sus zonas comunes son un mismo sector, y entre ellas no se exige.

| Ángulo entre fachadas | 0° (enfrentadas) | 45° | 60° | 90° | 135° | 180° |
| --- | --- | --- | --- | --- | --- | --- |
| Distancia mínima (m) | 3,00 | 2,75 | 2,50 | 2,00 | 1,25 | 0,50 |

En vertical hace falta una franja de 1,00 m, que se reduce en lo que vuele el forjado.

**Reacción al fuego.** Escriba la euroclase completa, como `B-s3,d0`, en la tipología del muro (`TIPOLOGIAS`) o, para todo el edificio, en `DATOSCTE`. La de la tipología prevalece.

| Altura de la fachada | Fachada | Aislamiento en cámara ventilada |
| --- | --- | --- |
| Hasta 10 m | D-s3,d0 | D-s3,d0 |
| Más de 10 y hasta 18 m | C-s3,d0 | B-s3,d0 |
| Más de 18 y hasta 28 m | B-s3,d0 | B-s3,d0 |
| Más de 28 m | B-s3,d0 | A2-s3,d0 |

En fachadas de hasta 18 m con el arranque accesible al público, los primeros 3,50 m piden B-s3,d0.

**Instalaciones.** El panel aplica la tabla 1.1 del DB-SI 4 a cada uso y lista solo las que hacen falta, con el motivo. El uso de cada establecimiento sale de la clasificación DB SI de sus recintos, en su ficha. El aparcamiento de más de 100 m² se evalúa aparte. Si la exigencia depende de algo que el plugin no sabe, como la carga de fuego de una tienda, sale «REVISAR».

**Bomberos.** Solo se exige con más de 9 m de altura de evacuación descendente. Cada planta necesita en la fachada de acceso un hueco de 0,80 × 1,20 m como mínimo, con alféizar de hasta 1,20 m, y no más de 25 m entre ejes.

Por línea de órdenes, `-DATOSCTE` pregunta un apartado: `Radón`, `Fachadas`, `Instalaciones`, `Bomberos`, `Aparcamiento` o `Rayo`. `Sin_fijar` borra un número y `""` borra un texto.

### 12. Radón (DB-HS 6)

1. Elija la provincia y el municipio en `PROYECTOARQ`. La zona sale del apéndice B.
2. Declare la solución en `DATOSCTE`, pestaña Radón.

![Pestaña Radón de DATOSCTE.](figuras/v14929/datos_cte_radon.png)

| Zona | Qué hace falta |
| --- | --- |
| I | Una barrera, **o** una cámara de aire ventilada o un local no habitable ventilado bajo los habitables |
| II | Una barrera **y además** un espacio de contención ventilado o la despresurización del terreno |

- **Lámina:** vale sin cálculo con difusión menor que 10·10⁻¹² m²/s y 2 mm o más. El coeficiente está en la ficha del fabricante.
- **Barrera calculada:** para otros espesores, o para el hormigón. Se calcula la exhalación (apartado 3.1.2). Sin ventilación declarada se toman 0,1 renovaciones por hora y la altura libre del modelo.
- **Cámara con ventilación natural:** 10 cm² de aberturas por metro de perímetro.
- **Después de la obra**, la cámara y la despresurización se comprueban con mediciones.

**Si el municipio no está en la lista**, la fila queda «PENDIENTE» y propone los nombres parecidos: uno mal escrito no puede darse por exento. Cuando lo haya comprobado, márquelo en `DATOSCTE`. La confirmación vale solo para ese municipio.

En un edificio existente puede escribir el promedio anual medido: hasta 300 Bq/m³ no se exige nada; hasta 600, las soluciones de la zona I; por encima, las de la zona II.

### 13. Accesibilidad (DB-SUA 9)

- **Zonas comunes:** anchura de los pasillos (1,10 m en edificios de viviendas y 1,20 m en los demás), giro de Ø 1,50 m en portales y vestíbulos, paso libre de las puertas y Ø 1,20 m libre a cada lado.
- **Comunicación entre plantas:** hace falta un ascensor accesible si hay que salvar más de dos plantas, si hay más de 12 viviendas o más de 200 m² útiles de otros usos fuera de la planta de acceso, o si hay una vivienda accesible en otra planta. Sin ascensor en el modelo, la fila sale «INCUMPLE». Si lo resuelve con una rampa, justifíquelo aparte.
- **Viviendas accesibles:** giro en el vestíbulo, las estancias, la cocina y un baño, pasillos de 1,10 m y puertas. Solo en las que marque con `UNIDADUSO`.

**Qué se le pide al ascensor**

| Condición | Mínimo |
| --- | --- |
| Cabina con un embarque o dos enfrentados | 1,00 × 1,25 m; 1,10 × 1,40 m si hay viviendas accesibles o más de 1000 m² de otros usos |
| Cabina con dos embarques en ángulo | 1,40 × 1,40 m |
| Paso libre de la puerta | 0,80 m |
| Paradas | En el acceso y en todas las plantas con viviendas u otros usos, abriendo a una zona común |
| Ante la puerta, en cada planta | Giro de Ø 1,50 m libre |

La planta de acceso es la más baja con una puerta de las zonas comunes a la calle; el garaje no cuenta.

Un ascensor del modelo que salva el mismo desnivel que una escalera vale como alternativa en el DB-SUA 1: permite contrahuellas de hasta 0,185 m fuera de zonas de uso público, sin marcarlo en la ficha de la escalera.

Cuentan los muebles dibujados. No se comprueban pendientes, pavimentos, mecanismos ni tiradores. Un paso estrecho junto a una escalera sale «REVISAR»: decida usted si es zona de paso.

### 14. Habitabilidad (Decreto 10/2019 de Extremadura)

En viviendas de Badajoz y Cáceres se comprueban:

| Condición | Mínimo |
| --- | --- |
| Superficie útil de la vivienda | 25 m² |
| Altura libre | 2,50 m; 2,20 m en baños, vestíbulos y pasillos |
| Círculo libre junto a la puerta | Ø 1,20 m en estancias, cocina, dormitorios, acceso y al menos un baño |
| Iluminación y ventilación | Huecos de 1/10 y parte practicable de 1/20 de la superficie útil |
| Pasillos | 1,00 m; estrechamientos de 0,90 m en 0,50 m como mucho |

Las ventanas de tejado y de buhardilla cuentan para el recinto que tienen debajo, salvo si hay un forjado entre medias; los fijos de una carpintería iluminan pero no ventilan. El círculo evita el barrido de las puertas, las escaleras y los muebles. El panel dice a qué distancia de la puerta cabe: la cercanía que pide la norma la valora usted.

### 15. Suelos y vidrios (DB-SUA 1 y 2): CLASESSUA

`CLASESSUA` declara la clase de los vidrios y de los suelos.

1. Designe carpinterías, recintos o escaleras. Si pulsa Intro sin designar, haga clic dentro de los recintos; `Todos` toma los del dibujo.
2. Escriba la **clase del suelo**, de 0 a 3, o el resultado del ensayo, como `Rd 40`.
3. Escriba la **clase del vidrio** según la UNE-EN 12600, como `1(B)1`. Escriba `barrera` si una barandilla protege el vidrio.

Intro deja un dato como está y `Quitar` lo borra. Con `Tipo`, la clase del vidrio se guarda en la tipología de la carpintería; también puede escribirla en `TIPOLOGIAS`. Las dos clases se exportan en el `.arqbim` y se conservan en el IGZ, pero IngeTrazo 0.6.6 todavía no las escribe en el IFC.

**Qué suelo se exige.** Solo en hoteles, uso sanitario, docente, comercial, administrativo y pública concurrencia. En viviendas y sus zonas comunes no se exige.

| Zona | Suelo | Escaleras |
| --- | --- | --- |
| Interior seca | 1 | 2 |
| Interior húmeda: baños, aseos, cocinas, vestuarios y terrazas cubiertas | 2 | 3 |
| Exterior, piscinas y duchas | 3 | 3 |

Un recinto con puerta a la calle y suelo de clase 1 sale «REVISAR»: junto a la entrada hace falta clase 2, o un felpudo que seque el calzado.

**Qué vidrio se exige.** Se miran las ventanas con vidrio a menos de 0,90 m del suelo, las que están a 0,30 m o menos de una puerta y por debajo de 1,50 m, y las puertas con hoja de vidrio.

| Desnivel entre los dos lados | Clase X(Y)Z |
| --- | --- |
| Menos de 0,55 m | X de 1 a 3; Y, B o C |
| De 0,55 a 12 m | Y, B o C; Z, 1 o 2 |
| Más de 12 m | Y, B o C; Z, 1 |

Si la ventana da a una terraza que es recinto del modelo, el desnivel es el que hay entre los dos suelos.

### 16. Aparcamiento: plazas accesibles y recarga (DB-SUA 9 y DB-HE 6)

Declare en `DATOSCTE`, pestaña Aparcamiento, el número de plazas y lo previsto. Cuente también las exteriores: si no hay garaje dibujado ni plazas declaradas, las dos filas salen «NO APLICA».

| A qué sirve | Plazas accesibles | Recarga eléctrica |
| --- | --- | --- |
| Viviendas | Una por cada vivienda accesible marcada en `UNIDADUSO` | Conducción de cables en todas las plazas |
| Alojamientos | Una por alojamiento accesible | Con más de 10 plazas: conducción en el 20 % y una estación cada 40 plazas o fracción |
| Comercial, pública concurrencia o aparcamiento público | Una cada 33 plazas o fracción | Igual |
| Otros usos | Una cada 50 hasta 200 plazas, y una más cada 100 | Igual |

Además, hace falta una estación por cada 5 plazas accesibles, incluida en el total. En edificios de la Administración General del Estado, una cada 20 plazas. Si el edificio tiene viviendas y otros usos, diga a cuál sirve el aparcamiento.

### 17. Protección frente al rayo (DB-SUA 8)

1. Busque el emplazamiento en el **mapa de la figura 1.1** del DB-SUA 8 y lea Ng. No hay una lista por municipios.
2. Escríbalo en `DATOSCTE`, pestaña Rayo, con los coeficientes del edificio.

![Pestaña Rayo de DATOSCTE.](figuras/v14930/datos_cte_rayo.png)

La superficie de captura sale del modelo: cada planta, forjado y cubierta extiende su contorno tres veces su altura. El panel da la frecuencia esperada (Ne), el riesgo admisible (Na) y el nivel de la instalación. Con varios usos en el edificio se toma el más desfavorable.

Si el nivel es 4, la instalación no es obligatoria. Con más de 43 m de altura, o con sustancias peligrosas, siempre hace falta una de nivel 1.

### 18. Aguas residuales (DB-HS 5)

1. Amueble los baños y las cocinas con `BLOQUE`, pieza a pieza o con su opción `Recinto`. Cuentan inodoros, lavabos, bidés, duchas, bañeras, fregaderos, lavaderos, lavavajillas y lavadoras.
2. Coloque las bajantes con `BAJANTEARQ`.
3. Complete `DATOSCTE`, pestaña Saneamiento.

![Pestaña Saneamiento de DATOSCTE.](figuras/v14931/datos_cte_saneamiento.png)

El panel lleva cada cuarto a la bajante más cercana de su planta y da cuatro filas:

| Fila | Qué comprueba |
| --- | --- |
| Desagües de los aparatos | Unidades de desagüe y ramal de cada cuarto. Distancia a la bajante: 4,00 m para lavabo, bidé, fregadero y lavadero; 1,00 m para el inodoro |
| Bajantes | Diámetro de cada una según sus unidades, sus plantas y los ramales que recibe |
| Ventilación | Primaria, secundaria o terciaria según las plantas y los ramales; columna necesaria y salida sobre la cubierta |
| Colector general | Pendiente y diámetro. Si la red es mixta, suma las cubiertas con pluviales. Bombas, si parte de la red queda bajo la acometida |

**Cómo leer las distancias.** Se miden en línea recta desde el centro del aparato. Sale «CUMPLE» solo si también cabría un recorrido en escuadra; si está entre los dos, «REVISAR»: mídalo sobre su trazado.

**Con bote sifónico** la fila queda en «REVISAR», porque el bote no está en el modelo: sitúelo a 2,00 m o menos de la bajante y a 2,50 m o menos de cada aparato.

**Uso privado y público.** Las viviendas de `UNIDADUSO` llevan las unidades de uso privado. Los demás recintos, y los que no tengan unidad asignada en un edificio de varias viviendas, las de uso público.

Un baño o una cocina sin aparatos dibujados deja las filas en «PENDIENTE»: no se da por bueno lo que no se ha contado.

### 19. Iluminación (DB-HE 3): ILUMINACIONARQ

Se exige a todo lo que no es el interior de una vivienda: zonas comunes, garajes, locales y edificios de otros usos.

1. Escriba `ILUMINACIONARQ` y designe los rótulos de los recintos. También puede pulsar Intro y hacer clic dentro de cada uno, o escribir `Todos`.
2. Rellene la ficha.

![Ficha de iluminación con cuatro recintos.](figuras/v14932/iluminacion.png)

| Dato | Qué escribir |
| --- | --- |
| Uso | El de la tabla 3.1 del DB-HE 3. Es la misma etiqueta HE 3 de la ficha del recinto |
| Potencia | Lámparas y equipos auxiliares: `300`, en vatios por recinto, o `6/m2`, por superficie |
| Iluminancia | La media mantenida de su cálculo luminotécnico, en lux |
| Control | Cómo se enciende: manual con horario, con presencia o con pulsador |
| Luz natural | Si hay regulación automática, o si ha comprobado que no se exige |

Con varios recintos, lo que no es igual en todos aparece como «(varios)». Si no lo toca, cada uno conserva su valor. `-ILUMINACIONARQ` pregunta lo mismo por línea.

El panel da tres filas:

| Fila | Qué comprueba |
| --- | --- |
| Eficiencia (VEEI) | Potencia × 100 / (superficie útil × lux), con el límite de cada uso. Por encima de 600 lux, 2,5 |
| Potencia instalada | Máximo por m² sumando los recintos: 5 en aparcamientos, 10 en lo demás y 25 con más de 600 lux |
| Control y luz natural | Manual y horario centralizado. En zonas de uso esporádico, presencia o pulsador en lugar del horario |

**Luz natural.** El panel mide las ventanas y la fachada de cada recinto. Si son lo bastante grandes, sale «REVISAR» y le dice a partir de qué transmisión luminosa del vidrio se exige. Compruebe también el obstáculo de enfrente y declare el resultado en la ficha.

### 20. Agua caliente con energía renovable (DB-HE 4)

1. Asigne las viviendas con `UNIDADUSO` y ponga el uso «Dormitorio» a sus dormitorios: de ellos sale la demanda.
2. Indique provincia y altitud en `PROYECTOARQ`.
3. Complete `DATOSCTE`, pestaña Agua caliente.

![Pestaña Agua caliente de DATOSCTE.](figuras/v14932/datos_cte_agua_caliente.png)

| Demanda | Contribución renovable mínima |
| --- | --- |
| Hasta 100 l/d | No se exige |
| Menos de 5000 l/d | 60 % |
| 5000 l/d o más | 70 % |

La demanda es de 28 litros por persona y día, con las personas que fija la norma según los dormitorios. Si el edificio tiene otro uso, elíjalo en la lista y escriba sus personas. Las pérdidas las calcula usted.

Cada sistema suma la parte de la demanda que cubre:

- **Bomba de calor:** solo cuenta 1 − 1/SCOPdhw de lo que cubre. Con 3,5 y todo el consumo, 71,4 %. Por debajo de 2,5 (eléctrica) o 1,15 (por calor) no cuenta nada.
- **Solar térmica y fotovoltaica conectada al agua caliente:** todo lo que cubren.
- **Biomasa o red de distrito:** lo que cubren por su parte renovable de energía primaria.

El detalle de la fila da la demanda de energía de cada mes, con el agua fría de su provincia corregida por la altitud.

### 21. Generación eléctrica renovable (DB-HE 5)

Se exige con más de 1000 m² construidos, contando el garaje. La superficie sale del modelo. Declare en `DATOSCTE`, pestaña Fotovoltaica, la potencia prevista y los m² de cubierta no transitable.

La potencia mínima es la menor de estas dos:

- Superficie construida × 0,005 kW/m² en viviendas, o × 0,010 en otros usos.
- 0,1 × (la mitad de la cubierta no transitable − lo que ocupen los captadores solares térmicos).

Con viviendas y otros usos en el mismo edificio, el panel calcula los dos extremos. Si el resultado depende del reparto, sale «REVISAR».

### 22. Protección frente al ruido (DB-HR, opción simplificada)

El panel comprueba la protección frente al ruido por la opción simplificada del DB-HR (apartado 3.1.2) y calcula lo que pide el tiempo de reverberación (apartado 3.2). Usa las tablas del documento y los datos acústicos que usted declara en cada tipología. El plugin no calcula ningún aislamiento: lo toma de lo declarado, normalmente del Catálogo de Elementos Constructivos, de un ensayo o del fabricante.

**Qué hay que declarar.**

- **En `DATOSCTE`, pestaña Ruido:** el índice de ruido día, Ld, del mapa de ruido o de la administración (en una esquina, el mayor) y si el ruido dominante es de aeronaves. Si no hay datos oficiales en un área residencial, elija «Sin datos oficiales»: se aplican 60 dBA.
- **En `TIPOLOGIAS`**, marque «Declarar datos acústicos (DB-HR)» en cada tipología:
  - en muros: el sistema acústico (fábrica con apoyo directo, fábrica con bandas elásticas o entramado autoportante), la masa y el RA del elemento base, la mejora ΔRA del trasdosado y si se aplica por una sola cara, el RA,tr de la parte ciega de fachada y, en fachadas y medianerías, si son de una hoja (1H) o de dos (2H);
  - en puertas, el RA; en ventanas, el RA,tr del conjunto de ventana, caja de persiana y aireador;
  - en forjados: la masa y el RA sin suelo flotante ni techo, las mejoras ΔLw y ΔRA del suelo flotante y ΔRA del techo suspendido, si el entrevigado es de poliestireno expandido y, en cubiertas planas y suelos sobre el exterior, el RA,tr;
  - en cubiertas inclinadas, el RA,tr de la cubierta y el de sus ventanas de tejado.

  Anote de dónde salen en «De dónde salen los datos acústicos». Lo declarado prevalece sobre el catálogo. Si no declara la masa de un muro, se calcula con las capas; con trasdosado hay que declararla, porque la del elemento base no incluye el trasdosado. La de un forjado siempre se declara.
- **En `UNIDADUSO`:** a qué vivienda, zona común u otro uso pertenece cada recinto.
- **En la ficha del recinto:** la clase del DB-HR (protegido, habitable, de actividad, de instalaciones, garaje…), si no es una vivienda. En una vivienda se deduce del uso (dormitorio, salón, cocina, garaje…) y el panel lo dice. Un recinto exterior llamado «Patio» rebaja 10 dBA el Ld de las fachadas que dan a él.

**Qué comprueba.**

| Fila | Qué mira | Tabla |
| --- | --- | --- |
| Tabiquería | Particiones dentro de una misma unidad de uso: masa y RA según su sistema | 3.1 |
| Separaciones verticales | Muros entre unidades de uso distintas: elemento base y trasdosado según la tabiquería del edificio (4 dBA más si el trasdosado va por una cara) | 3.2 |
| Separaciones horizontales | Forjados entre unidades de uso distintas: masa y RA, suelo flotante y techo según la tabiquería; ruido de impactos si debajo hay un recinto protegido | 3.3 |
| Puertas entre unidades de uso | RA ≥ 30 dBA desde un recinto protegido; ≥ 20 dBA desde uno habitable en vivienda u hospital | 3.1.2.3.4, 4 |
| Medianerías | RA ≥ 45 dBA de toda la medianera | 3.1.2.4 |
| Fachadas | Por cada recinto protegido con fachada: exigencia según el Ld y el uso, porcentaje de huecos de su fachada vista desde dentro (con las esquinas) y RA,tr de la parte ciega y de los huecos | 2.1 y 3.4 |
| Cubiertas y suelos al exterior | Cubiertas planas e inclinadas sobre recintos protegidos, con sus ventanas de tejado, y forjados sin recinto dibujado debajo | 2.1 y 3.4 |
| Tiempo de reverberación | Aulas, salas de conferencias, restaurantes y comedores; zonas comunes de residencial público, docente y hospitalario junto a recintos protegidos | 2.2 y 3.2 |

Los encuentros con recintos de instalaciones, de actividad o garajes se comprueban con los valores entre paréntesis de las tablas 3.2 y 3.3; los marcados con la nota (7) solo valen para garajes. El ruido de impactos de un recinto de actividad o instalaciones se exige si está encima de un recinto protegido o habitable.

Si una solución vale solo con una condición de las notas de la tabla 3.2 que el modelo no permite verificar, como unas bandas elásticas o el tipo de fachada a la que acomete, sale «REVISAR» con el texto de la nota. Las notas sobre los forjados (masa, suelo flotante, techo suspendido) se verifican con los datos de sus tipologías, si los declaró. Si no declara el entrevigado, se supone de poliestireno, que pide 4 dB más de ΔLw.

El tiempo de reverberación sale «REVISAR» con lo que hay que poner: el coeficiente de absorción del techo de cada aula, restaurante o comedor (expresiones 3.27 a 3.29) y la absorción de cada zona común (0,2 m² por m³). El plugin no conoce los acabados; el técnico confirma el material.

**Qué no comprueba.** Las zonas tranquilas que no son patios, las salas de conferencias (piden el método general), el ruido y las vibraciones de las instalaciones y los casos fuera de la opción simplificada. Para ellos use la Herramienta oficial de cálculo del DB-HR del Ministerio. Los usos que el DB-HR no regula, como el comercial, salen «NO APLICA».

### 23. Otras comprobaciones del panel

- **Escaleras** (DB-SUA 1, 4): véase el capítulo «Escaleras».
- **Barandillas** (DB-SUA 1, 3.2.1): solo la altura.
- **Pluviales** (DB-HS 5): canalones, bajantes y sumideros de cubierta. Una cubierta sin red de pluviales queda en «PENDIENTE».

**Con qué edición del CTE se ha comprobado.** El informe lo dice al final. Esta versión usa los documentos vigentes el 16-12-2026:

| Documento | Articulado | Comentarios |
| --- | --- | --- |
| DB-HE | 14-06-2022 | 22-12-2023 |
| DB-HS | 14-06-2022 | 12-02-2025 |
| DB-SUA | 14-06-2022 | 15-07-2024 |
| DB-SI | 04-03-2025 | 04-03-2025 |
| DB-HR | 20-12-2019 | 20-12-2019 |

Hay una modificación del CTE en tramitación que aún no se ha aprobado. Compruebe cuál rige su proyecto en la fecha de la licencia.

Fuentes de consulta: [Código Técnico de la Edificación](https://www.codigotecnico.org/) · [Base de precios de la Junta de Extremadura](https://www.juntaex.es/w/base-precios-construccion-2026) · [Catálogo de elementos constructivos del IVE](https://cec.f-ive.es/catalogue).

## Exportar el modelo: IFC e IngeTrazo

`EXPORTARBIM` escribe el modelo del edificio. Usted elige qué ficheros quiere:

| Opción | Para qué |
| --- | --- |
| **Modelo para IngeTrazo (.arqbim)** | Seguir trabajando en 3D en IngeTrazo, con ida y vuelta de cambios |
| **IFC4 (.ifc)** | Entregar el modelo o abrirlo en otro programa BIM |
| **Los dos ficheros** | Ambas cosas, con los mismos elementos e identificadores |

![Ficha de EXPORTARBIM.](figuras/v14934/exportar.png)

1. Active el modo **2D+BIM** (o el que incluye normativa) y reinicie si acaba de cambiarlo.
2. Ejecute `ARQVALIDAR` y resuelva las incidencias.
3. Ejecute `EXPORTARBIM`, elija los ficheros y dónde guardarlos. La elección se recuerda para la próxima vez.
4. Si la orden ofrece continuar dejando fuera elementos con problemas, lea la lista: el modelo no estará completo.

Por línea: `EXPORTARBIM ifc casa.ifc`, `EXPORTARBIM arqbim casa` o `EXPORTARBIM ambos casa`. `-EXPORTARBIM` pregunta lo mismo sin abrir la ficha.

**Intercambio energético experimental.** En el perfil que incluye normativa,
la ficha ofrece «Límites de espacio y datos térmicos IFC», desmarcada por defecto.
Por texto: `EXPORTARBIM ifc energia=si casa.ifc`; `-EXPORTARBIM` también lo pregunta.
Exige metros explícitos y todas las familias. Los límites salen del modelo de
HEGLOBAL, con sus caras interiores, U, fuentes y ausencias; las medianeras
conservan su criterio adiabático. Una frontera virtual no es un cerramiento
construido. Si no puede conservar el cierre o las áreas, se rechaza la salida
sin reemplazar el IFC anterior. Las caras inclinadas y la carpintería curva
todavía no resueltas en este intercambio se avisan. La opción es para ensayos:
su aceptación en programas de certificación requiere la prueba del propietario
descrita en `docs/ESTUDIO_exportacion_certificacion_energetica.md`.

**Exportar solo algunas familias, para revisiones parciales.** En la ficha, «Familias que se exportan» deja elegir: muros y revestimientos; pilares y vigas; puertas, ventanas y protecciones; forjados, suelos y techos; cubiertas, petos y pavimentos de cubierta; escaleras, rampas y barandillas; recintos; instalaciones; mobiliario; y plantas 2D de referencia. Por línea, `EXPORTARBIM ambos familias=muros,carpinteria revision` (o `todas`); `-EXPORTARBIM` las pregunta.

- Lo que depende de algo que no se exporta tampoco se exporta, con aviso: una ventana sin su muro, por ejemplo.
- El peto, la pavimentación sobre plots y la estructura de la cubierta van con las cubiertas aunque sean muros o vigas.
- **Use otro nombre de fichero.** Si reimporta en IngeTrazo una exportación parcial con el nombre del modelo completo, se retiraría lo que falta. La ficha lo recuerda.

### Qué lleva el IFC

![Edificio de ejemplo, dibujado a partir del IFC que escribe el plugin.](figuras/v14934/ifc_edificio.png)

- **Estructura:** proyecto, parcela, edificio y plantas con su cota. Cada elemento está en su planta y los recintos también.
- **Muros:** su eje, su cuerpo entero y los huecos restados aparte. También las uniones entre ellos.
- **Capas:** el material y el espesor de cada capa, situadas desde la cara exterior. Un muro sin tipo lleva una sola capa.
- **Tipos:** uno por cada muro, puerta, ventana, pilar o forjado distinto.
- **Nombres:** un muro se llama como su tipo («Fachada ladrillo visto 26 cm») o, sin tipo, por su clase y espesor («Partición de 0,10 m»). Una carpintería, por su marca y su hueco («P1 · 0,80 × 2,10»); la marca la pone `MEMORIACARP`. Un recinto, por su número y su nombre («1 · Salón»). Si usted escribe un nombre en la ficha, se respeta.
- **Contraventanas y persianas:** como `IfcShadingDevice`, con su carpintería anotada.
- **Puertas y ventanas:** unidas a su hueco y a su muro, con su mano de apertura y sus piezas por material.
- **Mobiliario y sanitarios:** con su clase IFC, no como objetos genéricos.
- **Propiedades y cantidades:** las normalizadas en sus conjuntos oficiales; las del plugin, en conjuntos `ARQ_`.
- **Identificadores:** los mismos en cada exportación y en las mediciones BC3.
- **Norte, rejillas, fases de reforma y particiones virtuales.**

Si el dibujo está en coordenadas UTM, la parcela lleva el desplazamiento y el edificio conserva su posición real.

Si un muro tiene capas, pero no se sabe cuál es su cara exterior, la orden lo avisa: use `CARAEXTERIOR`.

### De IngeCAD a IngeTrazo

1. Exporte el `.arqbim`.
2. En IngeTrazo, use *Importar arquitectura IngeCAD (.arqbim)…*.
3. Revise plantas, geometría y materiales, y guarde el IGZ.

**Capas por planta.** En IngeTrazo, cada familia tiene su carpeta en el panel de capas (`ARQ-MUROS`, `ARQ-PILARES`, `ARQ-CUBIERTAS`…) y, dentro, **una capa por planta**: «ARQ-MUROS · Planta baja», «ARQ-MUROS · Planta primera». Apague las capas de una planta para ver las demás, o deje encendida solo una. Cada capa conserva el color de su familia.

**Plantas 2D de referencia.** La carpeta `ARQ-PLANTAS` trae la planta de cada nivel tal como está dibujada en IngeCAD, a su cota (1 mm por encima, para no confundirse con el suelo), en una capa por planta:

- Lleva las líneas, polilíneas, arcos, círculos, elipses y curvas del nivel: las de sus capas (`@código`) y las de los elementos y sus líneas derivadas, como las caras de los muros. No lleva textos, cotas, sombreados, imágenes, ejes de muro ni capas apagadas o inutilizadas.
- Es solo referencia: no se exporta al IFC ni cuenta en las mediciones.
- Al reimportar se actualiza como el resto del modelo.

Para entregar un IFC use el del plugin. El que exporta IngeTrazo recoge lo que haya añadido allí, pero pierde datos: lea «Limitaciones conocidas».

### Actualizar el modelo después de cambiar la planta

Vuelva a exportar **con el mismo nombre** e importe **en el mismo documento** de IngeTrazo. Se actualiza, se añade y se retira lo necesario, en un solo `Deshacer`. Lo que haya hecho en IngeTrazo se trata así:

| Si en IngeTrazo ha… | Al reimportar |
| --- | --- |
| cambiado el color o la textura de un material | Se conserva su aspecto, también en las piezas nuevas |
| agrupado elementos | Se actualizan dentro del grupo, sin duplicarse |
| movido ese grupo | No se importa, y se dice qué elemento lo impide. Devuélvalo a su sitio o desagrúpelo |
| movido o editado un muro u otro elemento | **Vuelve a su posición de IngeCAD**, y un aviso dice cuáles han vuelto |
| movido el modelo entero | Se respeta |
| movido un límite virtual | Vuelve a la posición del archivo, con aviso |
| propuesto cambios sin exportarlos | Se descartan, con aviso |

`Deshacer` recupera lo anterior en todos los casos. Reimportar el mismo archivo, sin cambios, no descarta nada.

**El edificio se modifica en IngeCAD.** Si mueve un muro en IngeTrazo, la planta no se entera. *Comparar cantidades de Arquitectura…* señala los elementos movidos o editados.

### Proponer cambios desde IngeTrazo

En el panel *Propiedades de Arquitectura* puede cambiar tipos, medidas y materiales de muros y carpinterías. Los cambios que afectan a encuentros o recintos quedan pendientes, con la geometría anterior.

1. Use *Exportar cambios a IngeCAD…*, que crea un fichero `.arqcambios`. Si hay elementos movidos a mano, no exporta: ese fichero no puede transportar un movimiento.
2. En IngeCAD, ejecute `SINCRONIZARARQ`. En cada conflicto se conserva por defecto lo dibujado.
3. Vuelva a exportar y a importar, para que los dos modelos queden iguales.

**Límites virtuales.** Puede mover en IngeTrazo la línea que separa dos recintos: sus superficies y volúmenes se recalculan. Ese cambio tampoco vuelve a IngeCAD.

### Ejecutar una orden desde la ayuda

Busque la orden en `AYUDAARQ`, selecciónela y pulse **Ejecutar la orden elegida**, o haga doble clic sobre ella. La ayuda se cierra antes de arrancar la herramienta. Solo permite ejecutar órdenes del perfil activo; una orden BIM o normativa no se ofrece en 2D y, si se solicita por texto, se explica el perfil que necesita.

![Botón Ejecutar en la ayuda](figuras/v14966/ayuda_ejecutar.png)

*La búsqueda y los esquemas se conservan; el botón lanza la orden elegida una vez cerrada la ayuda.*

Por texto, sin abrir la ventana de ayuda:

```text
-AYUDAARQ ejecutar COTACADENA
```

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
| `-ASCENSORARQ` |  | Línea | Línea | Línea |
| `-AYUDAARQ` |  | Línea | Línea | Línea |
| `-BAJANTEARQ` |  | Línea | Línea | Línea |
| `-BALCON` |  | Línea | Línea | Línea |
| `-BIBLIOTECAHE` |  | — | — | Línea |
| `-BLOQUE` |  | Línea | Línea | Línea |
| `-BUHARDILLA` |  | Línea | Línea | Línea |
| `-CARPINTERIA` |  | Línea | Línea | Línea |
| `-COPIARPLANTA` |  | Línea | Línea | Línea |
| `-COTACADENA` |  | Línea | Línea | Línea |
| `-COTAPENDIENTE` |  | Línea | Línea | Línea |
| `-CUBCSV` |  | Línea | Línea | Línea |
| `-CUBEDIT` |  | Línea | Línea | Línea |
| `-CUBIERTAARQ` |  | Línea | Línea | Línea |
| `-CUMPLIMIENTOCTE` |  | — | — | Línea |
| `-CURVAS3D` |  | Línea | Línea | Línea |
| `-DATOSCTE` |  | — | — | Línea |
| `-EDITARARQ` |  | Línea | Línea | Línea |
| `-EDITAREJE` |  | Línea | Línea | Línea |
| `-EJES` |  | Línea | Línea | Línea |
| `-ESCALERAARQ` |  | Línea | Línea | Línea |
| `-ESTRUCTURACUBIERTA` |  | — | Línea | Línea |
| `-ESTRUCTURAVERIFICAR` |  | — | — | Línea |
| `-EXPEDIENTEARQ` |  | — | — | Línea |
| `-EXPORTARBIM` |  | — | Línea | Línea |
| `-FICHAARQ` |  | Línea | Línea | Línea |
| `-FICHAENERGIA` |  | — | — | Línea |
| `-FORJADO` |  | Línea | Línea | Línea |
| `-HEGLOBAL` |  | — | — | Línea |
| `-HUECOARQ` |  | Línea | Línea | Línea |
| `-ILUMINACIONARQ` |  | — | — | Línea |
| `-LINEASAMURO` |  | Línea | Línea | Línea |
| `-MEDICIONESARQ` |  | — | Línea | Línea |
| `-MEMORIACARP` |  | Línea | Línea | Línea |
| `-MURO` |  | Línea | Línea | Línea |
| `-NIVELASIGNAR` |  | Línea | Línea | Línea |
| `-NIVELES` |  | Línea | Línea | Línea |
| `-OBSTACULOARQ` |  | Línea | Línea | Línea |
| `-PARAMETROSARQ` |  | Línea | Línea | Línea |
| `-PERSPECTIVAARQ` |  | Línea | Línea | Línea |
| `-PILAR` |  | Línea | Línea | Línea |
| `-PILARESENEJES` |  | Línea | Línea | Línea |
| `-PLUVIALCUBIERTA` |  | Línea | Línea | Línea |
| `-PRESELECCIONHE` |  | — | — | Línea |
| `-PROPIEDADESARQ` |  | Línea | Línea | Línea |
| `-PROYECCIONESARQ` |  | Línea | Línea | Línea |
| `-PROYECTOARQ` |  | — | — | Línea |
| `-PUERTAARQ` |  | Línea | Línea | Línea |
| `-RAMPAARQ` |  | Línea | Línea | Línea |
| `-RECINTO` |  | Línea | Línea | Línea |
| `-REJILLA` |  | Línea | Línea | Línea |
| `-SECCIONARQ` |  | Línea | Línea | Línea |
| `-SELECCIONARQ` |  | Línea | Línea | Línea |
| `-SINCRONIZARARQ` |  | — | Línea | Línea |
| `-TIPOLOGIAS` |  | Línea | Línea | Línea |
| `-TIPOSMURO` |  | Línea | Línea | Línea |
| `-USOSARQ` |  | — | — | Línea |
| `-VENTANAARQ` |  | Línea | Línea | Línea |
| `-VENTANATEJADO` |  | Línea | Línea | Línea |
| `-VERTICES` |  | Línea | Línea | Línea |
| `-VERTPOLY` |  | Línea | Línea | Línea |
| `-VISTASARQ` |  | Línea | Línea | Línea |
| `ACTUALIZAEJES` |  | Menú | Menú | Menú |
| `ALZADOARQ` | AZ | Menú | Menú | Menú |
| `ALZADOSRECINTO` |  | Menú | Menú | Menú |
| `ARMARIOBIM` |  | Menú + barra | Menú + barra | Menú + barra |
| `ARQDIAG` |  | Menú | Menú | Menú |
| `ARQIMPORTAPLANTAGEN` |  | — | Menú | Menú |
| `ARQVALIDAR` | AV | Menú + barra | Menú + barra | Menú + barra |
| `ASCENSORARQ` |  | Menú | Menú | Menú |
| `AYUDAARQ` |  | Menú | Menú | Menú |
| `BAJANTEARQ` |  | Menú | Menú | Menú |
| `BALCON` | BL | Menú | Menú | Menú |
| `BIBLIOTECAHE` |  | — | — | Menú |
| `BLOQUE` |  | Menú | Menú | Menú |
| `BORDEFORJADO` |  | Menú | Menú | Menú |
| `BORRARREJILLA` |  | Menú | Menú | Menú |
| `BORRATRAMO` |  | Menú | Menú | Menú |
| `BUHARDILLA` | BH | Menú | Menú | Menú |
| `CAPASARQ` |  | Menú | Menú | Menú |
| `CAPASAUTO` |  | Menú | Menú | Menú |
| `CARAEXTERIOR` |  | — | — | Menú |
| `CARPINTERIA` | CA | Menú + barra | Menú + barra | Menú + barra |
| `CATALOGOEC` |  | — | — | Menú |
| `CAZOLETA` |  | Menú | Menú | Menú |
| `CLASESSUA` |  | — | — | Menú |
| `COPIARPLANTA` | CN | Menú + barra | Menú + barra | Menú + barra |
| `COTACADENA` |  | Menú | Menú | Menú |
| `COTAEXTERIOR` | CX | Menú + barra | Menú + barra | Menú + barra |
| `COTAMUROS` | CT | Menú + barra | Menú + barra | Menú + barra |
| `COTAPENDIENTE` |  | Menú | Menú | Menú |
| `COTASVISTA` | CV | Menú | Menú | Menú |
| `COTAVECINO` | VC | Menú | Menú | Menú |
| `CREARSIMILARARQ` |  | Menú + barra | Menú + barra | Menú + barra |
| `CUBCSV` |  | Menú | Menú | Menú |
| `CUBEDIT` |  | Menú | Menú | Menú |
| `CUBIERTAARQ` | CU | Menú + barra | Menú + barra | Menú + barra |
| `CUMPLIMIENTOCTE` |  | — | — | Menú |
| `CURVAMURO` | CM | Menú | Menú | Menú |
| `CURVAS3D` |  | Menú | Menú | Menú |
| `DATOSCTE` |  | — | — | Menú |
| `DEFENSA` |  | Menú | Menú | Menú |
| `DIAGNOSTICOARQ` |  | Menú | Menú | Menú |
| `DIVIDEMURO` | DM | Menú | Menú | Menú |
| `EDITARARQ` | EA | Menú | Menú | Menú |
| `EDITARCOTA` |  | Menú | Menú | Menú |
| `EDITAREJE` |  | Menú | Menú | Menú |
| `EJES` |  | Menú | Menú | Menú |
| `ESCALERAARQ` |  | Menú | Menú | Menú |
| `ESQUINAMURO` |  | Menú | Menú | Menú |
| `ESTIRAMURO` | EM | Menú + barra | Menú + barra | Menú + barra |
| `ESTRUCTURACUBIERTA` |  | — | Menú | Menú |
| `ESTRUCTURAVERIFICAR` |  | — | — | Menú |
| `ETIQUETAARQ` | ET | Menú + barra | Menú + barra | Menú + barra |
| `EXPEDIENTEARQ` |  | — | — | Menú |
| `EXPORTARBIM` | EB | — | Menú + barra | Menú + barra |
| `FASEARQ` |  | Menú | Menú | Menú |
| `FICHAARQ` | FA | Menú | Menú | Menú |
| `FICHAENERGIA` |  | — | — | Menú |
| `FORJADO` | FO | Menú + barra | Menú + barra | Menú + barra |
| `FORMATO` | FP | Menú | Menú | Menú |
| `FUEGOARQ` |  | — | — | Menú |
| `GUIA` |  | Menú | Menú | Menú |
| `GUIAS` |  | Menú | Menú | Menú |
| `HEGLOBAL` |  | — | — | Menú |
| `HUECOARQ` | HU | Línea | Línea | Línea |
| `HUECOFORJADO` |  | Menú | Menú | Menú |
| `ILUMINACIONARQ` |  | — | — | Menú |
| `ISOMETRIAARQ` |  | Menú | Menú | Menú |
| `LEYENDAARQ` | LY | Menú + barra | Menú + barra | Menú + barra |
| `LINEASAMURO` | LM | Menú + barra | Menú + barra | Menú + barra |
| `MEDICIONESARQ` |  | — | Menú | Menú |
| `MEMORIACARP` |  | Menú | Menú | Menú |
| `MOVERCARP` |  | Menú | Menú | Menú |
| `MURO` | MU | Menú + barra | Menú + barra | Menú + barra |
| `MUROCURVO` | MC | Menú + barra | Menú + barra | Menú + barra |
| `MUROPARALELO` | MP | Menú + barra | Menú + barra | Menú + barra |
| `NIVELASIGNAR` |  | Menú | Menú | Menú |
| `NIVELES` | NI | Menú | Menú | Menú |
| `OBSTACULOARQ` | OB | Menú | Menú | Menú |
| `PARAMETROSARQ` |  | Menú | Menú | Menú |
| `PARTEMURO` | PM | Menú | Menú | Menú |
| `PARTICIONVIRTUAL` | PV | Menú | Menú | Menú |
| `PERSPECTIVAARQ` |  | Menú | Menú | Menú |
| `PILAR` | PI | Menú + barra | Menú + barra | Menú + barra |
| `PILARESENEJES` |  | Menú | Menú | Menú |
| `PIVOTAMURO` |  | Menú | Menú | Menú |
| `PLUVIALCUBIERTA` |  | Menú | Menú | Menú |
| `PRESELECCIONHE` |  | — | — | Menú |
| `PROPIEDADESARQ` |  | Menú + barra | Menú + barra | Menú + barra |
| `PROYECCIONESARQ` |  | Menú | Menú | Menú |
| `PROYECTOARQ` |  | — | — | Menú |
| `PUERTAARQ` | PT | Línea | Línea | Línea |
| `PUNTOESCALERA` |  | Menú | Menú | Menú |
| `RAMPAARQ` |  | Menú | Menú | Menú |
| `RECINTO` | RC | Menú + barra | Menú + barra | Menú + barra |
| `REJILLA` |  | Línea | Línea | Línea |
| `SECCIONARQ` | SX | Menú | Menú | Menú |
| `SELECCIONARQ` |  | Menú | Menú | Menú |
| `SINCRONIZARARQ` |  | — | Menú | Menú |
| `SOLAR` | SL | Menú | Menú | Menú |
| `SUPERFICIES` | SU | Menú + barra | Menú + barra | Menú + barra |
| `TIPOLOGIAS` |  | Menú | Menú | Menú |
| `TIPOSMURO` | TM | Menú | Menú | Menú |
| `UNIDADUSO` |  | — | — | Menú |
| `UNIONESARQ` | UA | Menú + barra | Menú + barra | Menú + barra |
| `UNIRMURO` |  | Menú | Menú | Menú |
| `USOSARQ` |  | — | — | Menú |
| `VENTANAARQ` |  | Línea | Línea | Línea |
| `VENTANATEJADO` | VJ | Menú | Menú | Menú |
| `VENTILACIONARQ` |  | — | — | Menú |
| `VERTICES` |  | Línea | Línea | Línea |
| `VERTPOLY` |  | Menú | Menú | Menú |
| `VISTAFASESARQ` |  | Menú | Menú | Menú |
| `VISTASARQ` |  | Menú | Menú | Menú |

**Catálogo actual:** 138 entradas (127 físicas y 11 ayudas solo 2D).

**Parámetros iniciales de dibujo (m):** puerta 0,90 × 2,10; ventana 1,20 × 1,20, antepecho 0,90. LINEASAMURO conserva sus valores iniciales propios de conversión.

**Variantes textuales disponibles (perfil Térmico):** `-ALZADOARQ`, `-ALZADOSRECINTO`, `-ARMARIOBIM`, `-ARQDIAG`, `-ARQIMPORTAPLANTAGEN`, `-ASCENSORARQ`, `-AYUDAARQ`, `-BAJANTEARQ`, `-BALCON`, `-BIBLIOTECAHE`, `-BLOQUE`, `-BUHARDILLA`, `-CARPINTERIA`, `-COPIARPLANTA`, `-COTACADENA`, `-COTAPENDIENTE`, `-CUBCSV`, `-CUBEDIT`, `-CUBIERTAARQ`, `-CUMPLIMIENTOCTE`, `-CURVAS3D`, `-DATOSCTE`, `-EDITARARQ`, `-EDITAREJE`, `-EJES`, `-ESCALERAARQ`, `-ESTRUCTURACUBIERTA`, `-ESTRUCTURAVERIFICAR`, `-EXPEDIENTEARQ`, `-EXPORTARBIM`, `-FICHAARQ`, `-FICHAENERGIA`, `-FORJADO`, `-HEGLOBAL`, `-HUECOARQ`, `-ILUMINACIONARQ`, `-LINEASAMURO`, `-MEDICIONESARQ`, `-MEMORIACARP`, `-MURO`, `-NIVELASIGNAR`, `-NIVELES`, `-OBSTACULOARQ`, `-PARAMETROSARQ`, `-PERSPECTIVAARQ`, `-PILAR`, `-PILARESENEJES`, `-PLUVIALCUBIERTA`, `-PRESELECCIONHE`, `-PROPIEDADESARQ`, `-PROYECCIONESARQ`, `-PROYECTOARQ`, `-PUERTAARQ`, `-RAMPAARQ`, `-RECINTO`, `-REJILLA`, `-SECCIONARQ`, `-SELECCIONARQ`, `-SINCRONIZARARQ`, `-TIPOLOGIAS`, `-TIPOSMURO`, `-USOSARQ`, `-VENTANAARQ`, `-VENTANATEJADO`, `-VERTICES`, `-VERTPOLY`, `-VISTASARQ`.

<!-- FIN_INVENTARIO_ORDENES -->

## Novedades de esta versión

- **v1.49.74-dev:** adaptación y pruebas con IngeCAD 0.8.3 e IngeTrazo 0.6.6,
  con y sin motor nativo. Comprobación de los datos BIM al guardar y abrir DXF/DWG,
  de la apertura en segundo plano y de selección, referencias y orden de dibujo
  tras editar. No cambia el modelo ni las comprobaciones normativas.

- **v1.49.66-dev:** proyecciones auxiliares entre plantas, ejecución desde la ayuda, selección por atributos, revisión antes de imprimir, cotas de pendiente y continuación de cadenas. Conserva los datos y las comprobaciones DB-HR incorporadas en la v1.49.65-dev.

| Versión | Fecha | Alcance |
| --- | --- | --- |
| 1.49.78-dev | 01-01-2027 | El IFC directo lleva la misma huella del modelo que EXPEDIENTEARQ. Mayor agilidad en dibujos grandes y en las previsualizaciones de PILAR y MOVERCARP. Crear similar conserva la albardilla, las tipologías duplicadas se numeran y Deshacer de parcelas restituye sus datos originales. |
| 1.49.77-dev | 31-12-2026 | Guardas de arquitectura, lectura acotada, Deshacer y recuperación ante datos inválidos; separación del dominio y API compartida. Los contratos y las comprobaciones normativas conservan su significado. |
| 1.49.71-dev | 23-12-2026 | Auditoría de la 1.49.70: catálogos y bases comprimidas con tope de lectura, descarga del catálogo térmico anclada y comprobada, datos de la parcela troceados y escrituras atómicas |
| 1.49.74-dev | 29-12-2026 | IngeCAD 0.8.3: persistencia BIM DXF/DWG, apertura, edición y motor nativo opcional |
| 1.49.73-dev | 28-12-2026 | Botones de opciones inequívocos, entrada de valores, contraste claro/oscuro y expediente ampliado para MEMORIAS-CTEX con ejemplos reproducibles |
| 1.49.76-dev | 30-12-2026 | Auditoría de Google: editar un hueco en IngeTrazo actualiza su segunda carpintería y sus sombras fijas; ancho bloqueado de puerta con fijos; tipos sin orden de capas; añadir nivel; FUEGOARQ, CLASESSUA, ILUMINACIONARQ y UNIDADUSO en el perfil de normativa |
| 1.49.75-dev | 29-12-2026 | Auditoría de Grok: una sincronización BIM que falla se retira y avisa; cubierta automática hasta 500 lados; qsol,jul indica los huecos con FF = 0,25 simplificado |
| 1.49.72-dev | 23-12-2026 | Un solo barrido para cumplimiento, expediente y mediciones; adaptador del anfitrión y separación del registro, fichas, auditorías y regeneración sin cambiar los datos del proyecto |

**Lo que notará al trabajar**

- **El DB-HR completo** (1.49.67): el panel comprueba también los forjados entre viviendas (aéreo e impactos), los encuentros con garajes y locales, las cubiertas y los suelos sobre el exterior, y calcula la absorción que piden aulas, comedores y zonas comunes. Los datos nuevos se declaran en `TIPOLOGIAS`.
- **El DB-HR en el panel** (1.49.65): declare en `TIPOLOGIAS` los datos acústicos de cada tipología y en `DATOSCTE` (pestaña Ruido) el Ld del solar. El panel comprueba la tabiquería, los muros y puertas entre viviendas, las medianerías y la fachada de cada dormitorio y estancia con su porcentaje de huecos. Lo que falta para comprobarlo sale «PENDIENTE» con su motivo.
- **Carpetas con el nombre del plugin** (1.49.60): la biblioteca térmica, el catálogo constructivo y las tipologías se guardan en `IngeCAD/arquitectura_ingecad`. La primera vez se traslada la carpeta antigua `IngeCAD/arquitectura` con su contenido. Los `.igz` guardados en IngeTrazo con versiones anteriores ya no se reconocen como modelos de Arquitectura: vuelva a exportar desde IngeCAD.
- **Menos órdenes interrumpidas** (1.49.59): si falta un dato que la orden esperaba (un nivel borrado del catálogo, un valor fuera de una tabla), la línea de órdenes lo dice y la orden sigue; las vistas previas de los cuadros ya no fallan con un dibujo sin extensión ni con un cuadro muy pequeño, y un DXF con entidades en capas que no están en su tabla ya no bloquea las cotas, las vistas ni la sincronización.
- **Expediente para la memoria** (1.49.58): `EXPEDIENTEARQ` guarda junto al dibujo un `.arqexp` con los datos de partida, las superficies, los tipos con sus capas, la U de la envolvente y las comprobaciones, para redactar la memoria sin copiar cifras a mano. Lo no comprobado va como tal.
- **Más soluciones autonómicas en la preselección** (1.49.57): las que usan materiales sin equivalente en el Ministerio ya no quedan «sin datos»; se evalúan con los datos del catálogo o con la U que este declara, y se señala.
- **Exportación por familias, catálogo del Ministerio en un paso y preselección por clima** (1.49.56): EXPORTARBIM deja elegir las familias, para revisiones parciales; `BIBLIOTECAHE descargar` trae el catálogo público de la Herramienta Unificada; `PRESELECCIONHE` muestra las soluciones que pueden cumplir en la zona, con el aislante que necesitan, y descarta las demás.
- **Capas por planta y plantas de referencia en IngeTrazo** (1.49.55): cada familia tiene su carpeta con una capa por planta, para ver una sola planta del modelo, y la carpeta `ARQ-PLANTAS` trae la planta 2D de cada nivel a su cota.
- **Pavimento sobre plots** (1.49.54): la cubierta plana transitable puede llevar un pavimento horizontal sobre plots encima de su formación de pendientes, por dentro del peto, con su cota, la altura de los plots y el aviso de protección del DB SUA 1.
- **Formación de pendientes** (1.49.53): `CAZOLETA` pone las cazoletas de una cubierta plana y esta se resuelve en paños de poca pendiente hacia ellas, con sus limahoyas y limatesas, su cuña de formación medida y una cazoleta y su bajante por punto de recogida en `PLUVIALCUBIERTA`.
- **Peto en cualquier cubierta, meseta partida en U y plantas generadas** (1.49.52): el peto puede ir solo en los lados elegidos, sigue el vuelo y se apoya en los faldones; en una inclinada avisa si pasa de 0,25 m o si tiene detrás un canalón oculto; la escalera en U admite la meseta partida en diagonal o en abanico; NIVELES genera las plantas a partir de su número, la altura libre y el canto.
- **ARQBIM-CTEX y mejoras de escaleras, forjados, defensas y cubiertas** (1.49.51): el plugin se llama ARQBIM-CTEX. La escalera en L admite la meseta partida en diagonal o en abanico; `BORDEFORJADO` da a cada lado del forjado un canto escalonado o un descuelgue; `DEFENSA` añade los listones y el vuelo de la albardilla; la cubierta plana puede llevar peto y los faldones, tejas dibujadas en planta.
- **Isometrías, vallados y albardillas** (1.49.50): `ISOMETRIAARQ` dibuja las isometrías NE, NO, SE y SO del edificio. `DEFENSA` añade la barandilla de vidrio, el vallado de malla y la albardilla del antepecho.
- **Guías simétricas y círculos de guía; esquina de dos muros** (1.49.49): `GUIA` ofrece `Simétricas` (dos guías a ± un ángulo o una pendiente de una recta) y `Círculo`. `ESQUINAMURO` cierra en L dos muros de una vez, alargando uno y recortando el otro.
- **Ventanas en planta con su cerco** (1.49.48): el cerco se ve de jamba a jamba con su fondo real, ahora de 7 cm por defecto, igual que en 3D. **Rampas** con zócalo de protección, pasamanos sobre montantes o barandilla de barrotes, y comprobación de la pendiente transversal y de la barrera de protección.
- **Rampas con giro y pasamanos en 3D** (1.49.47): `RAMPAARQ` hace también rampas en L, en U y curvas, y modela sus pasamanos, con el segundo a 0,70 m en itinerario accesible.
- **Rampas BIM** (1.49.46): `RAMPAARQ` dibuja rampas rectas con sus tramos y mesetas a partir del desnivel y la pendiente, comprueba el DB-SUA 1, 4.3 y las exporta como `IfcRamp`.
- **El plugin se llama ARQBIM-CTEX** en el gestor de plugins, los menús, las fichas y el IFC (1.49.45). Los dibujos, ajustes y capas `ARQ-*` de antes siguen valiendo: el identificador interno no cambia.
- **Guías de construcción** por grupos que no se imprimen: `GUIA` (dos puntos, horizontal, vertical, ángulo, pendiente en %, paralelas acumuladas, normal, dividir, sobre un muro) y `GUIAS` (mostrar, ocultar, borrar).
- **Con IngeCAD 0.8.1, el selector de nivel está junto a la capa actual** y se actualiza sin temporizador; al desactivar el plugin no queda nada instalado en la ventana.
- **Cotas a los muros vecinos** al seleccionar un muro, con **candado** para que siga a su vecino (1.49.43).
- **Menú del botón derecho** con las órdenes del plugin para lo seleccionado.
- **`FICHAARQ`**: una ficha para uno, para varios iguales o para cada grupo de una mezcla.
- **Escalera de caracol** y **puntos nuevos** en el recorrido de una escalera (`PUNTOESCALERA` y agarres).
- **En Extremadura, la zona climática sale del municipio.**
- **Los climas oficiales del CTE se reconocen tal como se descargan** (`zonaC3.met`, `zonaC3c.met`…) (1.49.42).
- **Corregido:** el obstáculo remoto salía en el IFC dentro de la planta baja; ahora cuelga de la parcela.
- **La sombra de cada hueco se calcula con la geometría** y el clima de referencia, y las sombras se suman como superficie (elija la carpeta de climas con `BIBLIOTECAHE climas`) (1.49.41).
- **`OBSTACULOARQ`**: edificios vecinos que dan sombra.
- **Doble carpintería** en la ficha de ventanas y puertas, con la U del conjunto.
- **`BIBLIOTECAHE perfil`**: perfil de obstrucción de cada hueco.

## Atlas de campos y pestañas

Estas capturas completan las fichas de los capítulos anteriores. Las variantes con guion se manejan por la línea de órdenes; no abren estas ventanas. `EXPEDIENTEARQ` y `-EXPEDIENTEARQ` escriben el expediente sin una ficha gráfica.

### PARAMETROSARQ — Muros

![PARAMETROSARQ: Muros.](figuras/auditoria14960/parametros_2.png)

*PARAMETROSARQ: Muros.*

### PARAMETROSARQ — Pilares

![PARAMETROSARQ: Pilares.](figuras/auditoria14960/parametros_3.png)

*PARAMETROSARQ: Pilares.*

### PARAMETROSARQ — Puertas

![PARAMETROSARQ: Puertas.](figuras/auditoria14960/parametros_4.png)

*PARAMETROSARQ: Puertas.*

### PARAMETROSARQ — Ventanas

![PARAMETROSARQ: Ventanas.](figuras/auditoria14960/parametros_5.png)

*PARAMETROSARQ: Ventanas.*

### PARAMETROSARQ — Forjados

![PARAMETROSARQ: Forjados.](figuras/auditoria14960/parametros_6.png)

*PARAMETROSARQ: Forjados.*

### PARAMETROSARQ — Cubiertas

![PARAMETROSARQ: Cubiertas.](figuras/auditoria14960/parametros_7.png)

*PARAMETROSARQ: Cubiertas.*

### PARAMETROSARQ — Materiales constructivos

![PARAMETROSARQ: Materiales constructivos.](figuras/auditoria14960/parametros_8.png)

*PARAMETROSARQ: Materiales constructivos.*

### PROYECTOARQ — Emplazamiento, clima y usos

![PROYECTOARQ: Emplazamiento, clima y usos.](figuras/auditoria14960/proyecto.png)

*PROYECTOARQ: Emplazamiento, clima y usos.*

### MURO / FICHAARQ — Tipo, referencia y vínculo entre niveles

![MURO / FICHAARQ: Tipo, referencia y vínculo entre niveles.](figuras/auditoria14960/muro.png)

*MURO / FICHAARQ: Tipo, referencia y vínculo entre niveles.*

### PILAR — Sección y recubrimiento del pilar

![PILAR: Sección y recubrimiento del pilar.](figuras/auditoria14960/pilar.png)

*PILAR: Sección y recubrimiento del pilar.*

### PUERTAARQ — Pestaña «DB-HE 1»

![PUERTAARQ: Pestaña «DB-HE 1».](figuras/auditoria14960/puerta_2.png)

*PUERTAARQ: Pestaña «DB-HE 1».*

### VENTANAARQ — Pestaña «DB-HE 1»

![VENTANAARQ: Pestaña «DB-HE 1».](figuras/auditoria14960/ventana_2.png)

*VENTANAARQ: Pestaña «DB-HE 1».*

### DATOSCTE — Declaraciones del proyectista; los datos vacíos quedan pendientes

![DATOSCTE: Declaraciones del proyectista; los datos vacíos quedan pendientes.](figuras/auditoria14960/datos_cte.png)

*DATOSCTE: Declaraciones del proyectista; los datos vacíos quedan pendientes.*

### DATOSCTE — Pestaña «Fachadas»

![DATOSCTE: Pestaña «Fachadas».](figuras/auditoria14960/datos_cte_2.png)

*DATOSCTE: Pestaña «Fachadas».*

### DATOSCTE — Pestaña «Instalaciones»

![DATOSCTE: Pestaña «Instalaciones».](figuras/auditoria14960/datos_cte_3.png)

*DATOSCTE: Pestaña «Instalaciones».*

### DATOSCTE — Pestaña «Bomberos»

![DATOSCTE: Pestaña «Bomberos».](figuras/auditoria14960/datos_cte_4.png)

*DATOSCTE: Pestaña «Bomberos».*

### DATOSCTE — Pestaña «Aparcamiento»

![DATOSCTE: Pestaña «Aparcamiento».](figuras/auditoria14960/datos_cte_5.png)

*DATOSCTE: Pestaña «Aparcamiento».*

### DATOSCTE — Pestaña «Rayo»

![DATOSCTE: Pestaña «Rayo».](figuras/auditoria14960/datos_cte_6.png)

*DATOSCTE: Pestaña «Rayo».*

### DATOSCTE — Pestaña «Saneamiento»

![DATOSCTE: Pestaña «Saneamiento».](figuras/auditoria14960/datos_cte_7.png)

*DATOSCTE: Pestaña «Saneamiento».*

### DATOSCTE — Pestaña «Agua caliente»

![DATOSCTE: Pestaña «Agua caliente».](figuras/auditoria14960/datos_cte_8.png)

*DATOSCTE: Pestaña «Agua caliente».*

### DATOSCTE — Pestaña «Fotovoltaica»

![DATOSCTE: Pestaña «Fotovoltaica».](figuras/auditoria14960/datos_cte_9.png)

*DATOSCTE: Pestaña «Fotovoltaica».*

### DATOSCTE — Pestaña «Ruido»

![DATOSCTE: Pestaña «Ruido», con el Ld del mapa de ruido.](figuras/auditoria14960/datos_cte_10.png)

*DATOSCTE: Pestaña «Ruido», con el Ld del mapa de ruido.*

### HEGLOBAL — Datos declarados de K y control solar

![HEGLOBAL: Datos declarados de K y control solar.](figuras/auditoria14960/he_global.png)

*HEGLOBAL: Datos declarados de K y control solar.*

### PUERTAARQ — Campos de cerco, tapajuntas y herrajes

![PUERTAARQ: Campos de cerco, tapajuntas y herrajes.](figuras/auditoria14960/puerta_detalle_cerco.png)

*PUERTAARQ: Campos de cerco, tapajuntas y herrajes.*

### PUERTAARQ — Zona inferior de la ficha desplazada

![PUERTAARQ: Zona inferior de la ficha desplazada.](figuras/auditoria14960/puerta_detalle_inferior.png)

*PUERTAARQ: Zona inferior de la ficha desplazada.*

### VENTANAARQ — Campos de cerco, tapajuntas y herrajes

![VENTANAARQ: Campos de cerco, tapajuntas y herrajes.](figuras/auditoria14960/ventana_detalle_cerco.png)

*VENTANAARQ: Campos de cerco, tapajuntas y herrajes.*

### VENTANAARQ — Zona inferior de la ficha desplazada

![VENTANAARQ: Zona inferior de la ficha desplazada.](figuras/auditoria14960/ventana_detalle_inferior.png)

*VENTANAARQ: Zona inferior de la ficha desplazada.*

### CUMPLIMIENTOCTE — Estados reales de un ejemplo con datos pendientes

![CUMPLIMIENTOCTE: Estados reales de un ejemplo con datos pendientes.](figuras/auditoria14960/cumplimiento_cte.png)

*CUMPLIMIENTOCTE: Estados reales de un ejemplo con datos pendientes.*

### CUBIERTAARQ — Pestaña «Contorno y paños»

![CUBIERTAARQ: Pestaña «Contorno y paños».](figuras/auditoria14960/cubierta_3.png)

*CUBIERTAARQ: Pestaña «Contorno y paños».*

### CUBIERTAARQ — Pestaña «Representación»

![CUBIERTAARQ: Pestaña «Representación».](figuras/auditoria14960/cubierta_4.png)

*CUBIERTAARQ: Pestaña «Representación».*

