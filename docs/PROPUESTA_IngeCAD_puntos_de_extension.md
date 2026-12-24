# Propuesta de puntos de extensión para IngeCAD

Documento para revisión del propietario. No se ha abierto ninguna incidencia ni enviado código al anfitrión. La implementación actual queda agrupada en `arquitectura_ingecad/anfitrion.py` y se ha ensayado con IngeCAD 0.8.1, commit `42a39660198e48f44cd427f967174fe8cc7f7da6`. Los usos proceden de las adaptaciones históricas de 0.8.0; esta entrega no vuelve a ejecutar versiones anteriores.

La propuesta amplía los servicios de `PluginContext` y los eventos del gestor de plugins. No requiere que el anfitrión importe el plugin, ni que conozca sus órdenes. Un consumidor ausente debe dejar intacto el comportamiento habitual. Si el propietario autoriza presentar código, deberá conservar las cabeceras, créditos y licencia GPL-3.0-or-later del anfitrión.

| Necesidad | Adaptación actual | Punto público propuesto |
| --- | --- | --- |
| Mensaje completo en la línea y breve junto al cursor | Dueño enlazado de `prompt`, propiedad `current_prompt`, envoltura de `Tool.prompt` | `ToolContext.prompt(text, cursor_text=None)`, con ambos textos independientes; el controlador conserva el mensaje completo para opciones e historial |
| Texto escrito sin el autocompletado sugerido | `_typed_text` del control de entrada | `services.command_input.typed_text()` de solo lectura y `clear()`; también accesible desde `wants_raw_text` |
| Agrupar y cancelar una orden continua | Dueño enlazado de `execute` para alcanzar History | `context.begin_group(name)`, `commit_group(token)` y `cancel_group(token)`; el token pertenece a ese documento y usa las operaciones públicas de History |
| Tab para las cotas temporales | Filtro de aplicación si Tool no ofrece `on_tab` | Entregar `on_tab(text, backwards=False)` a la herramienta antes de recorrer el foco; solo consumir el evento si devuelve verdadero. 0.8.1 ya ofrece `Tool.on_tab`: se detecta y no se añade otro filtro |
| Refrescar después de consumir una cota | `_preview_now` en el controlador | `services.refresh_preview()`, sin confirmar entidades ni añadir pasos al historial |
| Acciones sobre la selección en el menú contextual | Filtro global transitorio y heurística de dueño/submenú de QMenu | Proveedor `context_actions(selection)` registrado al activar; devuelve descriptores de texto, orden y habilitación. La ventana construye sus QAction sin entregar su QMenu interno |
| Avisos previos a imprimir | Identificación de `views.print_dialog.PrintDialog` en Show | Evento `before_print(context, settings)` con colección de avisos informativos y sección pública del diálogo para mostrarlos. Se dispara también al reabrir el diálogo tras designar una ventana de impresión; no veta imprimir ni altera el documento |

## Ciclo de vida y degradación

Cada registro devuelve un token de desconexión que el gestor elimina al desactivar o recargar el plugin. Los eventos se emiten en el hilo de la interfaz; un proveedor de acciones o avisos no ejecuta órdenes mientras construye su respuesta. Un error se registra por el mecanismo del anfitrión y no rompe el teclado, el menú ni la impresión. Los filtros actuales se retiran por la misma vía centralizada; una aplicación o un control ausente provoca una respuesta vacía, sin crear una QApplication nueva.

La guardia AST de esta entrega prohíbe los accesos enumerados fuera del adaptador. Las pruebas ejercitan los internos presentes y ausentes. Los filtros locales de otras herramientas que emplean la API pública de QWidget no quedan prohibidos por esta propuesta.
