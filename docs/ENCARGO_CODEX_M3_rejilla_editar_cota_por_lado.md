# Encargo a Codex — M3: editar una cota de la rejilla y elegir el lado

**Base:** `arquitectura-bim2d-ingecad` tras integrar R46 (v1.48.44-dev; confírmese la
versión al empezar). Perfil **`planos`**. Dirección: Claude. Ejecuta: Codex, con tests.

## Qué pide el propietario
En la **rejilla de ejes** (`EJES`): poder **seleccionar una cota** (la separación entre
dos ejes consecutivos) y **modificar su valor** para aumentar o disminuir la separación,
**eligiendo a qué lado** afecta el cambio.

## Contexto de código (reutilizar, no duplicar)
- `arquitectura/grid_tools.py`: la rejilla se dibuja en `G.LAYER`; ya existen
  `GridTool` (crear), `GridEditTool` y `GridColumnsTool` (editar). Las separaciones por
  eje (X e Y) y el origen definen la rejilla; las cotas se generan de esas separaciones.
- La edición debe pasar por un **`SafeArchitecturalCommand`** (un solo Deshacer) y
  **regenerar** la rejilla (`G.RegenerateGrid()`), como ya hace la creación.

## Comportamiento a implementar
1. **Designar una cota** de la rejilla (la separación entre el eje *i* y el *i+1*, en X o
   en Y). Admitir la selección de la cota dibujada o, en su defecto, elegir el par de ejes.
2. **Teclear el nuevo valor** de esa separación (en metros), o un incremento/decremento.
3. **Elegir el lado** que absorbe el cambio, con tres modos claros:
   - **Mover el eje siguiente** (el *i+1*) y arrastrar con él todos los ejes posteriores
     (la rejilla «crece/encoge» hacia ese lado); los demás no se mueven.
   - **Mover el eje anterior** (el *i*) y los previos, hacia el otro lado.
   - **Repartir**: mantener fijos los extremos y re-situar solo ese tramo (opcional).
   El modo por defecto: mover el siguiente y posteriores.
4. Un solo **Deshacer** para toda la operación; regenerar burbujas, ejes y cotas.

## Reglas permanentes
- Identidad de TODOS los commits: `Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`.
- **Nunca `round()`** para identificar ejes/puntos; tolerancia explícita. Separaciones
  siempre **positivas y finitas** (ya lo valida `interval_editor`).
- Sin nombres comerciales; sin terceros nuevos; código y textos en español.
- **Cada cambio con su test que falla primero.** Entregar para revisión de Claude (ZIP +
  `SHA256SUMS` + parches `git am` + informe). No publicar fuera de la rama autorizada.

## Criterios de aceptación (tests)
- Editar una separación X e Y con cada modo de lado mueve **solo** los ejes esperados y
  deja los demás intactos; test por modo.
- Burbujas, ejes y cotas **regeneran** coherentes tras la edición.
- La operación ocupa **un solo Deshacer** y lo restaura por completo.
- La orden pertenece al perfil **`planos`** (no cambia `PUBLICADOS`).
- **Batería completa verde.**
