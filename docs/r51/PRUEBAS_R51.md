# Comprobaciones de R51

30-11-2026. Las funciones ensayadas están congeladas en el commit indicado en
PROCEDENCIA.json. Los cambios posteriores son documentación y auxiliares de
recogida de evidencias: no alteran las piezas, los generadores ni el contrato.

## Batería completa final

**3412 correctas, 5 omitidas, 0 fallos y 0 errores; 632,79 s (10 min 32 s)**.
Evidencias: `18_bateria_completa.txt`, su XML y `OMISIONES.json`.
La batería usa `ARQ_PERFIL=termico`, IngeCAD 0.8.0 e IngeTrazo 0.6.4.2.
Ninguna prueba específica de R51 se omite. Los cinco motivos exactos de las
omisiones de la base se conservan en el JSON, separados de la reserva de simetría:

- Catálogo opcional ARQ_BDC_PRUEBA no instalado.
- IFC de catálogo ARQ_CEC_PRUEBA no aportados.
- JSON externo ARQ_PLANTAGEN_V18 no aportado.
- Ensayo R48B que exige una copia aislada del anfitrión con su propuesta aplicada;
  R51 conserva el anfitrión oficial sin modificar.
- Dibujo opcional ARQ_VISTAS_DXF no aportado.

## Pruebas específicas

**119 correctas**, sin omisiones, en `17_siete_invariantes_final.txt` y su XML:

- Siete casos de detalle, uno por pieza, que fallan sin su implementación.
  Cada caso comprueba la incidencia de aristas (dos caras por arista), volumen
  positivo y consistente, anclaje, límite de 80 vértices y todas las vistas.
- 91 definiciones comparadas con v1.48.51. Las siete previstas cambian de
  geometría; las otras 70 físicas y 14 ayudas conservan sus hashes exactos.
  Clases, nombres, dimensiones y anclajes de las 91 permanecen idénticos.
- 14 escenarios de escala, giro y reflexión geométrica a coordenadas grandes:
  volumen escalado y comprobado de nuevo contra la frontera resultante.
- Siete recorridos de inserción en planta elevada, desplazamiento, giro,
  escala, Deshacer/Rehacer y lectura DXF. Mantienen identidad y contrato.

El plato tiene además un oráculo analítico: volumen del borde y del cuerpo
menos el tronco de pirámide del vaciado, más las tres barras de rejilla. No se
sustituye esa comprobación por la suma de caras del mismo motor.

La regresión dirigida previa de R49 y las siete piezas da **170 correctas**;
la implementación final en local se contrasta después con las 119 y la batería
completa. Las pruebas nuevas de R51 y los auxiliares pasan Ruff sin avisos.

## Cadena y ventanas reales

`21_cadena_biblioteca.txt`, ejecutando el verificador de biblioteca de la base
sobre las fuentes R51:

- 91 símbolos en DXF y 77 elementos físicos en el contrato.
- IGZ guardado y releído; geometría contrastada con el contrato.
- 77 proxies IFC explícitos; cero errores EXPRESS.
- Volúmenes de los cuerpos IFC contrastados con los del contrato, con el margen
  de precisión float32 del modelador. No se afirman clases específicas o
  relaciones que el escritor aún no implementa.

`23_ventana_2d.txt` y `ventana_2d/RESULTADO.json`:
IngeCAD 0.8.0, perfil Planos 2D, Qt xcb y OpenGL válido. Se seleccionan las siete
piezas en BLOQUE, se ven Axonométrica/Alzado/Sección, se aceptan e insertan y
se deshace/rehace cada inserción manteniendo su ID. Cero excepciones; DXF sin
errores de auditoría. Se guardan contrato y capturas.

`25_ventana_3d.txt` y `ventana_3d/RESULTADO.json`:
IngeTrazo 0.6.4.2, Qt xcb y OpenGL válido. Siete grupos físicos propios,
comprobados con el contrato y capturados individualmente, sin modificarlo.
La escena no incorpora la figura inicial del programa ni modelos de terceros.

`22_atlas.txt`: comparación isométrica con la base, planta/alzado/sección y
miniatura real. El símbolo más denso tiene 52 vértices. La repetición del atlas
es idéntica. Las imágenes se inspeccionan además visualmente.

## Reserva de edición que no se declara resuelta

SIMETRÍA → Deshacer → exportar puede conservar el marco reflejado del INSERT.
Se reproduce en la base original y en R51, con ducha y con mesa de centro.
Los registros `19_simetria_base.json` y `20_simetria_propuesta.json` distinguen
la restauración del INSERT/metadatos de la restauración fallida de la exportación.
El reproductor es un diagnóstico independiente, no una prueba marcada como
omitida o esperada. La reserva se informa expresamente y no se modifica el
lector global fuera del alcance de las siete piezas.

## Repetición

Usar Python 3.12 y las dependencias de desarrollo de la base, con las fuentes
oficiales de IngeCAD 0.8.0 e IngeTrazo 0.6.4.2:

```sh
export INGECAD_SRC=/ruta/ingecad
export INGETRAZO_SRC=/ruta/ingetrazo
ARQ_PERFIL=termico QT_QPA_PLATFORM=offscreen python -m pytest -q
python scripts/verificar_modelo_r49.py /tmp/modelo_r51
python scripts/atlas_r51.py --base /ruta/base_v14851 --salida /tmp/atlas_r51
python scripts/empaquetar.py
python scripts/comprobar_paquete.py dist/Arquitectura_IngeCAD_v1.48.51-dev.zip \
  --ingecad "$INGECAD_SRC" --ingetrazo "$INGETRAZO_SRC"
```

Para las ventanas se necesita un display con OpenGL, sin `offscreen`:

```sh
ARQ_PERFIL=planos QT_QPA_PLATFORM=xcb DISPLAY=:115 LIBGL_ALWAYS_SOFTWARE=1 \
  python tests/ventana_detalle_r51.py /tmp/ventana_r51
QT_QPA_PLATFORM=xcb DISPLAY=:115 LIBGL_ALWAYS_SOFTWARE=1 \
  python tests/ventana_detalle_3d_r51.py /tmp/ventana_3d_r51 \
  /tmp/ventana_r51/siete_r51.arqbim
```

No se ejecutan versiones anteriores de los anfitriones. La comparación con la
base de Arquitectura usa el mismo IngeCAD vigente; no ensaya otro anfitrión.
La ejecución local Linux no certifica Windows ni una CI remota.
