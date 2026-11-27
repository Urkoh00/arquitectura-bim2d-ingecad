# R37: catálogo y núcleo de cálculo — primer tramo para revisión

Documento del parcial 17, ya integrado en v1.48.34-dev. La conexión actual al
modelo, las órdenes y la asignación se documentan en
[ESTRUCTURA_MODELO_R37.md](ESTRUCTURA_MODELO_R37.md). Las referencias a tareas
pendientes de este documento describen el estado de aquel primer tramo.

Base distribuida: v1.48.33-dev. Este tramo contiene el catálogo y el cálculo
numérico independiente. **No da por terminado R37 ni registra todavía
ESTRUCTURAVERIFICAR.** No asigna perfiles al modelo, no escribe en la cubierta
y no modifica el despiece, el contrato ni los perfiles de trabajo.

## Catálogo y unidades

`estructura_catalogo.catalogo()` devuelve las 29 filas del encargo: nueve de
madera C24/GL24h y veinte de acero S275. Cada consulta entrega un registro
independiente. `obtener(code)` exige una designación exacta; una talla desconocida
se rechaza. Se mantienen las cifras publicadas por el propietario, incluidas
sus inercias, módulos y masas tabulados.

| Campo | Significado | Unidad |
| --- | --- | --- |
| `code`, `clase`, `material`, `forma` | Designación, clase resistente, material y sección | texto |
| `b`, `h` | Ancho y canto exterior; flexión según el canto | m |
| `area` | Área de material de la sección, no su caja | cm² |
| `peso` | Masa lineal tabulada | kg/m |
| `Iy`, `Wy` | Inercia y módulo elástico del eje fuerte | cm⁴, cm³ |
| `E`, `fd` | Módulo elástico y resistencia de cálculo fijados por R37 | MPa |
| `espesor` | Pared de SHS/RHS | m |

Las dimensiones IPE/HEB/UPN se consultan en `profiles.py`, ya compartido con
los pilares. No se crea otra tabla dimensional. En RHS, la dimensión mayor
es el canto: 150×100 significa h=0,15 m y b=0,10 m. La mención SHS-100x5
significa lados exteriores de 0,10 m y pared de 0,005 m.

`rectangular(b, h, clase, densidad)` calcula A=b·h, I=b·h³/12, W=b·h²/6 y
masa=b·h·ρ con las conversiones de la tabla. No supone una clase resistente
por decir «madera» ni toma su densidad de un nombre. Las clases disponibles
son C24, GL24h y S275, con los E y fd indicados en R37. Una sección a medida
conserva sus dimensiones exactas: el texto `a-medida` **no es una identidad
de tipo**. La futura agrupación deberá incluir dimensiones, clase y densidad.

## Cálculo independiente

`estructura_calculo.verificar(perfil, luz, ancho_tributario, peso_cubierta,
nieve, viento, relacion=300)` implementa literalmente las expresiones R37:

- G = peso_cubierta·ancho_tributario + peso·0,00981, en kN/m.
- Q = max(nieve, viento)·ancho_tributario, en kN/m.
- qEd = 1,35G + 1,50Q; MEd = qEd·L²/8, en kN·m.
- σ = MEd·1000/Wy, en MPa.
- δ = 5(G+Q)·L⁴·1e8/(384·E·Iy), en mm.
- δlim = 1000L/relación, con relación 300 o 400.

`OK` requiere simultáneamente σ≤fd y δ≤δlim. Se devuelven también ambos
estados separados, aprovechamiento, cargas, momento, luz, ancho y alcance.
El resultado es una consulta; no queda persistido como una segunda verdad.
Booleanos, valores no finitos, medidas no positivas, cargas negativas y
relaciones distintas de 300/400 se rechazan antes de devolver un estado.

Ejemplo independiente: C24 80×180, L=3 m, ancho=0,6 m, paquete=0,6 kN/m²,
nieve=0,8 kN/m², viento=0. G=0,430632 kN/m, Q=0,48 kN/m,
MEd=1,46402235 kN·m, σ=3,388940625 MPa, δ=2,2456794508 mm y δlim=10 mm.

`proponer(material, ...)` busca por área creciente y desempata por masa y
código. Recalcula el peso propio de **cada** candidato y mantiene el material.
Devuelve el primero que pasa ambas condiciones, o `None` si no pasa ninguno.
**Solo propone:** no cambia ninguna barra ni ningún perfil del modelo.

`peso_paquete(capas, biblioteca, factor_superficie=1)` suma todas las capas
con sus espesores normales y densidades explícitas de la biblioteca compartida.
La función recibe la biblioteca; no abre ficheros ni mantiene otro catálogo.
Su factor permite convertir la superficie real a la superficie de referencia
de las cargas. Un paquete o una densidad ausentes nunca equivalen a peso cero.

## Contraste con el CTE

Consulta de fuentes oficiales: 27-11-2026.

- [DB-SE](https://www.codigotecnico.org/pdf/Documentos/SE/DBSE.pdf),
  edición 20-12-2019, apartados 4.2.2, 4.3.2 y 4.3.3.1, tablas 4.1 y 4.2.
- [DB-SE-M](https://www.codigotecnico.org/pdf/Documentos/SE/DBSE-M.pdf),
  edición 20-12-2019, apartado 2.2.3 y tablas 2.3/2.4; capítulo 7.
- [DB-SE-A](https://www.codigotecnico.org/pdf/Documentos/SE/DBSE-A.pdf),
  apartado 2.3.3 y capítulos 6/7.

Las fórmulas del encargo están bien convertidas entre unidades, pero **no
constituyen una verificación completa del DB-SE**. En particular, `max(nieve,
viento)` no representa en general las combinaciones con una acción principal
y las concomitantes multiplicadas por ψ. Ejemplo: si ambas actúan hacia abajo,
nieve=1 y viento=1 kN/m², una combinación con nieve principal y ψ0,viento=0,6
tiene una parte variable de 1,6 kN/m², frente al máximo aislado de 1 kN/m².

El kmod=0,80 fijado por R37 tampoco representa todas las clases de servicio y
duraciones. La flecha instantánea no cubre la diferida de la madera. Quedan
fuera succión, esfuerzos axiles/cortantes, flexión desviada, estabilidad lateral,
pandeo, uniones, apoyos, vibraciones y las demás situaciones pertinentes.
L/300 y L/400 no son límites intercambiables para todos los elementos y usos.
Por ello cada resultado contiene un texto de alcance y no declara cumplimiento
global del CTE. No se sustituyen silenciosamente las fórmulas solicitadas por
otro modelo de cálculo.

## Decisiones pendientes para conectar la cubierta

1. Definir apoyos y camino de cargas de cumbreras, limas y brochales. La
   longitud del eje geométrico no acredita por sí sola una luz entre apoyos.
2. Concretar qué cruces de pares/correas son apoyos resistentes. Considerar
   que unos sostienen a otros y a la inversa forma una dependencia circular.
3. Fijar la superficie y dirección de las cargas: nieve por proyección
   horizontal, viento por paño y peso por espesor normal/vertical requieren
   conversiones coherentes antes de obtener la carga transversal de cada barra.
4. Resolver la densidad de cada capa desde la biblioteca común. Si falta,
   el diagnóstico de integración será `SIN DATOS`, con su motivo.
5. Aplicar perfiles exige su sección coherente en sólido, volumen y contrato.
   R34 extruye hoy rectángulos macizos; usar esa caja como IPE, UPN o tubo
   sería incorrecto. IPE/HEB/UPN tienen contornos reutilizables en `profiles.py`;
   los tubos necesitan definir su geometría de pared y radios, sin inventarlos
   a partir de la caja. Este tramo no asigna una designación a esa caja.

Con las hipótesis cerradas, el siguiente tramo conectará resultados a R34,
cuadro/CSV, las dos variantes de la orden, perfil BIM/Térmico y propuesta
aplicable mediante una única transacción. La propuesta de interfaz es mostrar
candidatos y aplicar únicamente al elegir «Aplicar propuesta». Las barras se
regenerarán por la transacción de cubierta existente, conservando sus referencias.

Las capturas de este tramo son del banco numérico, no de una orden ya registrada.
Las pruebas contrastan unidades con resultados SI independientes, las 29 filas,
fallo solo por flecha, paso a sección mayor, mínimo candidato, variaciones de
luz/carga y rechazo de datos ausentes o no finitos. No se usaron bibliotecas
de SketchUp, planos del propietario ni código Lisp en este tramo.
