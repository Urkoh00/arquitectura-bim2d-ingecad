# Validación de R50

30-11-2026. Código funcional congelado en `d8d37505cd661dd1b71bedc41b70bb30e5285fc8`.
Los commits posteriores de documentación no cambian el plugin ni la extensión.
Base: ZIP original v1.48.47-dev, instantánea local `22e079d`; R49 no está incluido.

## Resultados finales

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Batería completa con IngeTrazo 0.6.4.2 | **3077 correctas, 4 omitidas, 0 fallos; 608,64 s** | `26_bateria_final.txt` y `.xml` |
| CI, paquete y escenarios nuevos | 36 correctas en el ensayo dirigido previo | `25_ci_paquete_y_funciones.txt` |
| Unidades y CSV | 21 correctas | `24_unidades_y_csv_verde.txt` |
| Ventana real del modelador | Qt xcb y OpenGL válidos; 4 objetos; 0 excepciones | `ventana/RESULTADO.json` y capturas |
| Ficha real | Selección por GlobalId, CSV y USDZ desde sus selectores | Recorrido `ventana_revision_r50.py` |
| Integridad del documento | Consulta sin cambios; importación en un Deshacer; Rehacer conserva GlobalIds | Recorrido de ventana y escenarios nativos |
| Cadena de dos plantas | 45 elementos, 107 cantidades IFC/metrado y 104 frente al plugin; 0 errores EXPRESS | `30_cadena_2plantas.txt` y modelo sintético |
| Modelo de recubrimientos | Los valores nativos de las filas se contrastan con el IFC real | `28_comparacion_modelo.json`, CSV, IGZ e IFC |
| Presentación | USDZ íntegro, con contenido igual al generado por el escritor nativo | `29_usdz_modelo.txt` |
| Caso oculto anidado | El escritor incluye el cubo oculto; R50 rechaza esa salida | `caso_usdz_oculto/RESULTADO.json`, IGZ y USDZ |

Las cuatro omisiones son recursos opcionales ausentes: `ARQ_BDC_PRUEBA`,
`ARQ_CEC_PRUEBA`, `ARQ_PLANTAGEN_V18` y `ARQ_VISTAS_DXF`. No se omite ningún
escenario nuevo de R50. Los motivos exactos figuran en `OMISIONES.json`.

## Cobertura de las correcciones

- La prueba original rechaza 0.6.4.2 por la guarda 0.6.4.1; la guarda corregida
  conserva todas las comprobaciones de la cadena y de las capas rechazadas.
- El aviso reconoce la publicación actual sin cambiar los elementos del contrato.
- CI y su prueba R43 comparten el objetivo de ensayos; se comprueba también el
  paquete aislado en cada anfitrión y la literalidad de las copias compartidas.
- Los perfiles deciden si aparece la acción BIM; montar sus menús no lee ni
  modifica el documento. Planos 2D no recibe esas funciones.
- Los valores ausentes no pasan a cero; una unidad distinta no se compara y
  una magnitud no declarada no recibe una unidad inventada. Las medidas se
  conservan sin redondear para comparar.
- Copias, borrado, escalado, propuestas pendientes y objetos ajenos se prueban
  con las clases y órdenes nativas. El escalado deshecho y rehecho restaura las
  referencias y los resultados esperados.
- Los GlobalIds de las filas pertenecen al IFC leído; la selección encuentra
  la instancia concreta. No se selecciona por nombre ni por coordenadas.
- El CSV conserva las incidencias y una salida anterior si falla la escritura.
- USDZ usa el escritor oficial, mantiene el documento y un destino anterior
  ante fallos. No se genera una salida con ocultos anidados inadvertidos.

El ejemplo de ventana da 9 cantidades coincidentes, 9 sin medida nativa y 4
diferentes. Estas últimas son GrossArea y NetArea de los dos recubrimientos:
se muestran como discrepancias, no se presentan como una validación global.
Una prueba que detecta la reserva real del escritor está funcionando correctamente.

## Repetición

Con dependencias de desarrollo y las fuentes oficiales de las versiones objetivo:

```sh
export INGECAD_SRC=/ruta/ingecad
export INGETRAZO_SRC=/ruta/ingetrazo
ARQ_PERFIL=termico QT_QPA_PLATFORM=offscreen python -m pytest -q
python scripts/empaquetar.py
python scripts/comprobar_paquete.py dist/Arquitectura_IngeCAD_v1.48.47-dev.zip \
  --ingecad "$INGECAD_SRC" --ingetrazo "$INGETRAZO_SRC"
```

Ventana real (un display con OpenGL; no `offscreen`):

```sh
ARQ_PERFIL=bim QT_QPA_PLATFORM=xcb DISPLAY=:115 LIBGL_ALWAYS_SOFTWARE=1 \
  python tests/ventana_revision_r50.py modelo.arqbim /tmp/ventana_r50
```

Reproductor del límite USD:

```sh
python scripts/caso_usdz_oculto_r50.py /tmp/caso_r50
```

La CI queda preparada para Ubuntu y Windows. La ejecución local fue Linux,
Python 3.12, Qt xcb y OpenGL por software; no se afirma haber ejecutado la CI
remota ni certificado el instalador Windows. No se han ensayado anfitriones
anteriores ni instalado bibliotecas de SketchUp.

## Registros previos y reservas

Se conserva el estudio previo con sus 127 pruebas y su reproducción del rechazo
de versión. Ese estudio describe la base antes de R50, no el estado final.

Un primer ensayo general de R50 encontró la comprobación antigua de CI y agotó
el espacio temporal. No se computa como batería final. Se corrigió esa guarda,
se liberó un entorno de pruebas generado que ya no se usaba y se repitió la
batería completa sobre el estado congelado. Las primeras capturas también
sirvieron para ajustar la automatización del selector y respetar los objetos
iniciales del modelador al deshacer; no son las evidencias finales.

Las reservas IFC se mantienen documentadas. Ni cero errores EXPRESS ni una
coincidencia de cantidades acreditan las relaciones y clases que el escritor
no implementa. Los modelos utilizados son sintéticos; no hay planos privados.
