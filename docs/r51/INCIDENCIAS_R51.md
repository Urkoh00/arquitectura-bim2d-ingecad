# R51 — incidencia previa fuera de la geometría revisada

30-11-2026. **Identificador pendiente**, registro interno para Claude.
No se ha comunicado al anfitrión ni publicado una incidencia o un PR.

## INSERT: el marco de una simetría puede sobrevivir a Deshacer

Reproducción sobre v1.48.51 original y sobre R51:

1. Insertar `ducha` en (2, 3), o `mesa_centro` para comprobar una pieza no revisada.
2. Exportar el contrato como referencia.
3. Ejecutar SIMETRÍA respecto del eje X, sin conservar el original.
4. Deshacer y volver a exportar.

El INSERT y sus metadatos recuperan (2, 3). La exportación lee (2, -3).
`frame.read_frame` conserva una protección para vértices de LWPOLYLINE, pero el
portador del mueble es INSERT y no proporciona ese testigo. El anfitrión restaura
sus atributos al deshacer la simetría, pero el marco XDATA no queda sincronizado.
No se atribuye el fallo a la nueva pendiente ni al nuevo motor de detalle.

Ejecutar el reproductor fuera de la batería de aceptación de las siete geometrías:

```sh
INGECAD_SRC=/ruta/ingecad QT_QPA_PLATFORM=offscreen \
  python scripts/diagnosticar_simetria_r51.py /ruta/plugin_original
```

Repetir con la propuesta. El JSON declara por separado restauración de INSERT,
metadatos y exportación. `false` en `exportacion_restaurada` demuestra la reserva,
no un ensayo correcto de Deshacer. No se convierte en un `skip` o `xfail`.

## Propuesta de corrección, no implementada en R51

Ampliar el testigo de transformación al INSERT mediante sus atributos públicos
(inserción, rotación y escalas), o restaurar el marco íntegro mediante el diario
transaccional existente. Reconciliar a partir de una evidencia que corresponda
al estado geométrico actual, sin desechar reflexiones legítimas sobre el propio
eje ni reescribir UUID o datos de planta. Evitar otra fábrica o reactor paralelo.

La propuesta necesita pruebas sobre todas las piezas: reflexión con y sin copia,
ejes oblicuos, giro y escala previos, varios Deshacer/Rehacer, identidad de copias,
planta elevada y contrato igual al anterior al recuperar el original. También
debe conservar las pruebas previas de polilíneas. Esa corrección global requiere
una entrega aparte; no se modifica `frame.py` ni IngeCAD en esta propuesta.
