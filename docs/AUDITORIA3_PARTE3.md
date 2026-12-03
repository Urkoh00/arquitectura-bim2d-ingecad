# Auditoría 3 — Parte 3: conversión mm→m e inventario dimensional

Base: fuentes v1.48.66-dev, `eb37d3556329411cce8ba8b122ae179e38ad1085`.
La Parte 2 ya está integrada. Esta entrega prepara la versión v1.48.67-dev.

## Qué cambia

- Las coordenadas `p`, `q` y `lado` de las cámaras y su `profundidad` se
  convierten junto a la inserción. `lado` de mobiliario sigue siendo texto.
- `paralelismo` y las medidas declaradas de voladizo térmico se clasifican como
  longitudes del dibujo. La pertenencia de `facet_sagitta` a las longitudes
  generales no sustituye la declaración específica de las carpinterías.
- Las secciones con `catalogue_code` convierten también `section_scale`, incluido
  el valor implícito 1. Se conserva densidad, clase y código, sin sustituir el
  perfil por un rectángulo ni alterar la ficha nominal del catálogo.
- `magnitudes_modelo` declara esquemas, coordenadas, longitudes, áreas, volúmenes,
  valores adimensionales y unidades propias. `campos_sin_clasificar` recorre
  todos los datos numéricos de los modelos ensayados y denuncia un campo nuevo
  sin declaración. Los nombres de material de `densities` son claves dinámicas
  con densidad SI; no son campos geométricos.

## Colisiones y unidades propias comprobadas

No todas las medidas numéricas usan las unidades del dibujo. La API y la ficha
actuales de carpintería validan `facet_sagitta` entre 0,0001 y 0,02 **metros**;
convertir el valor inicial 0,005 a 0,000005 rompería la validación y una prueba
preexistente. En un registro de carpintería se conserva por esa declaración SI;
un diccionario geométrico sin ese esquema puede convertir la misma clave.
Esta excepción es por contexto, sin inferir unidades del tamaño del número ni
recortar su valor a un mínimo inventado.

En pluviales, `wall` y `max_run` son ajustes de la configuración en metros:
`validar` limita `wall` a 0,01 m y la transformación nativa de la cubierta no
escala esos ajustes. Se conservan. `ground_offset` y la inserción del cuadro sí
son cotas/coordenadas del dibujo. DN en mm, intensidad en mm/h, pendientes,
densidades, prestaciones térmicas y grosores de papel también se conservan.

Las pruebas distinguen cantidades reales de conteos, giros, normales, gradientes
y estaciones enteras de referencias. No se usa redondeo para identificar nada.

## Modelo completo y límites de la comprobación

La fixture contiene muros recto/curvo, puerta y ventana, pilar, recinto manual,
forjado, cubierta con perfiles de catálogo y pluviales, cámara de vista,
mobiliario y parámetros completos. La conversión resuelve y exporta el modelo
en metros, conserva el origen y el historial, y el DXF reabierto da los mismos
elementos y registros de retorno. Se comprueba volumen analítico de recinto,
medidas de pilar/mueble, curvatura, tamaños de sección y coordenadas exportadas.
También se auditan los valores iniciales de todos los tipos del catálogo.

La fixture mm construye las fuentes sin regenerar las bandas del muro curvo ni
dimensionar la red pluvial sobre un área aún expresada en mm². La cámara del
modelo mixto se guarda como fuente sintética; otras dos pruebas crean vistas
reales y comprueban su conversión. El recorrido nativo abre la copia en metros
y regenera una sección real. Esto verifica exportación y representación después
de convertir; no demuestra que todos los comandos funcionen directamente en mm.

Durante el ensayo se observó un coste elevado al regenerar bandas curvas en mm
(traza en `geom/bands.solve_records`) y al preparar una vista directa de un modelo
mm. Se documenta para revisión posterior; no se modifica ese motor en esta parte.
Tampoco se cambia el motor de pluviales para dimensionar directamente en mm.

El inventario detecta campos nuevos en los escenarios y catálogos cubiertos;
no pretende inferir automáticamente la unidad de cualquier diccionario arbitrario.
La declaración debe ampliarse junto al esquema y su prueba cuando se añada un campo.
Las Partes 4–7, el recorrido completo hasta PDF y el recálculo de recintos al
mover la ayuda de partición virtual siguen pendientes.
