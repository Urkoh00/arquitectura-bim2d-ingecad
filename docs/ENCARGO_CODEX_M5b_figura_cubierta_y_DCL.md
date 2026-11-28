# Encargo a Codex — M5-b (resto): figura aclaratoria del diálogo de cubierta y confrontación con el DCL del LISP

**Base:** `arquitectura-bim2d-ingecad` tras integrar M3+M4+M5 (confírmese la versión al
empezar). Perfil `planos`. Dirección: Claude. Ejecuta: Codex, con tests.

## Qué ya está hecho (por Claude, no rehacer)

El propietario pidió reestructurar el cuadro de diálogo de la cubierta porque es difícil
de entender y porque **en la mayoría de los casos todos los faldones tienen la misma
pendiente** y no hacía falta desplegar todas las aristas.

Ya está implementado y con pruebas (`tests/test_m5b_cubierta_pendiente_unica.py`):

- El diálogo (`cubiertas_ficha.py`, funciones `campos` y `aplicar_campos`, que alimentan
  tanto la ficha Qt `formulario` como la vía de texto `-CUBIERTAARQ`) ofrece **por
  defecto** una sola **«Pendiente de los faldones (m/m)»** y un solo **«Vuelo del alero
  (m)»**, que se aplican a todos los aleros.
- Un interruptor **«Ajustar cada faldón por separado»** (`detalle_por_lado`, tipo
  `logico`) **despliega en vivo** las aristas (papel, pendiente, arranque y vuelo) solo
  bajo demanda; al apagarlo vuelve a la pendiente y el vuelo únicos sin tocar el papel de
  los piñones ni los lados manuales.
- Una cubierta que ya tiene aristas distintas (pendientes no uniformes, piñones, vuelos
  distintos o arranques no nulos) abre con el detalle activado automáticamente.
- El diálogo Qt ya oculta/revela las filas en vivo (`actualizar()` respeta
  `campo.visible`), con `QCheckBox` para los campos `logico`.

**No rehagas esta lógica.** Construye sobre ella.

## Qué falta (tu parte)

### 1. Figura aclaratoria en el diálogo
Añadir al diálogo de cubierta una **figura/esquema** que explique los términos: faldón,
alero, piñón, cumbrera, lima, pendiente, vuelo y arranque, y que ilustre la diferencia
entre «pendiente única» y «detalle por faldón». Debe ser:
- Un dibujo propio (SVG/QPainter o `QGraphicsView`), **sin nombres comerciales** ni copia
  de material ajeno; esquemático y ligero.
- Coherente con la nomenclatura real del modelo (`role`: alero/piñón/manual; `slope`,
  `overhang`, `start_offset`), de modo que al pasar el ratón o seleccionar una arista se
  resalte en la figura (si es asumible; si no, una figura estática rotulada es suficiente
  para esta fase).

### 2. Confrontar con el DCL del LISP de cubierta del propietario
El propietario tiene un LISP de cubierta con su cuadro de diálogo (`DCL`). **Tú estás
auditando ese LISP**, así que tienes el DCL a la vista. Confróntalo con nuestro diálogo:
- Toma de su DCL lo que funcione: **orden de campos**, **pendiente única** por defecto,
  **nomenclatura de faldones/aristas**, agrupaciones y valores por defecto razonables.
- Mejóralo sobre nuestra arquitectura Qt, **sin copiar código propietario**.
- Deja constancia en `docs/` de la comparación (qué se adopta y por qué), como referencia
  del propietario (ver `DEFICIENCIAS_LISP_cubiertas_v8`,
  `ESTUDIO_cubiertas_avanzadas_estructura_pluviales_remates`).

## Reglas permanentes
- Identidad de TODOS los commits: `Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`.
- Nunca `round()` para identidad; sin nombres comerciales; sin terceros nuevos; código y
  textos en español.
- **Cada cambio con su test que falla primero** (la figura, al menos: que el diálogo la
  construye y la rotula; la nomenclatura, que coincide con el modelo).
- Entregar para revisión de Claude (ZIP + `SHA256SUMS` + parches `git am` + informe). No
  publicar fuera de la rama autorizada.

## Criterios de aceptación
- El diálogo muestra la figura aclaratoria; test de que se construye y rotula los términos.
- La nomenclatura del diálogo y de la figura coincide con la del modelo y con lo adoptado
  del DCL; documentado en `docs/`.
- No se duplica ni se rehace la lógica de pendiente/vuelo únicos ya existente.
- **Batería completa verde.**
