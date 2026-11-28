# IngeCAD — C-21: Escape cancela la orden activa con el foco en el canvas

> **RETIRADO (28-11-2026).** El propietario probó en Windows sobre la 0.8.0 **sin
> aplicar el parche** (línea → primer punto → Escape) y **la orden se interrumpió**:
> Escape **ya cancela** con el foco en el canvas. C-21 **no es un fallo real** en
> 0.8.0 (el manejador de Escape a nivel ventana, `MainWindow.keyPressEvent:473`, ya
> lo cubre). **No se envía nada al mantenedor** y el cambio se descartó del clon.
> Se conserva este documento como registro de la investigación y de por qué se retira.
> Lección: un test headless no reproducía C-21 (en Xvfb el Escape ya propaga a la
> ventana); fue el propietario quien, al probarlo sin el parche, confirmó que no hay
> bug. No inflar trabajo upstream con arreglos innecesarios.

---

**Para:** IngeCAD (`ingelibre/ingecad` / `Urkoh00/ingecad`). **Base:** v0.8.0 (`32a15cb`).
**Identidad:** `Urkoh00`. **Estado:** ~~preparado~~ **RETIRADO** — ya funciona sin cambios.

## Síntoma
Con el foco en el **área de dibujo** (tras pinchar para designar o dar un punto), **Escape
no cancela** la orden en curso, ni nativa ni de complemento. Desde la **línea de órdenes**
sí cancela. Rompe el hábito de AutoCAD (Escape cancela siempre). Detectado por el
propietario en Windows (E14, 25-11).

## Diagnóstico
- `views/command_line.py:104` maneja Escape → emite `cancelled` → `MainWindow._on_prompt_cancelled`.
- `views/main_window.py:473` (`keyPressEvent`) **también** maneja Escape a nivel ventana →
  cancela (con el caso DTEXT: si se está escribiendo texto, Escape lo termina).
- **Pero** `views/viewport.py` (`QOpenGLWidget`) pasaba Escape a `super().keyPressEvent`, y en
  Windows el canvas **no propaga** el evento a la ventana, así que `MainWindow.keyPressEvent`
  no llega a verlo. Resultado: con el foco en el canvas, Escape no hace nada.

## Corrección
El **viewport maneja Escape directamente** y lo enruta a la misma cancelación central,
en vez de depender de la propagación:
- `Viewport` gana una señal `cancelled`; su `keyPressEvent` consume Escape y la emite.
- `MainWindow` conecta `viewport.cancelled → _on_escape`, un método nuevo que **unifica** la
  lógica de Escape de la ventana y del canvas y **respeta DTEXT** (Escape termina el texto;
  si no, cancela la herramienta / limpia la selección).

Afecta también a órdenes nativas (no es del plugin). Cambio mínimo (62 inserciones).

## Verificación — honesta
- **En Windows** (donde se reportó): abrir una orden (p. ej. LÍNEA), dar un punto para
  llevar el foco al canvas, pulsar **Escape** → la orden se cancela. **Esta es la prueba
  que vale**; la hace el propietario, como las 8 PR previas.
- **Test automático** (`tests/test_escape_cancels_from_canvas.py`): comprueba que, con una
  herramienta activa, Escape en el viewport la cancela. **Aviso de honradez:** en headless
  (Xvfb) el Escape no manejado por el viewport **ya propaga** a la ventana, así que el test
  **pasa con y sin** la corrección: **no aísla** el fallo (que es específico de Windows/OpenGL).
  Se incluye como **guardia de regresión** del comportamiento, no como prueba del arreglo.
- `tests/test_keyboard_shortcuts.py` sigue en verde (sin regresión).

## Archivos
`views/viewport.py`, `views/main_window.py`, `tests/test_escape_cancels_from_canvas.py`.
Parche: `IngeCAD_C21_escape_canvas.patch` (`git am`).

## Nota de método
Se presenta primero como **incidencia/solicitud de cambio**, no para fusión directa,
mientras sigan sin revisar las 8 abiertas (#135, #136, #151, #152, #154, #155, #162, #163).
Si el propietario confirma el fallo en la nueva versión de IngeCAD (aún no publicada), se
suma al paquete de integración.
