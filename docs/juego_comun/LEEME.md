# Juego común IFC y arqexp, versión 1

Datos enteramente inventados, GPL-3.0-or-later. Los mantiene ARQBIM-CTEX,
dueño del modelo, del IFC directo y del expediente. No hay proyectos reales.

## Uso en MEDICIONES-CTEX y MEMORIAS-CTEX

1. Copie toda esta carpeta como datos de prueba, sin cambiar sus bytes.
2. Conserve los bytes en Git: `ruta/al/juego_comun/** -text`.
3. Recorra los `ESPERADO.json` con su lector y validador propios.
4. Si hay una discrepancia, corrija el lector o solicite revisar el caso al dueño.
   No regenere los datos para que pase una prueba. No copie el generador ni
   importe código de otro programa.

Cada caso dice qué comprueba, si se lee o se rechaza y el SHA-256 de sus
ficheros. Las rutas se resuelven desde su ESPERADO.json; algunos casos reutilizan
los datos de otro para que el conjunto ocupe menos de 1 MiB. Copie la carpeta entera.

## Casos

| Caso | Qué comprueba |
| --- | --- |
| 01_vivienda | Vivienda reproducible con ARQ_Partidas y expediente |
| 02_edificio_dbhr | Edificio de dos plantas, cuatro viviendas, unidades y estados DB-HR |
| 03_unidades_m | Caja de 6 por 4 m, muro de 0,25 m y recinto interior de 21,5625 m² |
| 04_unidades_mm | La misma caja, dibujada en mm y convertida a metros por el productor |
| 05_ausencias_y_cero | Tabla de alturas desconocida con motivo frente a cota cero declarada |
| 06_sin_funcion | IFC válido con una función de partida retirada deliberadamente: no se mide esa asignación |
| 07_estados_no_cumplidos | PENDIENTE y NO COMPROBADO no se presentan como cumplimiento |
| 08_claves_repetidas | JSON con clave duplicada: rechazar |
| 09_nan | JSON con NaN: rechazar |
| 10_truncado | JSON truncado: rechazar |
| 11_tamano_excedido | gzip pequeño cuya salida supera 1 MiB: rechazo acotado antes de analizar JSON |

Los IFC están en metros. Las unidades de origen se declaran en los casos 03 y
04. Se comparan identidades, cantidades y superficies; no se exige que las
huellas de dos dibujos expresados de forma distinta sean iguales. En cada caso
la HuellaModelo del IFC sí debe ser exactamente la del expediente correspondiente.

`elementos` contiene cantidades geométricas por GlobalId y asignaciones por
función. No contiene cantidades de presupuesto: las calcula MEDICIONES-CTEX.
Un dato ausente es null con su motivo; cero es un dato y se conserva. Si falta
la función, no se deduce de la clase IFC, de la superficie ni del código.
En el caso 06 el defecto es deliberado y no procede de una exportación normal.

`superficies` y `estados` son los datos del dueño; no se sustituyen por otro
cálculo. Las cantidades se comprueban además con los validadores y pruebas
analíticas del exportador. La caja de unidades tiene un resultado analítico:
(6 - 0,25) × (4 - 0,25) = 21,5625 m² útiles interiores.

Los errores `contiene` indican el mensaje del lector de ARQBIM; otro lector
puede redactarlo de otra forma, pero debe rechazar por el mismo motivo y sin
interrumpir el programa. El gzip se lee con tope de salida de 1 MiB, sin
descomprimirlo entero previamente.

## Regeneración por el dueño

`python scripts/generar_juego_comun.py --ingecad /ruta/a/ingecad --salida /tmp/juego`

El generador fija semilla, fecha y versión de ensayo 1.49.78-dev; esta última
es un dato de entrada del banco, para que cambiar la versión del programa no
reescriba las referencias. Usa las fábricas del modelo y sus exportadores.
Las pruebas regeneran en otra carpeta y comparan todos los bytes. Nunca
regeneran esta carpeta. No se modifican las referencias de las versiones previas.
