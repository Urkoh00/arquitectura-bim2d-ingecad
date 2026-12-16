# v1.49.32-dev: iluminación, agua caliente y generación eléctrica

16-12-2026. Base: v1.49.31-dev. Encargo del propietario: cuarta etapa del plan de incorporación del módulo v4.6,
con el DB-HE 3, 4 y 5.

| Contenido | Dónde |
| --- | --- |
| HE 3: VEEI, potencia, control y luz natural | `iluminacion_he3.py`, orden `ILUMINACIONARQ` |
| HE 4: demanda (Anejos F y G) y contribución renovable | `acs_he4.py`, `DATOSCTE` |
| HE 5: potencia mínima | `fotovoltaica_he5.py`, `DATOSCTE` |

## Fuentes

DB-HE (articulado de 14-06-2022, comentarios de 22-12-2023), del PDF oficial aportado por el propietario: páginas
25 a 36, 48 y 49, y 56 a 59. Ninguna cifra procede del módulo v4.6, que tenía mal tres límites de VEEI (garajes, almacenes
y cocinas, y museos).

## Decisiones

- **El uso de cada recinto es su etiqueta HE 3**, la que ya tenía la ficha del recinto. Solo se deducen el garaje y las zonas comunes de un edificio de viviendas. Los demás quedan «PENDIENTE».
- **Superficie iluminada:** la útil del recinto.
- **Más de 600 lux:** rige 2,5 W/m² por cada 100 lux, sea cual sea el uso.
- **Potencia:** se suman los recintos de cada fila de la tabla 3.2, porque la norma la fija para el total.
- **Presencia o pulsador fuera de una zona de uso esporádico:** «REVISAR». La lista de la norma acaba en «etc.».
- **Luz natural:** se calcula el caso más desfavorable, con todo el hueco de vidrio y T = 1. Si ni así se pasa de 0,11, no se exige. Si se pasa, sale «REVISAR» hasta que el técnico declare lo que haya comprobado.
- **Seis dormitorios:** 7 personas. La tabla a del Anejo F da 6 en la columna «6» y 7 en la columna «≥6»; se toma la mayor.
- **Contribución renovable:** la que describen los comentarios del 3.1. Bomba de calor, 1 − 1/SCOPdhw de lo que cubre, y nada si no llega al mínimo. Biomasa o red de distrito, su fracción de energía primaria renovable, que declara el técnico.
- **Pérdidas sin declarar:** no se da por excluida una demanda que pueda pasar de 100 l/d.
- **HE 5 con viviendas y otros usos:** la norma no dice cómo repartir el factor. Se calculan los dos extremos y, si el resultado depende de ello, sale «REVISAR».
- **Cubierta no transitable sin declarar:** basta con llegar a la potencia que da la superficie construida, que nunca es menor que la exigida.
- **Edificio existente:** un incumplimiento sale «REVISAR», porque la exigencia depende del alcance de la obra.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5808 correctas, 6 omitidas, 0 fallos.
- `scripts/comprobar_fuentes.py` con los cinco PDF oficiales: las 95 entradas registradas coinciden.
- Casos en el límite exacto de cada exigencia, y los dos ejemplos de bomba de calor de los comentarios (71,4 y 35,7 %).
- Las 52 filas del Anejo G se generaron desde el PDF y cubren las mismas provincias que la tabla de zonas climáticas.
- Recorrido completo desde el ZIP: torre con oficina y tres viviendas, junto al origen y girada 27,3° en UTM, con el mismo
  resultado; guardar y reabrir, e IFC sin errores.

## Qué no se ha comprobado

- Las órdenes nuevas, a mano en Windows.
- Los resultados, frente a otro programa.
- El cálculo luminotécnico, el reparto mensual de la demanda entre sistemas y la producción fotovoltaica: el plugin no los hace.
- Piscinas climatizadas, calor residual y lucernarios.
