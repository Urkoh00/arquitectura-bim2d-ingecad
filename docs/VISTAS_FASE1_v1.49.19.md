# Vistas, fase 1 — v1.49.19-dev

Base: v1.49.18-dev, `cdadc35f90fe38797dc84036d2a3d099265a6507`.
Fecha: 13-12-2026. Entrega de desarrollo para revisión e integración.

## Resultado

Secciones y alzados tienen una guía persistente de selección en planta, con
extremos, centro, flecha de mirada y agarre de profundidad. La guía cambia la
definición de la vista, mientras que mover su dibujo solo cambia su colocación.
Ambos grupos mantienen el mismo identificador de vista y sus notas independientes.

La ficha de doble clic, la paleta pública y `-PROPIEDADESARQ` usan
`vistas_edicion` y la regeneración `VistaArq`. No hay tres implementaciones de
la validación ni un segundo modelo de proyección. Los alzados por cara siguen
su muro y planta salvo que se elija expresamente pasar a línea.

La guía auxiliar no se imprime. Las marcas de corte/alzado sí se imprimen y su
tamaño depende de la escala de documentación. La profundidad se mide normal a
la línea, también si es oblicua. «Todo» no implica una caja ficticia.

Las guías libres admiten MOVE, ROTATE, MIRROR y escala uniforme nativos. Los
espejos se interpretan en WCS, porque DXF puede invertir la extrusión OCS de una
polilínea. Las escalas desiguales o las transformaciones que romperían una
referencia de cara se rechazan con aviso y restauración en el mismo historial.

La creación por línea previsualiza mirada/recorte y la colocación de la vista.
La proyección se calcula al confirmar el lado, no en cada movimiento de ratón.

## Verificación

La prueba inicial sobre la base sin el cambio falla: no existe el portador de
guía que debe seleccionarse (`test_guia_persistente_separada_del_dibujo_y_no_imprimible`).
Las pruebas nuevas ejercitan edición, entradas inválidas, unidades, capas
bloqueadas, identidades duplicadas, alzados por cara, movimiento nativo,
espejos, profundidad oblicua, rollback y persistencia DXF.

`tests/test_v14919_vistas_interfaz.py` prueba ficha en los tres perfiles y paridad
con la variante textual. Esta última no abre diálogos ni selectores.
`tests/ventana_v14919_guias.py` usa una ventana real de IngeCAD en una pantalla
virtual X11 con contexto OpenGL válido: selección, cinco agarres, previsualizar,
cancelar, profundidad, un Deshacer/Rehacer, nombre en paleta y reapertura de DXF.
El caso es sintético; no contiene planos privados. Las capturas y resultados
se incluyen en las evidencias de la entrega.

Resultado final: **4.931 correctas, 6 omitidas y 0 fallos**
en 52 lotes. Tras el ajuste del clic de grupo se repitieron los ocho lotes
que cubren registro, agarres, paleta, vistas y revisión estática. Se conservan
los resultados originales y las repeticiones; no se suman casos repetidos.
El conjunto específico final pasa 79 casos, ya incluidos en la batería.

Omisiones expresas de la batería:

- `test_catalogo_real_instalado`: sin catálogo instalado (ARQ_BDC_PRUEBA).
- `test_ifc_reales_del_catalogo`: sin IFC reales del catálogo (ARQ_CEC_PRUEBA).
- `test_contrato_externo_limpio_por_la_cadena_oficial`: Pendiente JSON limpio del productor: ARQ_PLANTAGEN_V18.
- `test_contrato_actual_hasta_ifc_multicapa_con_propuesta_aislada`: Requiere copia aislada de IngeTrazo con la propuesta R48B aplicada.
- `test_forjados_reales_reproducen_la_u_declarada`: sin IFC del IVE ni BDCatalogo reales.
- `test_dibujo_de_prueba`: sin ARQ_VISTAS_DXF.

La batería completa se ejecuta con `ARQ_PERFIL=termico`; el recorrido nativo usa
`ARQ_PERFIL=planos`. El resumen final con resultados y omisiones acompaña esta
entrega. Solo se ensayan IngeCAD 0.8.0 e IngeTrazo 0.6.5.1. No se modifican.

## Límites y fases siguientes

Actualizar sigue siendo explícito tras cambiar el edificio. Las notas ajenas
a los grupos generados se conservan; editar detalles generados a mano no cambia
el modelo. Copias parciales no se convierten en vistas independientes y una
identidad duplicada se rechaza; no se reasigna una fuente por proximidad.

No se desarrolla la superficie de muros curvos. Los alzados por cara conservan
su recorte vertical y no constituyen todavía un alzado interior de recinto.
La cámara navegable, la edición de fuentes desde alzados, los alzados de recinto
y el gestor de vistas corresponden a las fases siguientes del plan.

Los manuales completos Word, PDF y Markdown se consolidarán al cerrar la última
fase. Esta versión incluye el manual completo actual en Markdown y Word con
el capítulo nuevo y la corrección de las referencias antiguas a ESCALERA.

El clic nativo expande el grupo: los auxiliares no ofrecen agarres propios.
La prueba roja de ese comportamiento se reproduce sobre `d9a3500` y pasa tras
la corrección. La captura usa coordenadas WCS y un índice por identidad para
evitar búsquedas repetidas al capturar varias guías.
