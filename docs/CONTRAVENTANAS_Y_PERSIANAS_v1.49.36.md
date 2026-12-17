# v1.49.36-dev: contraventanas y persianas, apertura sobre dibujos y nombres en el IFC

17-12-2026. Base: v1.49.35-dev. Encargo del propietario, a partir del estudio de facilidad de uso y de su prueba del IFC en un visor.

## Qué se ha hecho

| Función | Dónde | Antes |
| --- | --- | --- |
| Contraventana, mallorquina y persiana | Ficha de `CARPINTERIA` y `PROPIEDADESARQ` | Solo un dato térmico, sin dibujo |
| Apertura sobre dibujos | Ficha de carpintería | Una lista de palabras |
| Nombres en el IFC | `EXPORTARBIM` | «Muro», «Puerta», «Ventana» y, en los recintos, solo el número |

La protección se guarda en la carpintería. De ese dato salen la planta, los alzados, los sólidos, el IFC, la medición, la marca
de la memoria y el dato del DB-HE 1.

## Decisiones

- **Elemento propio en el IFC.** IFC4 tiene la clase `IfcShadingDevice`, tipo `SHUTTER`, para contraventanas y persianas.
  Así se pueden ocultar, contar y medir sin la ventana.
- **Abierta o cerrada no separa tipos** en la memoria ni en la medición: es la misma pieza.
- **El nombre del recinto lleva el número y el nombre.** IFC reserva `LongName` para el nombre completo, y se conserva, pero muchos
  visores solo enseñan `Name`.
- **Las lamas son un solo sólido** por hoja, con la cara en diente de sierra.

## Defecto encontrado y corregido

- La ficha de carpintería medía 1.200 píxeles de alto y no cabía en una pantalla corriente. Ahora la columna de datos se desplaza.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6027 correctas, 0 fallos, 6 omitidas.
- 1.872 combinaciones de carpintería, cara, bisagra, ajuste, tapajuntas y protección: sólidos cerrados, volumen exacto y ningún
  solape con el muro, el cerco, la manilla ni el alféizar.
- IFC sin errores de esquema ni de reglas, con cada volumen y posición contrastados con IfcOpenShell.
- Importación en IngeTrazo, guardado en IGZ e IFC exportado desde allí con sus `IfcShadingDevice`.
- Un dibujo hecho con la v1.49.35 da el mismo modelo, salvo los nombres: mismos identificadores, medidas y sólidos.
- Recorrido en la ventana real de IngeCAD 0.8.0 (Linux): elegir los dibujos, colocar, deshacer, memoria, alzados, guardar y abrir.

## Qué falta

- Probar la ficha a mano en Windows.
- Contraventanas en muros curvos.
- Fijos laterales y montante superior, hojas plegables, pivotantes y de garaje.
- Toldos, lamas orientables y barandillas de balconera ligadas a la ventana.
