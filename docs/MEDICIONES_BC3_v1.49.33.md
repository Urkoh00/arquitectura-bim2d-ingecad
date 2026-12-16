# v1.49.33-dev: mediciones en BC3

16-12-2026. Base: v1.49.32-dev. Encargo del propietario: quinta etapa del plan de incorporación del módulo v4.6, con
las mediciones en formato BC3, sin precios, y con la base de precios oficial de su comunidad como referencia.

| Contenido | Dónde |
| --- | --- |
| Lectura, búsqueda y escritura FIEBDC-3 | `bc3.py` |
| Medición del modelo y asignación de partidas | `mediciones.py` |
| Ficha y línea de órdenes | `mediciones_tools.py`, orden `MEDICIONESARQ` |

## Fuentes

El formato FIEBDC-3/2020 se ha contrastado con la base que aportó el propietario: 60 944 conceptos, de ellos 24 190
unidades de obra. Esa base no se incluye ni en el plugin ni en las pruebas. Nada procede del módulo v4.6.

## Decisiones

- **Sin precios.** Los pone el programa de presupuestos al cargar la misma base.
- **Se mide el contrato del modelo**, el mismo que va a IngeTrazo y al IFC. Los acabados salen de los recintos.
- **Longitud de un muro:** su huella resuelta entre su espesor. En una esquina, ningún muro cuenta la parte del otro.
- **Huecos:** manda el texto de la partida. Si no lo dice o no se entiende, rige el valor general, que empieza en cero.
- **Nicho de armario:** quita volumen, no superficie.
- **Partida de la base:** es un concepto con descomposición dentro de un capítulo. Los precios simples no se ofrecen.
- **Capítulo:** el primer nivel de la base, o el segundo si el primero es una sola letra.
- **Sin partida:** el elemento sale con un código propio que no cambia mientras no cambie su tipo.
- **Reforma:** lo existente no se mide y lo derribado va a Demoliciones.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5858 correctas, 6 omitidas, 0 fallos.
- La superficie neta de los muros coincide con la del contrato, también en muros curvos y con los tres tipos de armario.
- Un edificio junto al origen y el mismo girado en UTM dan las mismas mediciones.
- El BC3 escrito se vuelve a leer y cada total es la suma de sus líneas.
- Con la base real: lectura en medio segundo, búsqueda, asignación y exportación. De sus partidas en m² y m³, unas 2000 dicen
  cómo se descuentan los huecos y se aplican; dos usan porcentajes y quedan con el valor general.

- Recorrido completo desde el ZIP con una torre de cuatro plantas: guardar, reabrir, medir con la base real y pasar a IngeTrazo.
  El IFC sale sin errores de validación.

## Límite conocido

Cada línea lleva el identificador del elemento en el `.arqbim`. El IFC de IngeTrazo 0.6.5.1 escribe otros: en el recorrido
no coincide ninguno de los 62. La medición no se puede enlazar todavía con ese IFC.

## Qué no se ha comprobado

- Abrir el BC3 con un programa de presupuestos comercial. Conviene hacerlo con un proyecto pequeño antes de fiarse.
- Las órdenes nuevas, a mano en Windows.
- Lo que no está en el modelo: tierras, cimentación, instalaciones, ayudas y medios auxiliares.
