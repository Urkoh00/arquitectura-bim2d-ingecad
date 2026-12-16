# v1.49.31-dev: aguas residuales

16-12-2026. Base: v1.49.30-dev. Encargo del propietario: tercera etapa del plan de incorporación del
módulo v4.6, con las aguas residuales del DB-HS 5 a partir de los sanitarios del dibujo.

| Contenido | Dónde |
| --- | --- |
| Tablas 4.1, 4.3 a 4.5 y 4.9 a 4.11 | `saneamiento_hs5.py` |
| Bajante BIM (`IfcPipeSegment`) | `bajantes.py`, orden `BAJANTEARQ` |
| Desagües, bajantes, ventilación y colector en el panel | `saneamiento_cte.py`, `DATOSCTE` |

## Fuentes

DB-HS (articulado de 14-06-2022, comentarios de 12-02-2025), del PDF oficial aportado por el propietario,
páginas 121 a 130. Ninguna cifra procede del módulo v4.6. La tabla 4.10 se leyó por la posición de cada
número en la página, porque el texto extraído no conserva sus columnas.

## Decisiones

- **Las bajantes se dibujan.** Sin ellas no se puede medir la distancia a los aparatos ni repartir las unidades de desagüe.
- **Reparto:** cada cuarto va entero a la bajante más cercana de su planta, medida desde el inodoro o, si no hay, desde el centro de sus aparatos.
- **Uso privado:** solo las unidades marcadas como vivienda. Lo demás, uso público, que pide más.
- **Baño o aseo completo:** en uso privado no pasa de las unidades que la tabla 4.1 da al cuarto completo, aunque la suma de sus aparatos sea mayor. Solo si no hay ningún aparato repetido.
- **Ramales:** columna del 2 % de la tabla 4.3, la menor de las pendientes que fija el apartado 3.3.1.2. Con inodoro, 110 mm: la tabla no tiene 100.
- **UD por ramal de la tabla 4.4:** se calcula como si todos los cuartos de una planta compartieran ramal. Si solo cumple con ramales separados, sale «REVISAR».
- **Distancias en línea recta:** «CUMPLE» solo si también cabría un recorrido en escuadra; «INCUMPLE» si ni la recta cabe; entre las dos, «REVISAR».
- **Inodoro a más de 1,00 m:** «REVISAR», porque la norma limita el manguetón cuando no se puede dar al tubo su pendiente.
- **Bote sifónico:** no está en el modelo, así que nunca sale «CUMPLE»; «INCUMPLE» si no hay sitio posible para él.
- **Ventilación:** las plantas son las del edificio. Una bajante está sobredimensionada si su diámetro supera el que pide la tabla 4.4.
- **Válvulas de aireación:** «REVISAR», con el número necesario. La norma las admite por criterio de diseño.
- **La bajante no admite `ESCALA`:** su diámetro es nominal.

## Error corregido

Una cubierta **sin red de pluviales** salía «CUMPLE» en la fila de pluviales. La configuración por defecto la daba
por activada y no se miraba que no recogía nada. Ahora sale «PENDIENTE».

También: al designar el símbolo de un ascensor en una planta superior, `PROPIEDADESARQ` decía que no era del plugin.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5722 correctas, 6 omitidas, 0 fallos.
- `scripts/comprobar_fuentes.py` con los cinco PDF oficiales: las 77 tablas registradas coinciden.
- Cada tabla nueva tiene pruebas con casos que cumplen, que no cumplen y en el límite exacto.
- Torre de una vivienda por planta junto al origen y girada 27,3° en coordenadas UTM, con el mismo resultado.
- Bajante: insertar, deshacer, rehacer, editar, mover, reflejar, cambiar la cota de su planta, símbolo en cada planta y tubo cerrado.
- Recorrido completo desde el ZIP: torre de cuatro plantas con cubierta y pluviales; panel, informe, guardar y reabrir, e
  importación y reimportación en IngeTrazo 0.6.5.1, con 0 errores de esquema y de reglas en el IFC.

## Límite encontrado en IngeTrazo

El IFC escribe la bajante como `IfcPipeSegment`, con su geometría y su nombre, pero sin el tipo `RIGIDSEGMENT` ni los
datos propios. Por eso el diámetro va en el nombre («B1 DN 110»). No se ha comunicado a su programador.

## Qué no se ha comprobado

- Las órdenes nuevas, a mano en Windows.
- Los resultados, frente a otro programa.
- Colectores por tramos, arquetas, registros, acometida, sumideros de garaje y desviaciones de las bajantes.
- Tomas de aire y huecos habitables cerca de la salida de la ventilación.
