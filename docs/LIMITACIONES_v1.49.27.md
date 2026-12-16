# v1.49.27-dev: limitaciones resueltas, fuentes y pruebas

16-12-2026. Base: v1.49.26-dev. Encargo del propietario: retirar las órdenes heredadas que no
intervienen en el plugin y resolver las limitaciones conocidas del manual.

## Qué se ha hecho con cada limitación

| Limitación de la 1.49.26 | Solución | Dónde |
| --- | --- | --- |
| Seis órdenes heredadas sin terminar | Retiradas del código, el menú, la ayuda y las pruebas. Ninguna otra función las usaba | `legacy_tools.py`, `legacy_support.py` |
| Condensaciones solo en enero | Clima de los doce meses y balance anual de condensación y evaporación | `clima_mensual.py`, `higrotermia.py` |
| Sin círculo inscrito | Mayor círculo libre, fuera de barridos, escaleras y muebles | `geom/circulo.py` |
| Sin superficie construida | Norma 11.3 del RD 1020/1993, por planta | `superficie_construida.py` |
| La escalera no se descontaba de la útil | Se descuentan escalera y huecos de forjado en rótulo, cuadro, contrato y reimportación | `huecos_planta.py` |
| Particiones entre viviendas o con zonas comunes | Tabla 3.2 del DB-HE 1, con las unidades de UNIDADUSO | `particiones_he.py` |
| n50 | Método del Anejo H, sin ensayo | `he_global.n50` |
| DB-SI | Sector, separaciones, ocupación, recorridos, escaleras y puertas | `incendio_si.py` |
| DB-HS 3 | Caudales (VENTILACIONARQ), aberturas y ventilación complementaria | `ventilacion_hs3.py` |
| DB-SUA 9 | Itinerario en zonas comunes y viviendas accesibles | `accesibilidad_sua9.py` |
| Muebles delante de ventanas | Franja reservada según el antepecho | `ventanas_recinto.py` |
| COTAMUROS no seguía a los muros | Cadenas ligadas, en el mismo paso de Deshacer | `cotas_asociadas.py` |
| GML sin enclaves | Enclaves dibujados, descontados, validados y escritos como `gml:interior` | `parcelario.py` |

Se ha añadido además la habitabilidad de Extremadura (`habitabilidad.py`), porque de ella sale la
exigencia del círculo.

## Fuentes

- DB-HE 1: tablas 3.1.3.b y 3.2; Anejo H (n50).
- DA DB-HE/2: condiciones interiores, clima (tabla C.1) y balance anual.
- DB-HS 3: tablas 2.1, 2.2 y 4.1; apartados 3.1.1 y 4.4.
- DB-SI 1: tablas 1.1, 1.2, 2.1 y 2.2. DB-SI 3: tablas 2.1, 3.1, 4.1 y 5.1.
- DB-SUA 9 y Anejo A del DB-SUA.
- Decreto 10/2019, de 12 de febrero, de la Junta de Extremadura: Anexo I.
- Real Decreto 1020/1993: norma 11.3.

El umbral de ascensor del DB-SUA 9 (más de dos plantas o más de doce viviendas) se usa solo para
avisar con «REVISAR».

## Decisiones que conviene conocer

- **Lo que no está en el modelo no se da por cumplido.** La resistencia al fuego y los ascensores
  salen «REVISAR»; un recinto sin asignar o un hueco sin clase, «PENDIENTE».
- **La unidad de uso se declara.** Deducirla de las puertas fallaría en cuanto una vivienda tuviera
  dos accesos o un local comunicara con el portal.
- **Los caudales se adoptan.** El panel no aprueba una propuesta que el proyecto no ha hecho suya.
- **Las cotas cambiadas a mano se respetan.** Una cota cuyos puntos ya no son los de la planta deja
  de seguirla; una borrada no vuelve.
- **La habitabilidad es una tabla por comunidad autónoma.** Hoy solo contiene Extremadura.

## Comprobaciones

- Balance anual: 120 composiciones al azar frente a un cálculo independiente, con error relativo
  menor que 1e-9.
- Clima: las 52 capitales, cotejadas con el documento oficial.
- Escalera, superficie construida, círculo, recorridos, separaciones, cotas y enclaves: cada caso,
  junto al origen y girado 27,3° en coordenadas UTM, con el mismo resultado.
- Muebles: las pruebas fallan con el código de la 1.49.26 y pasan con este.
- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5359 correctas, 6 omitidas, 0 fallos.
- Recorrido completo desde el ZIP: bloque de cuatro viviendas en dos plantas, amueblado, acotado y
  con un tabique movido después de acotar. Exportado, importado y reimportado en IngeTrazo 0.6.5.1
  sin avisos de error, y con 0 errores de esquema y de reglas en su IFC.

## Qué no se ha comprobado

- Las órdenes nuevas se han ensayado con el IngeCAD real sin pantalla, no a mano en Windows.
- El GML con enclaves se ha validado leyéndolo con el propio plugin, no en la Sede del Catastro.
- Los resultados del CTE no se han contrastado con un programa reconocido.
- El IFC conserva las limitaciones de IngeTrazo 0.6.5.1 que recoge el manual.
