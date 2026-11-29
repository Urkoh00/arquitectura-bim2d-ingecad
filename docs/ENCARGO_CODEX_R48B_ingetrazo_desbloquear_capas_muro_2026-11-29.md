# Encargo a Codex — R48-B: desbloquear en IngeTrazo las capas de material del muro (propuesta upstream)

**Base:** `arquitectura-bim2d-ingecad` en **v1.48.47-dev** (tras integrar R48 parcial 01;
identidad `Urkoh00`). Dirección: Claude. Ejecuta: Codex, con tests. **No publicar.**

## 0. Por qué (verificado por Codex contra la etiqueta oficial 0.6.4.1)
En R48, la Tarea B (enviar `layer`/`layers` del muro) quedó **preparada y protegida en el
plugin**, pero **bloqueada por IngeTrazo**: aunque `core/turkiye_delivery.layer_issues`
acepta la forma de los datos, **`object_issues` (que `save_ifc` invoca siempre, incluso sin
perfil) rechaza** las capas en un muro con:

> «Material layers are only implemented for IfcCovering»

Forzarlas hace **fallar la exportación entera**; por eso el plugin comprueba la capacidad
antes de enviarlas y, si no se admiten, conserva las capas en el IGZ con su advertencia.

Esto **corrige una afirmación de mi verificación previa**: 0.6.4.1 **no** acepta hoy capas de
material en el muro. El desbloqueo es una **mejora de IngeTrazo**, no del plugin.

## 1. Qué pedir (propuesta upstream a IngeTrazo, como las de R47)
Prepara un parche para **IngeTrazo** (en `docs/propuestas_upstream/ingetrazo/`), sin modificar
sus fuentes en nuestro árbol salvo como parche propuesto, que:

1. **Admita capas de material en elementos con capas** (`IfcWall`, y donde proceda `IfcSlab`,
   `IfcRoof`), no solo `IfcCovering`: ampliar `object_issues`/`core.bim` y la regla de
   `turkiye_delivery` para aceptar `IfcMaterialLayerSetUsage` en esas clases. Mantener el
   rechazo donde no tenga sentido (p. ej. `IfcSpace`).
2. **Oriente el marco del conjunto de capas por el eje de cada muro.** El bloqueo no es solo
   de validación: el escritor usa una **colocación global común del BRep**, y el descriptor
   `AXIS2` que preparamos es **local al muro**. Hay que orientar un **marco de material por
   eje** (posición y dirección) para que el apilado sea **geométricamente coherente** con
   muros **girados, trasladados** y con las tres **referencias** (`eje`/`izquierda`/`derecha`).
   Quitar solo el rechazo de clase **no** basta.
3. **Tests en IngeTrazo** que demuestren un **IFC multicapa real** (no simulado): un muro
   recto, uno girado y uno trasladado, con cada referencia, cuyo `IfcMaterialLayerSetUsage`
   quede bien colocado (verificable en el IFC y, si procede, con `get_takeoff`).

## 2. Lado del plugin (cuando IngeTrazo lo acepte)
La guarda y el mapeo ya están en el plugin (R48): cuando IngeTrazo admita las capas (versión
≥ la que las integre), **activar** el envío sin más cambios de contrato. Añade:
- Una **detección de capacidad** fina (no solo versión): comprobar que `object_issues` acepta
  capas en `IfcWall` antes de enviarlas (ya se hace); cuando deje de rechazarlas, el mapeo
  fluye. Un **test** de que, simulando un host que las acepta, el plugin las envía bien
  formadas; y de que, con el host real que las rechaza, **no** rompe la exportación.

## 3. Correcciones de documentación (honestidad)
Actualiza/añade en `docs/` que, con 0.6.4.1:
- Las **capas de muro** aún **no** se escriben (bloqueo anterior); el plugin las conserva en IGZ.
- Los **Psets** siguen **filtrados por clase y campo** (`property_values`): no es Pset arbitrario.
- **Pluviales**: `IfcPipeSegment`/`IfcPipeFitting` **no** están en `IFC_CLASSES`; salen como
  **proxy**. La semántica de pluviales **no** está resuelta.
(Esto corrige la `VERIFICACION_IngeTrazo_0.6.4.1`, que las daba por resueltas.)

## 4. Reglas permanentes
- Identidad `Urkoh00` en todos los commits; nunca `round()` para identidad; sin nombres
  comerciales; sin terceros; español. **Cada cambio con su test que falla primero.**
- Entregar para revisión de Claude (ZIP + `SHA256SUMS` + parches `git am` + informe). **No
  publicar.** **Batería completa verde.**

## 5. Nota de prioridad
Esto **desbloquea** la construcción por capas en el IFC —calidad BIM real para muros— y se
apoya en la colaboración con el desarrollador de IngeTrazo (objetivo §6 del proyecto:
proponer mejoras upstream). Va junto a las propuestas ya entregadas en R47
(`IfcRelFillsElement` de huecos, `IfcSpace`→planta, etc.).
