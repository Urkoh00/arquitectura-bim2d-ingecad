# Coordinación de ARQBIM-CTEX, MEDICIONES-CTEX y MEMORIAS-CTEX

Revisión de Codex, 31-12-2026. **Propuesta para decisión del propietario; no modifica el reparto aprobado.**

## 1. Fuentes, acceso y alcance

- **ARQBIM-CTEX:** `main` v1.49.76-dev, `ba060817b5c9214e8150589c0f9202f7464b12d0`; propuesta v1.49.77-dev en `codex/v1.49.77-dev`. A y B entregados; la separación de primitivas de C está probada. C, D y E aún no están cerrados.
- **MEMORIAS-CTEX:** `main`, versión declarada **1.7**, commit `792639caaae734c0a234368319b5e37288581054`, del 29-12-2026. Lectura de fuentes y pruebas en una copia separada, sin cambios en su repositorio.
- **MEDICIONES-CTEX:** pendiente de acceso. `Urkoh00/MEDICIONES-CTEX` devuelve 404 y no aparece entre los repositorios accesibles del conector ni de la sesión GitHub. No se concluye que no exista: falta confirmar su ruta o autorizarla en la conexión. **No se ha examinado su código.**
- Recomendaciones de Google aportadas por el propietario; reglas de `AGENTS.md` y `docs/COORDINACION_ECOSISTEMA.md`. No se dispone del código de `estudio_memorias_cte_extremadura` para contrastarlo.

La revisión distingue lectura de formatos, cálculo de datos y redacción. No acredita la corrección jurídica de todas las plantillas ni sustituye una auditoría completa en Windows y con interfaz real.

En la copia examinada de MEMORIAS no figura `AGENTS.md` ni el plan de coordinación común. Las discrepancias con el reparto aprobado se presentan como trabajos de adaptación; no se supone que esa versión ya haya implantado unas reglas que no incorpora a sus fuentes.

## 2. Criterio recomendado

**Mantener tres aplicaciones independientes y coordinadas por archivos.** La separación es adecuada para aliviar ARQBIM sin obligar a instalarlo para redactar una memoria o medir un plano de terceros. Independencia no significa reproducir todas las funciones en los tres.

| Trabajo | Propietario | Lo que necesitan los otros |
|---|---|---|
| Modelo, identidades, superficies normativas, envolvente y comprobaciones técnicas | ARQBIM-CTEX | IFC directo y `.arqexp`, con unidades, criterio, origen y huellas |
| Criterio de medición, asignaciones presupuestarias, descomposición, precios y BC3 | MEDICIONES-CTEX | BC3 y un resumen documentado del presupuesto, vinculado a sus bytes |
| Redacción, datos administrativos, agentes, documentación del encargo | MEMORIAS-CTEX | Documentos y referencias a las fuentes utilizadas |
| Calificación energética | Programa oficial de certificación | Informe XML oficial; la calificación no se calcula de nuevo en el ecosistema |

IngePresupuestos sigue siendo una posibilidad en estudio. No se da por decidida su adopción ni se retiran por ella las capacidades de presupuesto de MEDICIONES.

ARQBIM conserva las cantidades geométricas y las asignaciones `ARQ_Partidas` que ya exporta. MEDICIONES obtiene de ellas las cantidades de partida según su criterio: no debe confundirlas con una superficie normativa. Por ejemplo, la superficie útil de un recinto se obtiene por la cara interior; la cantidad de un revestimiento puede usar otro criterio y deducciones de huecos.

Cuando llega un archivo válido del propietario del dato, ese dato prevalece y las diferencias se muestran. Una entrada manual anterior no debe sustituirlo silenciosamente. Si el propietario declara una ausencia, se mantiene como ausencia con motivo: no se completa con cero ni con una inferencia. Las aportaciones del técnico se conservan como propuestas o declaraciones distintas.

## 3. Qué se sostiene de las recomendaciones de Google

| Afirmación | Contraste |
|---|---|
| Dos lectores BC3 son iguales en un 97 % y ya divergen | **No verificable aún:** falta el código de MEDICIONES. No se repiten esos porcentajes como hechos comprobados. |
| MEMORIAS tiene lógica aritmética de presupuesto | **Cierto:** `presupuesto/comprobacion.py` calcula importes, sumas y un coeficiente de indirectos. Es útil para leer una base externa sin MEDICIONES, pero debe quedar subordinado al resultado del propietario cuando exista. |
| MEMORIAS no trata la herencia de fórmulas | El lector no conserva ese contexto entre filas. El comprobador sí avisa de que no comprueba fórmulas; no se ha demostrado aquí que cambie el total declarado. **Sí se reproduce un parcial potencialmente engañoso en el documento:** tras una fila de fórmula, una fila normal muestra el producto de sus cuatro dimensiones. Véase §4. |
| Hay tres lectores IFC | **Los alcances son diferentes.** Un lector de cantidades declaradas para redactar no equivale a un motor para medir sólidos ni a un visor. No conviene añadir un motor geométrico pesado a MEMORIAS para igualarlos. |
| IngeTrazo cambia los identificadores | Hay que distinguir dos cosas: la 0.6.6 deriva identificadores persistentes de su documento y objetos; no es correcto describirlos como aleatorios en cada exportación. **Son distintos de los originales de ARQBIM**. Para medir y enlazar con el modelo, sigue mandando el IFC directo. |
| Se duplica el reconocimiento de planos | No se ha contrastado MEDICIONES. Que pueda medir un DXF/PDF de terceros sin ARQBIM es una capacidad independiente legítima. Cuando recibe el modelo del propietario no debe volver a reconocer ese mismo edificio como si fuera un plano sin datos. |
| MEMORIAS no aprovecha `datos_calculo`, unidad de uso y solución por elemento | **Cierto en lo revisado:** conserva las claves desconocidas del JSON, pero no se encontraron consumidores de esas ampliaciones. Ya usa el catálogo general de soluciones y sus capas; falta el enlace por elemento, no toda la memoria constructiva. |
| `estado.json` no vigila IFC y XML | **Cierto:** guarda las huellas del expediente, sin un inventario equivalente de las otras fuentes. La protección de textos retocados existe, pero la vigencia necesita abarcar también esas entradas. |
| Faltan agentes y urbanismo en el `.arqexp` | **No es por sí mismo un defecto:** esos datos pertenecen a MEMORIAS según el reparto aprobado. Copiarlos a ARQBIM para exportarlos otra vez invertiría ese reparto y aumentaría su peso. |
| Aún hay lecturas sin tope y JSON duplicado en ARQBIM | La observación se refiere a una base anterior. **Corregido en la propuesta v1.49.77, bloque B**, todavía no integrada: los veinte sitios detectados pasan por el lector acotado y la extensión rechaza claves duplicadas. |

### Identidades IFC: alcance exacto

IngeTrazo 0.6.6 usa `core/ifc_identity.py`: `element_guid` deriva la identidad del espacio de nombres del documento y de la identidad persistente del objeto. La correspondencia con ARQBIM es otro problema: no basta con que ambos exportadores sean estables por separado. El contrato de ARQBIM conserva sus identidades; debe comprobarse cómo viajan al IFC nativo antes de prometer un enlace interoperable.

No se cambia IngeTrazo en este estudio. Una futura mejora debe probar importación, guardado IGZ, reapertura, edición y exportación, incluida la duplicación de un objeto, antes de aceptar una traducción de identificadores. Guardar un texto con el GUID original ayuda a trazar el origen, pero no convierte automáticamente ese texto en el GlobalId de la entidad.

## 4. Evaluación de MEMORIAS-CTEX

### Capacidades que conviene conservar

- Redacta sin exigir un modelo: informes, memoria de proyecto, residuos, pliego, presupuesto y suministros desde las fuentes disponibles.
- Respeta los bloques retocados por el técnico, conserva copias y distingue borrador y pendientes.
- Rechaza duplicados y no finitos en `.arqexp`, comprueba su huella y mantiene estados de incumplimiento y ausencia. Las ampliaciones desconocidas no impiden leer la versión 1.
- Prioriza las superficies del expediente cuando existe; el IFC es una entrada limitada de cantidades declaradas, sin fingir una medición geométrica.
- El lector XML energético desactiva entidades externas y acceso de red. La redacción distingue el certificado energético de la justificación del DB-HE.

### Hallazgos y propuestas a su responsable

**M-01. Conservar la precisión de las cantidades IFC. Prioridad alta.**

En [`entrada/ifc.py:263`](https://github.com/Urkoh00/MEMORIAS-CTEX/blob/792639caaae734c0a234368319b5e37288581054/src/memorias_ctex/entrada/ifc.py#L263) se cuantiza la superficie al leerla. Reproducción: `NetFloorArea = 24.256` se convierte en `Decimal('24.26')` dentro del modelo del lector. No es solo un formato de la tabla. Propuesta: conservar el Decimal original convertido a m² y limitar los decimales únicamente al presentar. Prueba: dato interno 24.256; documento mostrado 24,26 si se eligen dos decimales. No modificar una referencia para encubrir la pérdida del dato.

**M-02. Vigencia de todas las fuentes. Prioridad alta.**

[`informe/estado.py:29`](https://github.com/Urkoh00/MEMORIAS-CTEX/blob/792639caaae734c0a234368319b5e37288581054/src/memorias_ctex/informe/estado.py#L29) solo define las huellas del expediente. Propuesta: guardar un inventario versionado de fuentes —expediente, BC3, IFC, XML y adjuntos relevantes— con SHA-256, esquema/revisión y los apartados que dependen de cada una. Si una fuente cambia, desaparece o resulta ilegible, marcar esos apartados para revisión; un texto retocado no debe aparecer vigente por conservar la misma huella del `.arqexp`. Pruebas independientes para cambiar solo IFC, solo XML y solo BC3, y para retirar cada fuente.

**M-03. Lecturas acotadas también en MEMORIAS. Prioridad alta.**

`entrada/bc3.leer` y `entrada/arqexp.leer` leen todo el archivo sin tope previo. Los lectores IFC y XML hacen `stat` y después una lectura completa: falta mantener el límite sobre los bytes efectivamente leídos. `estado.leer` usa JSON ordinario. Propuesta: lector propio acotado, JSON estricto donde corresponda y escritura atómica del estado. Se conserva el parser XML seguro existente. Pruebas con fichero que crece entre la comprobación y la lectura, duplicados, profundidad, codificación y números no finitos.

**M-04. Precedencia de la comprobación del propietario. Prioridad alta de coordinación.**

En [`informe/memoria.py:836`](https://github.com/Urkoh00/MEMORIAS-CTEX/blob/792639caaae734c0a234368319b5e37288581054/src/memorias_ctex/informe/memoria.py#L836), un cuadro de habitabilidad rellenado en la ficha se prefiere a la transcripción del expediente. Los cuadros de accesibilidad también hacen comparaciones numéricas locales. Esto demuestra una ruta que merece revisar; **no se afirma que toda la memoria convierta un incumplimiento en cumplimiento**. Propuesta: distinguir comprobación de ARQBIM, dato/declaración del técnico y lista documental. Si existe el resultado del dueño, no reemplazarlo con la comparación local. Prueba: expediente INCUMPLE y ficha que daría CUMPLE deben mostrar el incumplimiento y la discrepancia, sin un segundo resultado presentado como equivalente.

**M-05. Fórmulas BC3 y parciales impresos. Prioridad alta para presupuestos con fórmulas.**

[`entrada/bc3.py:304`](https://github.com/Urkoh00/MEMORIAS-CTEX/blob/792639caaae734c0a234368319b5e37288581054/src/memorias_ctex/entrada/bc3.py#L304) interpreta cada fila por separado. [`informe/contenido.py:553`](https://github.com/Urkoh00/MEMORIAS-CTEX/blob/792639caaae734c0a234368319b5e37288581054/src/memorias_ctex/informe/contenido.py#L553) imprime su parcial. Caso sintético: una fila `3 / a*b`, seguida de dimensiones `2, 3, 5, 7`, deja la segunda fila como no fórmula e imprime `210,00`; la cantidad declarada sigue siendo 6 y existe el aviso de fórmula no comprobada. El fallo demostrado afecta al parcial mostrado, no al total que se conserva. Si la fórmula se hereda en ese registro, no corresponde mostrar el producto ordinario como medición calculada. Contrastar el caso con el lector vigente de MEDICIONES y la especificación del formato; si no se evalúa la fórmula, dejar el parcial sin calcular y explicar el motivo.

**M-06. Consumir las ampliaciones de `.arqexp`. Prioridad media.**

Leer `datos_calculo`, las identidades y unidades de los recintos, la unidad de uso y `envolvente[].solucion`, que ya entrega ARQBIM. Redactar las magnitudes tal como las entrega el productor, sin analizar texto de una comprobación para recuperar números ni recalcular demandas. Una ausencia mantiene su motivo.

### Verificación realizada

195 pruebas correctas de los lectores BC3, IFC y expediente, archivos dañados y vigencia. La batería completa termina con **913 correctas y 99 omitidas** en 197,32 s: 98 necesitan pantalla y una comprueba un bloqueo de escritura exclusivo de Windows. No se han ejecutado esas 99 en otro entorno. Los contrastes sintéticos se conservan en `contrastes_memorias.json` y se reproducen con `repro_coordinacion.py`. Los registros y los JUnit XML acompañan a la entrega. No se modifica MEMORIAS ni se abre un PR en su repositorio desde esta sesión.

## 5. Evaluación de MEDICIONES-CTEX pendiente de sus fuentes

No sería riguroso atribuirle errores, capacidades ausentes o porcentajes de copia sin leer el commit vigente. La revisión debe contrastar al menos:

1. Importación del IFC directo: cantidades, unidades, huecos, curvas, reformas y `ARQ_Partidas`; uso del GlobalId original.
2. Distinción entre cantidad geométrica, cantidad de partida y superficie normativa. Criterios y deducciones trazables por elemento.
3. Fórmulas BC3 heredadas, descomposiciones, indirectos, precisión de `~K`, preservación de registros y edición sin pérdidas. La compatibilidad con una edición de FIEBDC se demuestra con ejemplos, no cambiando solo la cabecera.
4. Capacidad de medir planos de terceros como alternativa autónoma, sin reconstruir el modelo del dueño cuando se dispone de él.
5. Exportación de un resumen por capítulos para MEMORIAS con contrato, importe o ausencia, criterios y huellas del BC3 de origen.
6. Bases de precios: **Junta de Extremadura como referencia obligatoria del propietario**, con edición y fecha. Las partidas externas requieren adaptación documentada de su descomposición —mano de obra, maquinaria, materiales y auxiliares— a recursos de esa base donde existan. Se conserva la procedencia original y lo sustituido; no se inventan equivalencias por parecido del nombre. Las renovaciones de la base exigen revisar equivalencias y precios sin alterar silenciosamente un presupuesto cerrado.

Estos son criterios de evaluación y solicitudes propuestas, no conclusiones sobre una versión que no se ha podido abrir.

## 6. ¿Un micro-paquete común?

**No adoptaría ahora el paquete amplio que propone Google.** Mezcla formatos, validación, operaciones de edición y tablas normativas con ritmos y responsabilidades diferentes. Introducirlo sin revisar el reparto crearía otra dependencia que los tres instaladores tendrían que mantener.

Tampoco considero que la mera repetición de lectores pruebe un error de arquitectura: cada aplicación independiente necesita validar sus entradas. Lo preocupante es que dos implementaciones asignen distinto significado a los mismos datos, o que dos programas mantengan como propia la misma cifra calculada.

Recomendación por etapas:

- **Primero:** contratos y un corpus común de pruebas sintéticas con resultados esperados versionados. Cada lector prueba el mismo material sin importar código de los otros repositorios. El productor mantiene el contrato; cada consumidor mantiene su validación.
- **Después, con MEDICIONES contrastado:** decidir si un paquete pequeño de formatos reduce mantenimiento real. Si se aprueba, limitarlo a codificación/lectura de formatos y defensas de entrada, con versión fijada, GPL-3.0-or-later, pruebas, sin UI ni anfitriones y distribuido dentro de cada instalador para funcionar sin red. No contendría el cálculo del CTE, los criterios de medición ni los textos del proyecto.
- Los esquemas y datos de referencia deben tener dueño, versión, procedencia y huella. Eso no exige un import Python compartido ni usar automáticamente la última tabla disponible en proyectos anteriores.

La regla vigente prohíbe importar código entre programas. Este estudio **no introduce una excepción**: un paquete común sería una decisión posterior del propietario y exigiría actualizar las reglas desde cada programa responsable.

## 7. Cómo aliviar ARQBIM sin perder independencia

1. Conservar en ARQBIM el modelo, las vistas, la identidad y el cálculo técnico que depende de su geometría.
2. Dejar los precios, descomposiciones, adaptación a la base extremeña y presupuesto en MEDICIONES. En ARQBIM bastan la asignación y la referencia de partida que viajan en `ARQ_Partidas`; no se añade `PartNN_Cantidad`.
3. Mantener de momento MEDICIONESARQ como exportación transitoria sin valorar. Antes de retirarla, contrastar varias tipologías y criterios de medición, además de un proyecto real autorizado. Comparar por identidad, función y unidad; no solo por total de archivo.
4. Llevar agentes, datos administrativos, urbanismo documental y redacción a MEMORIAS. ARQBIM conserva únicamente los datos de emplazamiento y parámetros que necesita para calcular. No convertir `.arqexp` en una copia de las tres bases de datos.
5. Dentro de ARQBIM, separar dependencias y cargar las herramientas pesadas cuando se necesiten. Los perfiles deciden qué se ofrece; no cambian el modelo. El bloque C en curso y las lecturas por orden de D contribuyen a ello sin trasladar el dueño del CTE.

La independencia de ARQBIM como editor/modelador no obliga a convertirlo también en un programa completo de presupuestos o de redacción. Si el propietario quiere conservar una exportación básica BC3 permanente, habrá que decidirla expresamente al resolver la transición pendiente del plan.

## 8. Secuencia propuesta y aceptación

**Paso 1. Cerrar discrepancias de intercambio.** M-01 a M-05; obtener y contrastar MEDICIONES; comprobar las lecturas acotadas de la propuesta ARQBIM. Cada responsable corrige su código con un caso que falle antes.

**Paso 2. Completar el recorrido conjunto.** MEMORIAS consume las ampliaciones actuales del expediente. MEDICIONES propone el contrato de resumen de presupuesto: revisión de esquema, huella del BC3, capítulos y cifras declaradas, criterio, estado de comprobación y motivos de ausencias. MEMORIAS usa ese resultado sin volver a calcularlo. La forma definitiva corresponde a MEDICIONES y requiere acuerdo.

**Paso 3. Probar autonomía y combinación.** Tres recorridos separados sin los otros programas instalados, y uno conjunto sobre los mismos archivos sintéticos. Probar actualización y retirada de cada fuente, bloques retocados por el técnico, cambio de ruta sin cambio de contenido, identidad IFC estable y datos nulos. En el contraste BC3 los decimales proceden de `~K`; los redondeos exigidos por el formato se aplican solo en su ámbito, sin modificar la geometría del IFC.

**Paso 4. Decidir qué se retira y qué se comparte.** Solo después de comprobar equivalencia y procedencia, resolver las tres transiciones del §6 del plan vigente. No retirar funciones autónomas ni crear una librería común como efecto lateral de una auditoría.

### Decisiones que este estudio deja abiertas

- Acceso y commit de MEDICIONES para completar la evaluación real de los tres.
- Contrato definitivo del resumen de presupuesto y precedencia sobre el lector autónomo de MEMORIAS.
- Alcance permanente de MEDICIONESARQ.
- Posible librería de formatos, tras demostrar que compensa su mantenimiento.

El objetivo es que cada programa pueda resolver su encargo y que, al trabajar juntos, **cada dato se introduzca o calcule una vez y conserve su autoridad, origen y vigencia**.
