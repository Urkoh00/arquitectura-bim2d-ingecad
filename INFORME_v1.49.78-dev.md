# Informe de ARQBIM-CTEX v1.49.78-dev

01-01-2027 · Rama `codex/v1.49.78-dev`, base `f279b61b11998617a5a2c12fcd7753e6b1abf65b`.
Para revisión e integración de CLAUDEM, sin fusionar.

## Estado

F está implementado y supera las pruebas locales. La aceptación completa Windows/Linux
está pendiente. D está implementado y contrastado con el banco de seis y doce plantas. E sigue pendiente.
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

## D. Rendimiento

Código medido: `9072328`. Se usa el mismo banco `scripts/medir_rendimiento.py`,
los mismos DXF sintéticos y tres repeticiones por operación, cada una en otro
proceso. La preparación y apertura quedan fuera del tiempo; la instrumentación
se conserva. No se ejecutan pruebas o renderizados locales durante la medida.
La línea de partida es la publicada en v1.49.77, no una referencia regenerada.
Los JSON originales y los de después conservan las magnitudes sin redondear.

| Orden | Antes 6 plantas (s) | Después 6 (s) | Antes 12 (s) | Después 12 (s) |
| --- | ---: | ---: | ---: | ---: |
| regenerar | 4.119940119 | 3.451525796 | 9.968073501 | 7.194576780 |
| cumplimiento | 19.455852644 | 16.407805275 | 39.743790687 | 32.452082513 |
| expediente | 23.879616245 | 19.060606338 | 46.503925180 | 38.689762979 |
| mediciones | 14.026093643 | 11.088742751 | 24.583855259 | 21.867814237 |
| ifc | 13.421227590 | 10.442728990 | 26.303464843 | 21.609042743 |
| igz | 29.548364562 | 23.941477633 | 52.328700887 | 47.194881239 |
| vistas | 14.630736580 | 11.492995863 | 26.843202474 | 25.438364728 |
| validar | 15.285366528 | 12.493186962 | 28.244300921 | 26.875128931 |

Las ocho huellas de resultados y las ocho de entidades son idénticas en cada
tamaño: `.arqexp`, IFC del banco, BC3, IGZ, comprobaciones, regeneración, vistas
y validación. El banco usa el escritor IFC de contrato, sin procedencia del
DXF; el conjunto ARQ_Origen se contrasta aparte en F.1 por la API de documento.
No se cambia un fichero ni se normalizan cantidades para hacer coincidir las
huellas. Todos los tiempos finales son menores que los de la línea de partida;
son medianas de tres repeticiones, no una garantía de latencia de cualquier proyecto.

### Cambios

- Un ámbito de lectura compartido para exportación, diagnóstico, mediciones y
  acabados, sincronización, contrato de rejillas y reparto de capas. Este último
  solo cambia capas, no el catálogo ni los datos BIM. No se amplía una lectura
  a las fases de escritura de la regeneración.
- `levels.load`, `general_options` y `opening_level` reutilizan las consultas
  dentro del ámbito; entregan copias de resultados mutables. No se guardan
  errores ni quedan consultas entre órdenes o documentos.
- Cubiertas: una validación completa al final, después de preparar las
  identidades. Los lectores externos siguen validando. El aplazamiento interno
  se limita al objeto construido y se retira incluso si falla. El caso con
  estructura y pluviales pasa de trece validaciones a una.
- Un índice conservador de cajas descarta solo candidatos separados y conserva
  el orden original. Se emplea en dominios, solapes y bordes, sin cambiar sumas
  ni tolerancias. Once soluciones completas coinciden byte a byte con la base F;
  SHA-256 `02efe372d53928d00ea4ba1fc6ddfea50ea2af6a1c80088ccc7f2165d689ca20`.
- El emparejado energético busca por recinto, adyacente y elemento, manteniendo
  la cola y el orden de los recortes. La prueba evita la búsqueda global sobre
  cien límites incompatibles y conserva los motivos de límite 2b.
- PILAR indexa los extremos y conserva una lectura de fuentes por revisión.
  MOVERCARP reutiliza su estado geométrico, pero calcula la escala y la cota
  activa con sus valores actuales. Edición, Deshacer y Rehacer invalidan la
  lectura. Solo se conserva una entrada por herramienta.
- Ruido y pluviales usan las entidades del ámbito de lectura. El cambio en
  ruido se limita a ese punto autorizado del bloque D.

Pruebas locales: seis de consultas; cincuenta de integración y guardas; veintiocho
con regeneración del juego y ámbitos, incluidas las lentas; 87 de cubiertas,
índices y energía; 65 de previsualizaciones, pilares, cotas y guardas. Los fallos
iniciales se conservaron antes de introducir las optimizaciones. La matriz
Windows/Linux completa sigue pendiente.

## E. Mantenibilidad pendiente

Contextos de firmas largas, guía vigente e historial, limpieza de los módulos
citados, huella topológica y tope de miniaturas. Curvas3D solo se estudia.
No se han iniciado ni se presentan como resueltos.

## Guardas

El inventario inicial permanece inmutable. Tras F quedan cero dependencias hacia
capas superiores y cero excepciones de lectura externa; las tres llamadas privadas
reservadas y las doce firmas largas se mantienen, pendientes de los bloques D/E.
La comprobación final de las guardas y la matriz completa se registrarán al cierre.
