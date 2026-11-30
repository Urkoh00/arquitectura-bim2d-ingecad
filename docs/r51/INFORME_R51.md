# R51 — segunda pasada de siete piezas físicas

30-11-2026. Propuesta para revisión e integración de Claude sobre el ZIP
**Arquitectura v1.48.51-dev** aportado por el propietario. No se reaplica R49
ni R50: sus cambios ya están en esta base. No se modifica la versión oficial.

## Resultado modelado

| Pieza | Detalle físico añadido | Vértices del símbolo | Caras del sólido |
|---|---|---:|---:|
| Plato de ducha | Borde, cuatro pendientes planas continuas, fondo de sumidero y tres barras de rejilla | 48 | 58 |
| Panel de ducha | Columna, rociador superior, mando y palanca salientes | 16 | 29 |
| Mampara | Cuatro perfiles de marco y vidrio de espesor real, separado por una junta | 20 | 26 |
| Unidad interior de climatización | Dos chaflanes frontales y tres lamas inferiores de impulsión | 22 | 35 |
| Cuadro eléctrico | Puerta rehundida, tirador y bisagra en relieve | 32 | 46 |
| Caja de contadores | Puerta de registro, tirador y tres lamas con separaciones físicas | 52 | 83 |
| Electrodoméstico genérico | Puerta con junta y tirador discreto, sin mandos ni ojo circular | 12 | 22 |

Se detallan las siete piezas. El electrodoméstico mantiene su función genérica:
no se le asigna el aspecto de una lavadora, un horno ni un producto concreto.
No se añade un rociador al plato: pertenece al panel de ducha ya modelado.
Las ranuras de ventilación del contador son un relieve esquemático con fondo;
no representan un cálculo de ventilación ni un equipo apto para fabricación.

No se añaden curvas, referencias comerciales, modelos o dependencias ajenas.
El plato conserva sus 0,06 m de altura predeterminada. El resto de dimensiones,
nombres, clases declaradas y parámetros de catálogo coinciden con la base.

## Una sola geometría

`muebles_detalle3d.py` define perfiles y cotas de los siete diseños. La planta
consume esos perfiles. El sólido usa `geom/solido_afin.py`, que ya existe en el
plugin, para obtener una frontera cerrada sin caras interiores. No se escribe
otro motor de unión. El cálculo se realiza en coordenadas locales; después se
aplican posición, giro, reflexión y cota. Así los recortes de detalles estrechos
no dependen de la precisión de unas coordenadas geográficas grandes.

La pendiente del plato es real, no una textura ni una sucesión de escalones:
las cuatro celdas tienen un techo afín. Las alturas por vértice son un descriptor
interno transitorio, que se escala junto con la pieza. No pasan a los datos del
INSERT ni añaden campos al contrato. La prueba del plato contrasta el volumen
con la integral analítica del vaciado y el material de las rejillas.

Las miniaturas y los alzados/secciones reutilizan `muebles_vistas` y el mismo
sólido, sin un dibujo frontal independiente. El [atlas](ATLAS_R51_ANTES_DESPUES.png) muestra antes/después,
planta, alzado, sección y la miniatura real con el aspa roja de inserción.

## Conservación de la biblioteca y del contrato

La comparación contra una instantánea del ZIP verifica las 91 definiciones.
Las otras **70 piezas físicas y 14 ayudas 2D** conservan exactamente sus trazos,
piezas, caras y cantidades. Solo cambian las siete geometrías previstas.

Se conservan `punto_insercion="superior_izquierda"` y `base=0`: esquina
posterior izquierda de la huella sobre el suelo. La inserción y su relación con
la planta siguen siendo las de R49. Los recubrimientos, muros, pilares,
carpinterías y demás categorías no se modifican.

El contrato mantiene su estructura. La intención IFC específica permanece en
los datos; el escritor vigente recibe el mismo `IfcBuildingElementProxy`
explícito que recibía antes. R51 no amplía las clases admitidas ni presenta el
IFC experimental como certificado. La selección de perfiles no altera el modelo.

## Validación y límites

**Batería completa: 3412 correctas, 5 omitidas, 0 fallos y 0 errores.**
Los resultados finales figuran en `PRUEBAS_R51.md`, con los logs y XML.
Se comprueban estanqueidad por incidencia de aristas, volumen positivo, volumen
analítico, presupuesto de símbolos, vistas, escala, giro/reflexión geométrica,
coordenadas alejadas, plantas, persistencia DXF e identidad al Deshacer/Rehacer
inserciones y ediciones de desplazamiento, giro y escala.

La cadena de la biblioteca completa dibuja 91 símbolos y exporta 77 objetos
físicos: IGZ releído, 77 proxies explícitos, volúmenes contrastados y cero
errores EXPRESS. También se recorren las siete fichas en una ventana real de
IngeCAD y se muestran sus sólidos en IngeTrazo 0.6.4.2 con OpenGL.

**Reserva previa encontrada:** después de SIMETRÍA → Deshacer, el INSERT y sus
metadatos se restauran, pero el marco leído al exportar puede seguir reflejado.
Se reproduce tanto en v1.48.51 original como en esta propuesta y también con
`mesa_centro`, ajena a R51. No se corrige un lector global que afecta a las
otras piezas dentro de un encargo limitado a siete detalles. Véase
`INCIDENCIAS_R51.md` y el reproductor independiente. Esta reserva no queda
resuelta por pasar la batería ni se oculta como una prueba omitida.

La ejecución se realiza en Linux con IngeCAD 0.8.0 e IngeTrazo 0.6.4.2.
No se ensayan publicaciones anteriores, Windows real ni receptores de cálculo.
No se modifica ningún anfitrión ni se crean PR, incidencias o comunicaciones.
