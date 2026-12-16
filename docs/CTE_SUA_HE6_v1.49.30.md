# v1.49.30-dev: suelos, vidrios, aparcamiento y rayo

16-12-2026. Base: v1.49.29-dev. Encargo del propietario: segunda etapa del plan de incorporación del
módulo v4.6.

| Contenido | Dónde |
| --- | --- |
| Resbaladicidad (DB-SUA 1, 1) y vidrios (DB-SUA 2, 1.3) | `seguridad_sua.py`, orden `CLASESSUA` |
| Plazas accesibles (DB-SUA 9, 1.2.3) y recarga (DB-HE 6) | `aparcamiento_cte.py`, `DATOSCTE` |
| Rayo (DB-SUA 8) | `rayo_sua8.py`, `DATOSCTE` |

## Fuentes

DB-SUA (articulado de 14-06-2022, comentarios de 15-07-2024) y DB-HE (14-06-2022 y 22-12-2023), de los
PDF oficiales aportados por el propietario. Ninguna cifra procede del módulo v4.6; las de plazas
accesibles coinciden con las suyas.

## Decisiones

- **Ng se declara.** El documento solo da un mapa. El módulo lo deducía de la zona climática, con la que no tiene relación.
- **Ventanas practicables:** se les aplica la banda de 0,90 m que el texto da para los paños fijos. Es lo seguro.
- **Desnivel de un vidrio a la calle:** hasta la cota de la planta de acceso. Si da a una terraza que es recinto, hasta su suelo.
- **Puertas:** solo las de hoja de vidrio o con clase declarada. El modelo no sabe si una puerta lleva una parte acristalada.
- **Terraza cubierta:** clase 2, como la tabla. Con clase 2 sale «REVISAR», porque un porche abierto es zona exterior y pide 3.
- **Aparcamiento de un edificio con varios usos:** queda «PENDIENTE» hasta que se declare a cuál sirve.
- **Viviendas sin ninguna marcada como accesible:** «NO APLICA». Cuántas debe haber lo fija la reglamentación autonómica.
- **20 % de plazas con conducción:** se redondea hacia arriba.
- **Edificio existente:** un incumplimiento del DB-HE 6 sale «REVISAR», porque depende del tipo y del coste de la obra.
- **Coeficiente C4 del rayo:** con varios usos, el más desfavorable, como dice el comentario del documento.
- **Altura frente al rayo:** incluye forjados y cubiertas; cada parte con la suya.

## Errores corregidos

Al probar que la clase del vidrio sobrevivía a una edición apareció un fallo anterior: `edit_opening`
rehacía el registro de la carpintería y perdía la fase (desde la v1.49.12) y la resistencia al fuego
(desde la v1.49.28). Ocurría al mover, editar o realojar el hueco cuando se parte su muro. Al partir un
muro, el segundo trozo tampoco recibía la fase, la resistencia al fuego ni el identificador de su tipología.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5590 correctas, 6 omitidas, 0 fallos.
  En la pasada completa fallaron tres: dos comparaban el manual, que aún no estaba actualizado, y una
  pedía declarar el recorrido de `CLASESSUA`. Corregidas, se repitieron esos ficheros y los de las
  versiones 1.49.28 a 1.49.30.
- `scripts/comprobar_fuentes.py` con los cinco PDF oficiales: las 60 tablas registradas coinciden.
- Cada tabla nueva tiene pruebas con casos que cumplen, que no cumplen y en el límite exacto.
- Superficie de captura: rectángulo, planta en L, torre sobre zócalo y dos edificios, frente a su valor exacto; junto al origen y en UTM.
- Vidrios y rayo con el edificio junto al origen y girado 27,3° en coordenadas UTM, con el mismo resultado.
- Fase y clases: conservadas al editar, mover y partir.
- Recorrido completo desde el ZIP: edificio de seis plantas con cubierta inclinada, garaje, local y ascensor; panel,
  informe, guardar y reabrir, e importación y reimportación en IngeTrazo 0.6.5.1, con 0 errores de
  esquema y de reglas en el IFC.

## Límite encontrado en IngeTrazo

IngeTrazo 0.6.5.1 solo escribe en el IFC los juegos de propiedades de su lista. Los propios del plugin
(`ARQ_IngeCAD`, `ARQ_Recinto`) llegan al IGZ y no pasan de ahí: tampoco salen la clase del vidrio ni la
del suelo. No se ha comunicado a su programador.

## Qué no se ha comprobado

- Las órdenes nuevas, a mano en Windows.
- Los resultados del rayo, frente a otro programa; sí la fórmula y la superficie de captura, con casos resueltos a mano.
- Mamparas de ducha, puertas de vidrio sin señalizar, atrapamiento en correderas, rampas y discontinuidades del pavimento.
