# v1.49.41-dev: sombra geométrica de los huecos, obstáculos y doble carpintería

18-12-2026. Base: v1.49.40-dev. Encargo del propietario tras revisar la v1.49.40:

- las sombras no se multiplican: se suman como superficie del hueco protegida, sin contar dos veces lo que coincide;
- la sombra de las jambas y del dintel depende del espesor del muro y de la posición de la carpintería;
- doble carpintería de rehabilitación;
- el toldo solo se introduce una vez, como protección móvil.

## Qué se ha hecho

| Función | Dónde | Antes |
| --- | --- | --- |
| Fsh;obst por cálculo geométrico | DB-HE 1 de cada hueco, `HEGLOBAL`, listado | Tablas del DA y el menor |
| Clima de referencia | `BIBLIOTECAHE climas` | No existía |
| Obstáculos remotos | `OBSTACULOARQ`, `-OBSTACULOARQ` | No existían |
| Sombra del propio edificio | Cálculo geométrico | No contaba |
| Doble carpintería | Ficha de puertas y ventanas, `-PROPIEDADESARQ` | No existía |
| U de la doble ventana | DB-HE 1, `HEGLOBAL` | Declarada a mano |
| Perfil de obstrucción | `BIBLIOTECAHE perfil` | No existía |

## Fuentes (aportadas por el propietario)

- DB-HE y su documento con comentarios: qsol;jul y Fsh;obst «comprende todos los elementos exteriores al hueco como voladizos, aletas laterales, retranqueos, obstáculos remotos, etc.», para julio y con el sombreamiento permanente.
- DA DB-HE/1, 2.2.4: el Fsh;obst puede obtenerse de las tablas 16 a 19; si no se justifica, vale 1. Tabla 11: doble ventana, ggl 0,68. 2.1.4.1: U de los huecos según UNE-EN ISO 10077.
- Guía de aplicación del DB-HE 2019, 4.4: el factor de las protecciones fijas es el porcentaje de rayos solares que la protección bloquea antes de alcanzar la ventana.
- DOC-DB-HE-0 «Climas de referencia»: formato `.MET` (8760 horas; directa y difusa horizontales; azimut solar desde el sur, negativo al este; cénit).
- UNE-EN ISO 10077-1, fórmula de la ventana doble, con Rsi = 0,13 y Rse = 0,04 m²K/W.

## Decisiones

- **Unión, no producto ni mínimo.** Para cada dirección del sol se proyecta sobre el plano del vidrio la sombra de cada pieza convexa por delante de él, se unen como polígonos y se resta del hueco. Lo de cada elemento solo se informa.
- **Qué radiación.** La de julio sobre el hueco: directa hora a hora, difusa isótropa del cielo y reflejada isótropa del suelo (albedo 0,2), cada una con su fracción vista. Es la magnitud que pondera Fsh;obst en qsol;jul.
- **Rendimiento.** El sol se calcula en los días 1, 16 y 31 de julio (cada hora toma el más próximo) y el cielo con una retícula de 15°. Unos 0,1 s por hueco.
- **Qué entra.** Todo lo fijo: muro anfitrión, forjados, cubiertas, balcones, lamas, aletas, obstáculos y el resto del edificio. Toldo, persianas y contraventanas no.
- **Sin clima**, se mantienen las tablas de la v1.49.40 y se dice por qué.
- **Doble carpintería.** Es un dato de la carpintería existente, no un objeto aparte: se mueve, se copia y se borra con ella. La segunda va enrasada con la cara exterior; se comprueba que sus piezas no choquen con las de la existente (cercos, hojas y manillas).
- **Obstáculo.** Un prisma de contorno y altura; no se mide.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6282 correctas, 0 fallos, 6 omitidas.
- Unión: voladizo y aleta juntos dan menos que cada uno, pero más que su producto; un elemento repetido no da más sombra. Un caso con solución exacta (sol a 45° de frente).
- Jambas y dintel: más sombra cuanto más grueso el muro y más interior la carpintería. Frente a la tabla 17 del DA, con el cerco centrado en 0,30 m: 0,62 calculado y 0,67 en tabla.
- Lejos del origen y girado, con el norte girado igual: el mismo Fsh.
- Obstáculo en el IFC (geometría cerrada y válida) y en el perfil; ventana al sur: el oeste a su derecha.
- Doble carpintería en 12 combinaciones de tipo, lado y apertura, en el origen y en UTM girado: sólidos cerrados, segunda enrasada al exterior; si no cabe, se dice. Dos `IfcWindow` rellenan el mismo `IfcOpeningElement`.
- Recorrido en la ventana real de IngeCAD 0.8.0: `BIBLIOTECAHE climas`, `OBSTACULOARQ` con su ficha, Deshacer y Rehacer, doble carpintería desde la ficha, Fsh geométrico de la fachada sur y perfiles.
- Las pruebas usan un clima sintético (sol calculado y cielo despejado), no el del CTE.

## v1.49.42: con los climas oficiales

El propietario aportó los 32 ficheros `.MET` del CTE (paquete del 18-04-2014). Dos correcciones:

- **Nombres.** Los ficheros oficiales se llaman `zonaC3.met` (península, Baleares, Ceuta y Melilla) y `zonaC3c.met` (Canarias; `zonaAlfa1c.met` en las zonas α), y su primera línea repite ese nombre. La v1.49.41 solo reconocía la forma del ejemplo del documento (`C3_peninsula`), así que con los ficheros reales pasaba a las tablas. Ahora se admiten las dos.
- **Obstáculos en la parcela.** BIMvision mostraba el bloque vecino dentro de «Planta baja». Un edificio vecino no pertenece a ninguna planta del nuestro: se contiene en el `IfcSite`. Su geometría ya era correcta (extrusión cerrada, volumen positivo); que se vea como una lámina se debe al color plano del visor.

**Resultados con los climas reales** (ventana de 1,20 × 1,30 al sur, muro de 0,30 m):

| Caso | C3 | B4 | E1 | α3 (Canarias) | Tabla del DA |
| --- | --- | --- | --- | --- | --- |
| Cerco a haces exteriores | 0,93 | 0,93 | 0,94 | 0,93 | 1,00 |
| Cerco centrado | 0,67 | 0,66 | 0,68 | 0,68 | 0,67 (tabla 17) |
| Cerco a haces interiores | 0,48 | 0,47 | 0,51 | 0,56 | 0,39 (tabla 17) |
| Aleta de 0,50 m | 0,82 | 0,82 | 0,82 | 0,81 | sin tabla |
| Balcón de 1,00 m encima | 0,49 | 0,48 | 0,52 | 0,68 | 0,64 (tabla 16) |

- Con el cerco centrado, el cálculo coincide con la tabla 17.
- Con el cerco a haces interiores, la tabla es más prudente: da menos Fsh que el cálculo.
- Bajo un balcón, el cálculo da más sombra que la tabla 16 en la península. En Canarias el sol de julio va más alto, la directa casi no llega y manda la difusa.

## Qué falta

- Vegetación con transparencia; obstáculos con cubierta inclinada.
- Probar las órdenes a mano en Windows.
