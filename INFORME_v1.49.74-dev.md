# Informe de ARQBIM-CTEX v1.49.74-dev

29-12-2026 · Propuesta para revisión e integración de Claude. Rama
`codex/v1.49.74-dev`, contra `main`, sin fusionar.

Base de código: `48b9a975bd492af59ee1b6e6a2f312ee3a48bbcb`. La coordinación
aprobada de `main` (`00f99ef`) se incorporó mediante el merge `ce7c0f0`, sin
rebasar ni reescribir la historia publicada. No se modifican los seis módulos
reservados, los anfitriones ni repositorios de otros programas.

## Resultado y aceptación

Los bloques A, B y C están implementados y **la matriz de aceptación termina
sin fallos en las cuatro combinaciones**. Código probado:
`80d9a8d4adaa3175bcfeac5dd3235e72c5acc580`. Los commits posteriores solo añaden
documentación y evidencias; no cambian núcleo, extensión, pruebas, scripts ni CI.

[Ejecución 52611283399 de GitHub Actions](https://github.com/Urkoh00/arquitectura-bim2d-ingecad/actions/runs/52611283399).
Las cifras se han leído de los XML descargados, no deducido del estado del trabajo:

| Sistema | Biblioteca nativa | Batería ordinaria correcta | Contrastes externos omitidos | Cadena IFC correcta | Lentas correctas | Paquete aislado |
|---|---|---:|---:|---:|---:|---|
| Linux | Desactivada | 7024 | 6 | 7 | 13 | Correcto |
| Linux | Compilada y cargada | 7024 | 6 | 7 | 13 | Correcto |
| Windows | Desactivada | 7024 | 6 | 7 | 13 | Correcto |
| Windows | Compilada y cargada | 7024 | 6 | 7 | 13 | Correcto |

No hay omisiones en la cadena IFC obligatoria ni en las pruebas lentas. Las seis
omisiones ordinarias son contrastes opcionales con datos externos: catálogo
instalado, IFC reales del catálogo, JSON limpio del productor de planos, copia
de IngeTrazo con la antigua propuesta R48B, forjados reales del IVE y dibujo
`ARQ_VISTAS_DXF`. No se han aportado esos datos ni modificado otro programa
para activar esos contrastes. Sus casos y motivos exactos están en el resumen.

Cada combinación ejecuta 4634 comparaciones entre botones y palabras escritas,
con cero diferencias: 2672 del censo completo de 180 órdenes, 146 tras designar
y 1816 de rutas guiadas. Se conservan los doce informes de opciones por combinación.
Las dos órdenes añadidas son FICHAENERGIA y su variante escrita; la referencia
histórica no se ha regenerado.

Evidencia permanente: [resumen de aceptación](docs/evidencias_v14974/aceptacion_actions/resumen.json),
cuatro ZIP originales de Actions y su procedencia y SHA-256 en `GITHUB.json`.
Se verificaron los cuatro ZIP contra la huella declarada por GitHub. Así los
XML y recorridos seguirán disponibles cuando caduquen los artefactos a los tres días.

El IFC energético es una opción experimental. La validez de su esquema y la
coherencia geométrica no demuestran importación correcta en un programa de
certificación; se entrega un protocolo para que el propietario lo compruebe.

### Verificación local de cierre

Ejecutada sobre `80d9a8d`, con IngeCAD 0.8.3 e IngeTrazo 0.6.6:

| Linux | Pruebas lentas | Cadena IFC obligatoria | Paquete aislado |
|---|---|---|---|
| Sin biblioteca nativa | 13 correctas, 0 omitidas; 393,825 s | 7 correctas, 0 omitidas; 105,076 s | 76 copias y tres cargas correctas |
| Con biblioteca nativa | 13 correctas, 0 omitidas; 335,049 s | 7 correctas, 0 omitidas; 66,544 s | 76 copias y tres cargas correctas |

Los tiempos son muestras de este entorno. Los XML, registros y resumen están
en [verificación local final](docs/evidencias_v14974/verificacion_local_final/resumen.json).
Las regresiones ordinarias locales se recorrieron por tandas; no se presenta
esa suma como una única ejecución completa. La matriz Actions es la comprobación
completa de las cuatro combinaciones y del recorrido largo de opciones.

La serie de 21 parches de código y documentación hasta `80d9a8d` se aplicó
limpiamente sobre una copia de `00f99ef`. Su árbol Git coincide exactamente con
el de la rama publicada: `aaa1de01072f9c3df25b01b07dcc232a139138c3`. Los cambios
posteriores de informe y evidencias no alteran ese código comprobado.

## A. IngeCAD 0.8.3

Anclaje ensayado: `v0.8.3`, commit
`383536be9f1b76920c63a2e69fb69c52da5f1dd9`; IngeTrazo `v0.6.6`. La 0.8.2.1
permanece como anterior admitida en el adaptador, sin volver a ensayarla ni
añadir rutas de compatibilidad. La biblioteca Rust ABI 5 es opcional: las
pruebas exigen comprobar su carga efectiva o su ausencia, según el modo.

La tabla de los **56 commits**, con el impacto y la comprobación de cada uno,
se entrega íntegra en [Impacto de IngeCAD 0.8.3](docs/IMPACTO_IngeCAD_0.8.3_v14974.md).
Incluye lo ajeno al flujo ARQBIM y distingue lectura del código de ejecución
de una función. No se presenta la revisión de Flatpak como un ensayo de Flatpak.

| Recorrido | Evidencia y resultado local |
|---|---|
| DXF y DWG, tres modelos, con/sin nativo | XDATA fragmentado, desborde XRECORD, ARQPARCELA, ARQMARCO, niveles y parámetros conservados; misma huella y JSON. Las coordenadas de marco reexpresadas por DWG se contrastan con la tolerancia geométrica. |
| Avisos de pérdida al guardar | Ningún aviso de pérdida de sólidos ACIS ni aplanado civil provocado por las entidades de prueba del plugin. |
| Apertura en segundo plano | MainWindow, preparación anticipada y apertura reales; carga del plugin, adaptador, primera orden y Deshacer/Rehacer. |
| Selección, referencias y edición | Índice de INSERT, capas apagadas/inutilizadas y renombradas, orden de dibujo y movimiento de muro/carpintería con identidad conservada. |
| Opciones por botón frente a palabra escrita | Sobre la base integrada con el anfitrión nuevo: 4634 comparaciones, cero diferencias, 3 pruebas correctas en 3699,02 s. La .74 completa repite las 4634 comparaciones sin diferencias en las cuatro combinaciones de Actions; su censo completo cubre 180 órdenes. |

Los conversores DWG proceden del paquete oficial anclado, con comprobación
SHA-256. No se incorporan binarios de terceros al repositorio ni al instalable.

## B. Fiabilidad de las exportaciones

La matriz completa de destinos, contratos, validación previa, pruebas y límites
está en [EXPORTACIONES_v1.md](docs/EXPORTACIONES_v1.md).

| Destino | Resultado verificado localmente y en la matriz Actions |
|---|---|
| Expediente | JSON Schema público y validador del dueño; dos exportaciones consecutivas conservan huellas. Ambos ejemplos y seis plantas pasan; clima y ACS incompletos permanecen nulos con motivo. |
| IFC directo | EXPORTARBIM real, esquema EXPRESS, bruto/neto e intersección de huecos por otro motor, relaciones y GlobalId estables; pasan los tres modelos. |
| Partidas y BC3 | Código, unidad y función obligatorios, factor y límite opcionales. Lectura independiente de BC3, textos, líneas y sumas; coincidencia exacta según `~K` en los tres modelos. |
| IngeTrazo | `.arqbim → .igz → .arqcambios`, escenas, historial y lectores reales: propiedades, identidades, reapertura y Deshacer/Rehacer en ambos lados; pasan los tres modelos. |
| Ficha energética | HTML imprimible y CSV, números sin pérdida, fuentes y motivos, sombras, paridad de la variante escrita y dibujo intacto; pasan los tres modelos. |
| IFC energético opcional | Segundo nivel, correspondencias interiores, esquema EXPRESS, cierre y volumen del IFC releído, áreas del mismo modelo HE y prestaciones estándar; pasan los tres modelos. |

La salida numérica IFC conserva el valor al releerlo. No convierte números
pequeños en cero ni limita las cifras significativas. Los cortantes sobrepasan
las caras del muro para evitar coincidencias; la prueba mide su intersección
real con el anfitrión y no descuenta el volumen que queda fuera.

El `IfcSpace` conserva el volumen de aire y el contorno físico interior. Las
deducciones geométricas de escalera y armarios viajan por separado, sin añadir
un redondeo en el intercambio. Una deducción conocida de cero se escribe como
cero. Los resultados normativos siguen siendo los que proporciona su dueño.

### Criterio de partidas y del contraste BC3

Se retiró `PartNN_Cantidad`: la cantidad de presupuesto pertenece a
MEDICIONES-CTEX. `ARQ_Partidas` transporta `PartNN_Codigo`, `PartNN_Unidad` y
`PartNN_Funcion`, además de factor y umbral de huecos cuando proceden. Sin
asignaciones del proyecto no se inventan entradas.

La prueba independiente lee DN, DD y DS de `~K`, cuantiza partes y cada
dimensión con `Decimal` y `ROUND_HALF_UP`, multiplica y cuantiza el resultado.
Exige igualdad exacta, sin tolerancia ni valores predeterminados si falta una
precisión. El caso fijo `3,9625 × 2,7 × 1,15 → 12,31 m²` queda en la batería.
Todo sucede dentro de la comparación: no cambia ningún dato ni fichero.
Es el procedimiento confirmado por el propietario, no una incidencia pendiente.

### Datos y límites energéticos

El estudio con versiones, fuentes oficiales, formatos de entrada y alcance
posterior está en [Estudio de certificación](docs/ESTUDIO_exportacion_certificacion_energetica.md).
Los manuales y programas de terceros permanecen fuera del repositorio.

FICHAENERGIA y su variante escrita reutilizan la trazabilidad opcional del
modelo HE. La llamada habitual del dueño produce el mismo resultado. No hay
un segundo cálculo térmico ni se rellenan ausencias con una U, clima o
rendimiento supuestos. La ficha conserva las áreas proyectadas de cubierta
que mide el dueño y explica cuándo no dispone de orientación de faldón o
desglose por planta.

La opción `ifc_energia` empieza desactivada y solo se ofrece en el perfil
normativo. La exportación exige metros explícitos y todas las familias.
Las fronteras se obtienen de las mismas caras resueltas de los recintos y de
las clasificaciones que usa HEGLOBAL. Cuando IFC4 exige relacionar un elemento
y no hay soporte constructivo inequívoco, se escribe una frontera virtual
identificada, sin inventar una losa, espesor, material o correspondencia.
Las U desconocidas llevan su motivo; varias U no se sustituyen por un promedio.

No se ha escrito el exportador HULC ni el de SG SAVE: el encargo los deja en
estudio. El manual consultado para este último documenta gbXML/OpenStudio,
por lo que no se promete importación directa de nuestro IFC. El informe XML
del certificado lo emite el programa reconocido; ARQBIM no calcula una clase
energética ni lo genera. El protocolo de prueba manual forma parte del estudio.

## Recorridos de CUMPLIMIENTOCTE y EXPEDIENTEARQ antes y después

`scripts/recorrer_comprobaciones_v14974.py` ejecuta la herramienta textual real
de cumplimiento y la orden de expediente sobre las fuentes indicadas. Se
contrasta la base integrada `48b9a97` con la propuesta, usando los mismos DXF
y el mismo IngeCAD 0.8.3. No se regeneran referencias para hacerlas pasar.

| Modelo | CTE antes / después (s) | Expediente antes / después (s) | Filas, huella y contenido normativo |
|---|---:|---:|---|
| Vivienda sencilla | 0,358 / 0,161 | 0,082 / 0,166 | Iguales |
| Edificio DB-HR | 0,443 / 0,412 | 0,504 / 0,509 | Iguales |
| Seis plantas | 22,982 / 21,561 | 26,414 / 24,795 | Iguales |

Son muestras de ejecuciones aisladas, no un estudio estadístico de rendimiento.
Los decimales de esta tabla son presentación; los registros conservan los
valores originales. Los expedientes solo difieren en fecha, versión del
generador y la huella de contenido que refleja esos cambios. Las filas de
cumplimiento son idénticas y no cambia la huella del dibujo.

Evidencias sintéticas completas:
[recorridos antes/después](docs/evidencias_v14974/recorridos_antes_despues/resumen.json).
Se conservan los registros de las órdenes y los expedientes, sin planos privados.
Los doce archivos completos están en
[recorridos_completos.zip](docs/evidencias_v14974/recorridos_antes_despues/recorridos_completos.zip),
con su índice de tamaños y SHA-256. La compresión conserva los bytes originales
y evita que las trazas extensas oculten los cambios de código en la revisión.

## Diagnóstico del cierre inesperado y del recorrido largo

El recorrido de opciones con la 0.8.3 termina; el aviso de dos minutos es el
volcado de pila de Pytest, no la fecha límite del subproceso. No se amplió
esa fecha límite ni se eliminó una comparación para obtener un resultado correcto.

En este entorno se reprodujo el cierre durante el volcado temporizado con
un programa que solo usa JSON y `faulthandler` de la biblioteca estándar,
sin cargar el plugin, IngeCAD, IngeTrazo ni dependencias. Los controles sin
volcado terminan. Esto aísla el mecanismo de diagnóstico; no atribuye el
fallo al motor Rust ni demuestra que afecte a todos los equipos.

El recorrido IFC y el energético de seis plantas conservan todas sus
aserciones en un hijo con fecha límite externa y `-X faulthandler`. El
temporizador de Pytest sigue activo en el padre. Un exceso de tiempo, error
o aserción fallida sigue rechazando la prueba. El expediente por su orden
real termina sin esa separación, en unos 65 s en ambos modos.

Detalle, reproductor y resultados:
[DIAGNOSTICO_v14974_seis_plantas.md](docs/DIAGNOSTICO_v14974_seis_plantas.md).

## C. CI, artefactos y publicación

- La matriz comprueba Windows/Linux por motor nativo `0/1`, con anfitriones
  fuera de la raíz del plugin para que no entren en el ZIP de fuentes.
- Los respaldos de la rama no duplican la batería de un PR. Los resultados
  y recorridos se conservan tres días; el instalable, siete.
- Las pruebas verifican un paquete provisional aislado. La construcción
  formal de entrega se ejecuta tras superar la matriz, solo en `push` a
  `main` o etiquetas `v*`.
- Una etiqueta crea la Release con SHA-256 en las notas, usando
  `GITHUB_TOKEN` y `contents: write`, sin secretos nuevos.

La propuesta no crea una etiqueta ni publica una Release por su cuenta.
El instalable local verifica 76 copias compartidas y carga el plugin 2D,
la extensión y su carpeta única de forma aislada. El manual Markdown y las
novedades están actualizados; Claude genera Word/PDF al integrar, como pide el encargo.

## Límites y trabajo no realizado

No se han ejecutado programas comerciales de certificación ni se acredita
interoperabilidad con ellos. Las caras inclinadas y la carpintería curva
todavía no resueltas por la opción energética se rechazan con un mensaje;
la exportación IFC habitual permanece disponible. No se implementan
migraciones entre programas ni las solicitudes excluidas del encargo.

Las pruebas originales del anfitrión se usaron como contraste adicional:
253 correctas, 4 omitidas y 4 fallidas por auxiliares terminados que quedan
como zombis bajo PID 1 en este contenedor. No se cambiaron esas pruebas ni
se presentan como una batería del anfitrión completamente correcta.

Las primeras ejecuciones de integración detectaron dos omisiones de registro
de las órdenes nuevas: su entrada en AYUDAARQ y su incorporación explícita al
inventario permitido. Se corrigieron sin modificar la referencia histórica.
También se actualizó la antigua prueba que esperaba truncar números IFC,
se añadieron guardas explícitas en el código nuevo y se declaró UTF-8 en sus
procesos aislados. Las ejecuciones canceladas o interrumpidas no se cuentan
como aceptación: la tabla inicial corresponde únicamente a la ejecución final.
