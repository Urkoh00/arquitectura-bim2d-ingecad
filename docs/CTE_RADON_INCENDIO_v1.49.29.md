# v1.49.29-dev: radón, fachadas, instalaciones contra incendios y bomberos

16-12-2026. Base: v1.49.28-dev. Encargo del propietario: primera versión del plan de incorporación
del módulo v4.6, cuya autoría es suya.

| Contenido | Dónde |
| --- | --- |
| Registro de fuentes | `normativa_fuentes.py`, `scripts/comprobar_fuentes.py`, final del informe |
| Radón (DB-HS 6) | `radon_hs6.py`, `radon_municipios.py` |
| Fachadas (DB-SI 2, 1) | `incendio_fachadas.py` |
| Instalaciones (DB-SI 4) | `incendio_instalaciones.py` |
| Bomberos (DB-SI 5) | `incendio_bomberos.py` |
| Datos declarados | `DATOSCTE`, `TIPOLOGIAS`, `PROYECTOARQ` |

## Fuentes

Los cinco PDF oficiales aportados por el propietario. Fechas y huellas SHA-256 en
`arquitectura_ingecad/normativa_fuentes.py`. El 16-12-2026 la modificación del CTE que salió a
audiencia pública el 07-11-2025 seguía sin aprobarse.

Ninguna cifra procede del módulo v4.6. Se transcribieron del documento y se compararon después.

## Radón: diferencias con la lista del módulo

El apéndice B se leyó por la posición de sus celdas: 2403 municipios de zona I y 1646 de zona II, en
49 provincias. Frente a la lista del módulo, que no guarda la provincia:

- Faltaban en el módulo 41 municipios del documento, entre ellos Haro, Puebla de Obando, Tornavacas y Villagonzalo.
- Cuatro nombres se repiten en dos provincias: Mieres, La Zarza, Sancti-Spíritus y Villaescusa.
- Alicante, Cádiz y Melilla no tienen ningún municipio en la lista.

## Decisiones

- **Un municipio desconocido queda «PENDIENTE».** El módulo lo daba por exento.
- **Una orden, no cuatro.** Todo lo que no está en el dibujo se declara en `DATOSCTE`.
- **Las viviendas y sus zonas comunes son un sector.** Entre ellas no se mide la distancia entre huecos.
- **Fachada accesible al público sin declarar:** solo bloquea si la clase no llega a B-s3,d0.
- **Instalación declarada: «CUMPLE» en cuanto a dotación.** El alcance dice que no comprueba el diseño.
- **Hidrantes:** con varios usos se pide el número mayor, no la suma, porque los de la vía pública sirven a todo el edificio.
- **Extintor en vivienda sin zonas comunes:** no se exige. El origen de evacuación es la puerta de la vivienda. Sí en su garaje, que es local de riesgo especial.
- **La superficie de cada uso** reparte la construida de la planta en proporción a la de sus recintos.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5541 correctas, 6 omitidas, 0 fallos.
  En la pasada completa fallaron dos: una importación sobrante, que se quitó, y una prueba que
  respondía a las preguntas de `-TIPOLOGIAS`, que ahora son dos más. Corregidas, se repitieron esos
  ficheros y los de las versiones 1.49.28 y 1.49.29.
- `scripts/comprobar_fuentes.py` con los cinco PDF oficiales: las 36 tablas registradas coinciden, y la
  lista de radón leída de nuevo es idéntica a la del código.
- Cada tabla nueva tiene pruebas con casos que cumplen, que no cumplen y en el límite exacto.
- Huecos de fachada y de acceso: junto al origen y girados 27,3° en coordenadas UTM, con el mismo resultado.
- Recorrido completo desde el ZIP: edificio de seis plantas con garaje, local comercial y ascensor; panel,
  informe, guardar y reabrir, e importación y reimportación en IngeTrazo 0.6.5.1, con 0 errores de
  esquema y de reglas en el IFC.

## Qué no se ha comprobado

- Las órdenes nuevas, a mano en Windows.
- Los resultados, frente a un programa reconocido de comprobación de incendios.
- La distancia de los huecos al edificio colindante (DB-SI 2, 1.2), las cubiertas (DB-SI 2, 2) ni los extintores móviles de uso comercial y hospitalario.
- El resto de las tablas antiguas del plugin no está aún en el registro: faltan, entre otras, el DB-SUA 9, la radiación solar del DB-HE y los puentes térmicos.
