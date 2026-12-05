# Auditoría v1.48.78 — fase 1: capas de recubrimiento

Entrega v1.48.80-dev, 5-12-2026. Base v1.48.79-dev,
`8af76507039d456745fb12f74b652efd1825d0cf`.

## Problema y corrección

Un dibujo válido con muros y pilares fuente podía no tener `ARQ-PARTICIONES`.
`UNIONESARQ` añadía a esa capa los contornos del recubrimiento sin registrarla.
La preparación normal de las fichas ocultaba el defecto al crear más capas.

Cada contorno de recubrimiento garantiza ahora su capa justo antes de dibujarse,
mediante `_asegurar_capa_contorno`. Ese método usa las órdenes públicas de capas
de IngeCAD y ya conserva el objeto de capa para Deshacer/Rehacer. Se elimina el
diario paralelo que preparaba únicamente `ARQ-AISLAMIENTOS` y recreaba su identidad.

Las capas nuevas pertenecen a la regeneración. Deshacer las retira y Rehacer
reincorpora las mismas, con sus manejadores. Las preexistentes conservan identidad,
color, grosor, encendido, inutilización y bloqueo. La partición nueva usa color 8;
el aislamiento nuevo conserva color 3. No se crea una capa sin contornos que la
usen. En Planos 2D, un pilar sin aislamiento no crea `ARQ-AISLAMIENTOS`.

El perfil no transforma los datos ni decide la geometría: un aislamiento ya
presente se conserva también al trabajar en Planos 2D. No se modifican la huella
del pilar, el espesor de su recubrimiento, la altura, los identificadores BIM,
los vínculos de las carpinterías ni la medición por caras interiores de recintos.

## Pruebas

`tests/test_auditoria78_f1_capas_pilar.py` contiene 15 casos: 10 fallan sobre la
base y 5 sirven de controles. Se comprueban:

- Orden pública `UNIONESARQ` con y sin aislamiento en Planos 2D y Modelo Térmico.
- Tres ciclos de Deshacer/Rehacer, una operación de historial, huellas exactas,
  manejadores de capas y entidades.
- Capas preexistentes normales, bloqueadas, apagadas e inutilizadas; aislamiento
  existente con la partición aún ausente.
- Pilar sin recubrimiento, sin capas derivadas vacías.
- Guardar/reabrir DXF y regenerar sin duplicar los detalles.
- Fallo inducido posterior al dibujo: restauración íntegra y posterior reintento.

Las regresiones próximas incluyen los recubrimientos por franjas, las superficies
interiores de recintos y los agarres/paleta de v1.48.79. La entrega conserva los
registros completos de la batería y del empaquetado.

`tests/ventana_auditoria78_f1.py` abre un DXF sintético en la ventana real de
IngeCAD, ejecuta la orden desde la línea, comprueba tres ciclos `U`/`REDO`, guarda
y reabre. Captura la planta y el recubrimiento mediante la pantalla de Qt, para
incluir los elementos OpenGL que puede omitir `QWidget.grab`.

## Revisión de espacio y alcance

Se revisaron GitHub Actions y cachés antes de reparar. No había cachés en los dos
repositorios ni artefactos del plugin eliminables. Los 21 artefactos del visor
corresponden a otro proyecto y se conservaron. No se eliminan entregas ni se
reescribe el historial: borrar archivos versionados no libera sus blobs antiguos.
La entrega incluye el inventario de esta comprobación.

Esta fase corrige el hallazgo 001. Siguen pendientes los reintentos CSV, la frontera
de errores de pluviales y el antepecho guardado, así como los diagnósticos y ajustes
documentales de las fases posteriores. Se conserva la política de tapajuntas
aprobada y no se renombra la carpeta del plugin. Los anfitriones quedan intactos.
