# v1.49.40-dev: sombras de los huecos desde el dibujo

18-12-2026. Base: v1.49.39-dev. Encargo del propietario.

## Qué se ha hecho

| Función | Dónde | Antes |
| --- | --- | --- |
| Lamas fijas, aletas y toldo | Ficha de puertas y ventanas, `-PROPIEDADESARQ` | No existían |
| Balcón con barandilla | `BALCON`, `-BALCON` | Forjado y defensa por separado |
| Voladizo medido en el modelo | DB-HE 1 de cada hueco, `HEGLOBAL`, listado | Vuelo y separación tecleados |
| Lamas en el factor de sombra | DB-HE 1 | No contaban |
| Combinación de sombras | DB-HE 1 | Una sola por hueco |
| Causa de la sombra en el listado | CSV de la envolvente | Solo el Fsh |

## Fuentes

- DA DB-HE/1, enero de 2020: tabla 16 (voladizos, con la nota de medir L desde el acristalamiento si hay retranqueo), tabla 17 (retranqueos) y tabla 18 (lamas, válida para D/L ≤ 1; σ desde la normal a la fachada, positivo en sentido horario). Las cifras de la tabla 18 se han contrastado en dos copias del documento.
- El DA de 2020 no tiene tabla de toldos (van por el g con la protección, tabla 12) ni de aletas laterales.
- El DA no dice cómo combinar varias sombras. Se toma la que más sombra da: varias juntas dan al menos esa, así que nunca se concede más de lo que hay.

## Decisiones

- **Voladizo.** Se busca entre los forjados y las cubiertas el más próximo por encima del dintel que vuele por delante de **todo** el ancho del hueco. Vale su menor vuelo y su mayor separación. Así un balcón más corto que la ventana, un forjado que acaba en la cara o un hueco en el vuelo no conceden más sombra de la que dan.
- **Tabla 18.** Entre dos ángulos se toma el valor que da menos sombra; fuera de la tabla no se concede.
- **Aletas.** Se dibujan y viajan al IFC, pero no tienen factor: hay que justificarlo o simularlo.
- **Toldo.** Es una protección móvil: la ficha pone «otra» en la protección del DB-HE si no había otra, y el g conjunto se sigue declarando.
- **Balcón.** No es un elemento nuevo: forjado y defensa. Reutiliza su edición, sus niveles, su 3D y su IFC.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6256 correctas, 0 fallos, 6 omitidas.
- IFC de muestra: 0 errores de esquema y de reglas en IfcOpenShell.
- Un dibujo de la v1.49.39 da el mismo modelo, plano de carpintería y estructura.
- Voladizo en el origen y en UTM girado: vuelo y separación exactos, borde sesgado, hueco en el vuelo, forjado bajo el dintel y el más próximo de dos.
- Alero de la cubierta como voladizo de una ventana de la fachada del alero.
- Lamas, aletas y toldo en 60 combinaciones de tipo, lado, dirección y ángulo: sólidos cerrados, todos por delante de la fachada; σ gira en sentido horario.
- IFC: un `IfcShadingDevice` por elemento con su `PredefinedType`, geometría válida.
- Recorrido en la ventana real de IngeCAD 0.8.0 (Linux): ficha con lamas, aleta y toldo; `BALCON` con su ficha, tres puntos, Deshacer y Rehacer; voladizo medido y listado.

## Qué falta

- Obstáculos lejanos y la sombra del propio edificio (siguiente versión).
- Factor de las aletas, que el DA no tabula.
- Probar las órdenes a mano en Windows.
