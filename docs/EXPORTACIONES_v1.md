# Exportaciones de ARQBIM-CTEX: contrato y comprobación

Versión 1.49.78-dev · 01-01-2027. Aplicación del reparto de propietarios de
`COORDINACION_ECOSISTEMA.md`, revisión 2. No se modifican repositorios ajenos.

## Origen del IFC directo

EXPORTARBIM y la API `exchange.write(dibujo, ruta_arqbim, ifc=ruta_ifc)` añaden
al `IfcProject` el conjunto `ARQ_Origen`, con solo estas tres propiedades:

| Propiedad | Valor |
| --- | --- |
| `HuellaModelo` | `expediente.huella(dibujo)`, la misma función y valor que `huella_modelo` en el `.arqexp` de ese dibujo |
| `Generador` | `ARQBIM-CTEX` y su versión |
| `EsquemaExpediente` | `arqbim-ctex.expediente/1` |

No contiene fechas ni rutas. Identifica el dibujo completo, incluso si se
seleccionan solo algunas familias para exportar. No cambia la versión del
contrato, los GlobalId, las cantidades ni las relaciones existentes.

El escritor de bajo nivel `ifc_directo.texto` (y `escribir`) trabaja con un
contrato que no contiene el dibujo original. Recibe `huella_modelo` como
argumento explícito, calculado por `expediente.huella`; no la deduce de los
sólidos ni fabrica una identidad si no se le aporta. Para exportar un dibujo
completo se recomienda la API `exchange.write`, que lo resuelve automáticamente.

## Juego común de datos del modelo

`docs/juego_comun/LEEME.md` describe once casos inventados de IFC directo y
`.arqexp`, con un `ESPERADO.json` por caso, cantidades geométricas por GlobalId
y función, superficies, estados y motivos. Incluye la vivienda y el edificio
DB-HR, equivalencia m/mm, nulos frente a ceros, una función ausente y cuatro
entradas dañadas. Se copia la carpeta completa como datos, nunca el código.
El generador es `scripts/generar_juego_comun.py`; exige una salida vacía y las
pruebas regeneran en otra carpeta, sin sobrescribir los datos publicados.

## Matriz de destinos

En todos los recorridos se utilizan la vivienda sencilla, el edificio DB-HR
de `scripts/generar_ejemplos_arqexp.py` y el edificio sintético de seis plantas
de `tests/escenario_grande.py`. Los dos primeros conservan sus identidades y
huellas de referencia. El tercero es un banco de prueba, no un proyecto completo.

| Destino | Fichero y contrato | Validación antes de escribir | Prueba de ida y vuelta | Resultado local y límites |
|---|---|---|---|---|
| MEMORIAS-CTEX | `.arqexp`, `arqbim-ctex.expediente/1`; esquema `arqexp_v1.schema.json` | Validador del dueño, valores finitos, identidad, estados y motivos de ausencias. JSON Schema se valida en desarrollo, sin añadir dependencias al núcleo. | `test_v14974_esquema_expediente.py`: orden `-EXPEDIENTEARQ`, dos escrituras, lectura, esquema, huellas y dibujo intacto. | Pasan los tres modelos. El DB-HR mantiene clima y energía ACS incompletos; no se rellenan con una provincia o con cero. |
| MEDICIONES-CTEX | IFC4 directo y `ARQ_Partidas` | Auditoría del dibujo, unidades, integridad de identidades y relaciones, sólidos estancos; preparación completa antes de reemplazar el IFC. | `test_v14974_ifc_por_orden.py`: EXPORTARBIM, esquema EXPRESS, geometría por otro motor, huecos, repetición y edición de otro elemento. `test_v14974_partidas_ifc.py`: asignaciones reales y contraste con BC3. | Pasan los tres modelos. No se escribe la cantidad de presupuesto: pertenece al receptor. Un vano sin carpintería no tiene un relleno ficticio. |
| IngeTrazo | `.arqbim` versión 3, IGZ del anfitrión y `.arqcambios` versión 1 | Contrato del plugin; la extensión valida identidades, clases, relaciones, sólidos y dimensiones. La vuelta comprueba revisión de origen y conflictos antes de aplicar. | `test_v14974_intercambio_ingetrazo.py` y `recorrido_ingetrazo_v14974.py`: lectores, escenas, IGZ e historial reales; propuesta exportada por la extensión y aplicada en IngeCAD. | Pasan los tres modelos, incluida reapertura y Deshacer/Rehacer en ambos lados. El IFC nativo de IngeTrazo utiliza otros GlobalId; el contrato conserva los originales como metadatos. |
| IngeCAD | DXF/DWG con XDATA/XRECORD y catálogos BIM | Escritor de IngeCAD 0.8.3 y conversores de su paquete oficial, anclado y con SHA verificado. | `test_v14974_persistencia.py`: guardar y abrir por el camino del anfitrión, con y sin motor nativo. | Pasan los tres modelos en DXF y DWG. Datos JSON y huellas idénticos; las coordenadas del marco se comparan con la tolerancia geométrica, sin redondearlas. Sin avisos de pérdida por entidades del plugin. |
| BC3 permanente sin precios | FIEBDC-3 de MEDICIONESARQ | Cantidades y texto del escritor existente; `~V` declara ANSI y `~K` las precisiones utilizadas. | `lector_bc3_independiente.py` y `test_v14974_partidas_ifc.py`: lectura independiente del subconjunto emitido, conceptos, textos, líneas y sumas. | Coincidencia exacta en los tres modelos, aplicando el procedimiento decimal descrito abajo solo dentro de la prueba. No es un importador general de bases BC3. |
| Procedimientos energéticos simplificados | HTML imprimible y CSV UTF-8, `arqbim-ctex.ficha-energia/1` | Metros explícitos, magnitudes finitas; ausencias y fuentes del dueño HE; contenido preparado antes de reemplazar cada fichero. | `test_v14974_ficha_energia.py`: relee CSV y compara números y perfiles; HTML escapado; paridad de la variante escrita; huella del dibujo intacta. | Pasan los tres modelos. Se conservan las limitaciones de localización y área proyectada del dueño. La aceptación en programas receptores sigue siendo manual. |
| Herramientas energéticas que reciben IFC | IFC4 directo con opción `ifc_energia`, desactivada por defecto | Metros explícitos, exportación completa, caras cerradas, volumen del recinto y áreas iguales al modelo HE. Sin correspondencia inequívoca se declara el motivo. | `test_v14974_ifc_energia.py`: EXPRESS, cierre y volumen del IFC releído, parejas interiores, áreas, U en Psets estándar, opción y perfil; tres modelos. | Pasan los tres modelos. Experimental: no se ha probado la importación en los programas comerciales. No exporta una calificación ni un certificado. |

La aceptación de Windows/Linux y ambos modos nativos termina sin fallos en
Actions 52611283399, sobre `80d9a8d`. Por combinación: 7024 pruebas ordinarias
correctas, seis contrastes externos omitidos, siete pruebas IFC obligatorias
y trece lentas correctas sin omisiones, además del instalable aislado. El
informe y `evidencias_v14974/aceptacion_actions/resumen.json` conservan la matriz
y sus cuatro artefactos originales; no se deduce la aceptación de los ensayos locales.

## Asignaciones de partidas: `ARQ_Partidas`

Cada elemento asignado recibe una o más entradas numeradas de forma determinista:

| Propiedad | Obligatoria | Origen |
|---|---|---|
| `PartNN_Codigo` | Sí | Código de la asignación del proyecto |
| `PartNN_Unidad` | Sí | Unidad declarada de la partida |
| `PartNN_Funcion` | Sí | Función del grupo dueño: `muro`, `suelo`, `pared`, etc. |
| `PartNN_Factor` | No | Factor de la asignación, si procede |
| `PartNN_LimiteHuecos` | No | Umbral de deducción en m² que utiliza MEDICIONESARQ |

No existe `PartNN_Cantidad`. No se inventan asignaciones para un dibujo sin
ellas. Si una unidad ya no puede medirse en ese grupo, se aplica el mismo
criterio de omisión del dueño; un elemento asignado que no se exporta se avisa.
La función distingue una pintura de paredes del solado de un mismo recinto.

El `IfcSpace` describe su volumen de aire y llega a las caras interiores de
los muros. Las deducciones geométricas de escalera y armarios se conservan en
`ARQ_Recinto`, sin redondeo añadido en el intercambio. Una deducción conocida
de cero se escribe como `0`: no equivale a desconocida. Las superficies
normativas conservan los resultados de su dueño; no se sustituyen por otro cálculo.

## Cantidades de muros y huecos en el IFC directo

Las cantidades van sin redondear; el receptor aplica su criterio.

- **Muros (`Qto_WallBaseQuantities`).** `Length` es la longitud del **eje** de
  referencia, de extremo a extremo, sin recortar por los encuentros.
  `GrossFootprintArea` y `Width` son las del **muro resuelto** en sus encuentros,
  así que `GrossFootprintArea / Width` da su longitud real en planta; las
  superficies de paramento salen de `GrossSideArea`. Las dos longitudes difieren
  en las esquinas y en los cruces, y no es un error: en el contraste de
  MEDICIONES-CTEX del 01-01-2027, sobre 237 muros de 61 ficheros, la longitud
  real coincide con MEDICIONESARQ con una diferencia de 5 mm como máximo, y
  `Length` varía entre −0,37 y +0,30 m.
- **Huecos (`Qto_OpeningElementBaseQuantities` en cada `IfcOpeningElement`).**
  `Width` y `Height` son las declaradas del hueco, con el ancho medido sobre el
  eje también en un muro curvo; `Area` es su producto; `Depth` es el espesor del
  muro anfitrión, o la profundidad en un nicho. `Volume` no se declara y se
  omite, nunca se escribe 0 (regla 5). Prueba: `test_v14978_cantidades_huecos.py`.

## Contraste independiente con el BC3

La prueba lee DN (partes iguales), DD (dimensiones) y DS (cantidad) del registro
`~K`; no dispone de valores predeterminados si falta cualquiera. A partir de
las dimensiones geométricas sin redondear del IFC y del factor asignado:

1. Convierte a `Decimal` y cuantiza partes y cada dimensión con `ROUND_HALF_UP`.
2. Multiplica los factores presentes; una dimensión ausente no se convierte en cero.
3. Cuantiza la cantidad con DS y exige igualdad exacta con la línea BC3.
4. Comprueba también sumas y textos con el lector independiente.

El ejemplo fijo de seis plantas, con DN=2, DD=3 y DS=2, es
`3,9625 × 2,7 × 1,15`: la dimensión escrita es `3,963` y el resultado es
`12,31 m²`. No se usa `round()` ni una tolerancia para aceptar otra cantidad.
Este procedimiento existe exclusivamente dentro de la comparación: no altera
el IFC, el BC3, el dibujo ni ningún otro fichero. No es una incidencia del modelo.

## Ficha energética

En el perfil normativo, `FICHAENERGIA` permite elegir el destino;
`-FICHAENERGIA ruta` recibe la ruta escrita, sin selector. Se generan un HTML
imprimible y un CSV con el mismo nombre base. El CSV usa punto y coma y UTF-8.
Las magnitudes llevan su unidad en la cabecera; sus números conservan la
representación que permite releer el valor sin pérdida. El perfil de sombras
es un arreglo JSON, sin convertirlo en una cifra media.

Ambos incluyen `huella_modelo` y `huella_contenido` de esta ficha. La segunda
no es la huella de contenido del `.arqexp`: identifican documentos distintos.
Cada fichero se reemplaza atómicamente; el par no es una transacción de sistema
de archivos. Si se interrumpe entre ambos, sus huellas permiten detectar la mezcla.

Las filas conservan tipo, identidad, referencia, planta, orientación,
superficie, U y origen, longitud, ψ, condición supuesta y motivos de ausencia.
No se reparten artificialmente los totales de un muro entre plantas. Las áreas
de cubierta son las proyectadas interiores que utiliza HEGLOBAL; una orientación
de faldón que el dueño no proporciona queda pendiente, nunca se adivina.

## IFC energético opcional

En el perfil normativo aparece una casilla experimental en EXPORTARBIM. Empieza
desmarcada en cada ficha. Por texto: `EXPORTARBIM ifc energia=si edificio.ifc`.
La variante `-EXPORTARBIM` pregunta lo mismo sin abrir ventanas. La opción exige
exportar todas las familias; una exportación parcial no conserva el cierre.

`he_limites_espacio` desglosa las caras de los mismos recintos resueltos que usa
HEGLOBAL. Conserva su clasificación exterior, interior, terreno y medianera
adiabática, y sus criterios de contacto. No cambia una fórmula térmica ni el
resultado habitual de HEGLOBAL. La opción escribe:

- `IfcRelSpaceBoundary2ndLevel`, con superficies en el sistema local del recinto;
- correspondencias interiores recíprocas cuando las caras son congruentes,
  cortando ambas por su área común cuando hace falta;
- `ThermalTransmittance` e `IsExternal` en los conjuntos comunes de muros,
  losas, cubiertas, puertas y ventanas cuando el dueño proporciona esos datos;
- origen y motivos de U ausente en `ARQ_Energia` y en la descripción del límite.

Si una misma pieza tiene varias U, no se escribe un promedio inventado. Un
límite sin elemento constructivo inequívoco usa un `IfcVirtualElement` sin
material, espesor ni cuerpo sólido ficticio, porque IFC4 exige un elemento
relacionado también para las fronteras virtuales. Un límite sin cara vecina
resuelta se declara `2b` y lleva su motivo; no se fabrica una correspondencia.

El preparado rechaza áreas distintas de HE o espacios sin cierre; no corrige
el dato para hacerlos coincidir. Las caras inclinadas y la carpintería curva
que este intercambio aún no resuelve se rechazan con un mensaje; el IFC habitual
sigue disponible. El ensayo sintético no acredita interpretación por el receptor.

El estudio y el protocolo de aceptación por el propietario están en
`ESTUDIO_exportacion_certificacion_energetica.md`. HULC y SG SAVE siguen en
fase de estudio; no se ha escrito un exportador de sus proyectos. El XML del
certificado energético lo emite el programa reconocido, no ARQBIM-CTEX.
