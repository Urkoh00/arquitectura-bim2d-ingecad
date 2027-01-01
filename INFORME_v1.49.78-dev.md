# Informe de ARQBIM-CTEX v1.49.78-dev

01-01-2027 · Rama `codex/v1.49.78-dev`, base `f279b61b11998617a5a2c12fcd7753e6b1abf65b`.
Para revisión e integración de CLAUDEM, sin fusionar.

## Estado

F está implementado y supera las pruebas locales. La aceptación completa Windows/Linux
está pendiente. D y E todavía no se han modificado; se desarrollan después de F.
Las reglas comunes v1.2 y las zonas reservadas se conservan.

## F.1. Huella del modelo en el IFC directo

EXPORTARBIM y `exchange.write` llaman a `expediente.huella(dibujo)`, la misma
función de EXPEDIENTEARQ. El escritor recibe ese valor explícitamente y añade
`ARQ_Origen` a IfcProject: HuellaModelo, Generador y EsquemaExpediente. No hay
fechas ni rutas en el conjunto. Se añade al final: las referencias STEP previas
permanecen intactas. No cambia el `.arqbim` ni su versión de contrato.

Primero se reprodujo el fallo por ausencia de ARQ_Origen. Después pasan nueve
casos específicos: orden y API para vivienda, DB-HR y seis plantas; repetición,
edición con conservación de GlobalId, escritor de contrato con fecha fija y
comparación del `.arqbim`. El prefijo de entidades STEP previo al conjunto nuevo
coincide byte a byte; introducir la procedencia no renumera la geometría.
Los dos casos de seis plantas pasan también con reglas EXPRESS activadas.

| Modelo del juego | Huella del expediente | Huella del IFC |
| --- | --- | --- |
| 01_vivienda | `27fbeac6a60969cea04aa12d2245cd5bab5acdf794d985b23016d3541826f870` | Igual, comprobado por el lector IFC |
| 02_edificio_dbhr | `dd99d09dcff0c84ca6ebdd1ad2e758b03f060e6b78e85c5045e14d96135bb895` | Igual, comprobado por el lector IFC |
| 03_unidades_m | `1f5a00674bbd66ee93d64b77c5a4be750a5e88ebc65ebe9831de1465e71062af` | Igual, comprobado por el lector IFC |
| 04_unidades_mm | `bb87af4c40e451ff20c9f455d05d8453704eb9e3fde1e5ee7cc92c315d0545ae` | Igual, comprobado por el lector IFC |
| 06_sin_funcion | `27fbeac6a60969cea04aa12d2245cd5bab5acdf794d985b23016d3541826f870` | Igual, comprobado por el lector IFC |

El escritor de bajo nivel puede recibir un contrato sin el dibujo. En ese caso
se le aporta `huella_modelo`: no deriva una segunda huella de los sólidos ni
inventa una procedencia. La API de documento lo hace automáticamente.

## F.2. Juego común de datos de prueba

`docs/juego_comun/` contiene once casos inventados, 823.712 bytes en total:
vivienda y DB-HR con ARQ_Partidas; la misma caja en m/mm; nulos frente a ceros;
una asignación sin función; PENDIENTE y NO COMPROBADO; claves duplicadas, NaN,
JSON truncado y una entrada gzip con salida mayor que 1 MiB. No hay proyectos reales.

Cada caso tiene ESPERADO.json y cada fichero está identificado por SHA-256.
Los casos que solo contrastan un dato reutilizan los ficheros de otro por ruta
relativa: se copia toda la carpeta. No se comparte código. Las cantidades son
geométricas, por GlobalId y función; no se calculan cantidades de presupuesto.

El generador fija semilla, fecha y versión de ensayo. No sobrescribe salidas
existentes. El gzip no incorpora nombre, fecha ni identificador de sistema
operativo. La prueba regenera en otra carpeta y compara cada byte. Git conserva
los bytes mediante `.gitattributes`. No se modifica ninguna referencia previa.

Las quince pruebas del juego pasan: cada caso se lee con nuestros lectores
estrictos y validadores, el IFC se comprueba con IfcOpenShell/EXPRESS, la ausencia
de función queda sin medir y las superficies coinciden con el valor analítico.
La caja de 6 × 4 m y muros de 0,25 m tiene 21,5625 m² útiles y 26,5625 m²
construidos. m/mm conservan identidades, cantidades y superficies exactamente.
El criterio de rechazo puede tener otro mensaje en otro programa; se mantiene
el motivo, no la redacción de la excepción.

## D. Rendimiento pendiente

La línea de partida del informe v1.49.77 se conserva. No se atribuye aún ninguna
mejora a este trabajo. Se medirán las mismas operaciones y se contrastarán sus
salidas antes y después; ARQ_Origen es la única diferencia de contrato autorizada.

| Orden | Antes, 6 plantas (s) | Antes, 12 plantas (s) | Después |
| --- | ---: | ---: | --- |
| Regenerar | 4,119940119 | 9,968073501 | Pendiente |
| CUMPLIMIENTOCTE | 19,455852644 | 39,743790687 | Pendiente |
| EXPEDIENTEARQ | 23,879616245 | 46,503925180 | Pendiente |
| Mediciones | 14,026093643 | 24,583855259 | Pendiente |
| IFC | 13,421227590 | 26,303464843 | Pendiente |
| IGZ | 29,548364562 | 52,328700887 | Pendiente |
| Vistas | 14,630736580 | 26,843202475 | Pendiente |
| Validar | 15,285366528 | 28,244300921 | Pendiente |

## E. Mantenibilidad pendiente

Contextos de firmas largas, guía vigente e historial, limpieza de los módulos
citados, huella topológica y tope de miniaturas. Curvas3D solo se estudia.
No se han iniciado ni se presentan como resueltos.

## Guardas

El inventario inicial permanece inmutable. Tras F quedan cero dependencias hacia
capas superiores y cero excepciones de lectura externa; las tres llamadas privadas
reservadas y las doce firmas largas se mantienen, pendientes de los bloques D/E.
La comprobación final de las guardas y la matriz completa se registrarán al cierre.
