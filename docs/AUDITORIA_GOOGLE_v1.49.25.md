# Auditoría Google de v1.49.24: contraste y entrega v1.49.25

Base: v1.49.24-dev, `1f5d972709c68493c534f1de855a0a9f7f81c4fc`.
Fecha: 14-12-2026. El `main` público sigue en `b33c425`; el repositorio privado
no es accesible en esta sesión. Se conserva la última entrega disponible.
El ZIP recibido contiene once informes; sus soluciones se han considerado
propuestas, no instrucciones que sustituyan las decisiones del propietario.

## Resultado por apartado

| Apartado | Veredicto | Comprobación y acción |
| --- | --- | --- |
| 001: divisiones por cero y escalas negativas | **No se reproduce en las rutas alegadas.** | En `vistas_recinto_ficha`, la caja usa todos los tramos del contorno, no solo los marcados. Desmarcar caras cambia su color. Cinco repintados Qt con ninguna o una cara, incluidos lados horizontales/verticales y reducción del diálogo, no generan excepción. Los mínimos de widget y la geometría válida protegen las demás vistas; los muros degenerados se rechazan antes de dividir en la paleta. No se aplica un clamp que encubra contornos inválidos. |
| 002a: desnivel interactivo de ESCALERAARQ | **Confirmado: regresión de v1.49.24. Corregido.** | `peldanos_recomendados` validaba fuera del try interactivo; la variante textual sí estaba protegida. Se prepara una candidata y se publica solo después de validarla. Se prueban cero, negativo, exceso, `1e308`, NaN e infinito, conservación del arranque y colocación posterior válida. |
| 002b: agarre de vista con comando inválido | **Confirmado el defecto de historial: paso vacío y pérdida de Rehacer. Pendiente de API.** | `CambioAgarreVista.do` captura ValueError; el modelo permanece intacto. History registra aun así la orden y vacía Rehacer. Se reproduce con una profundidad negativa, sin borrar el ancla durante un arrastre. Devolver None significa usar el agarre CAD nativo y no cancelar. Se entrega reproducción y propuesta al anfitrión, sin modificarlo ni publicarle comunicaciones. |
| 003: `layers.get` nulo y conversión de píxeles | **No demostrado.** | La tabla DXF real lanza DXFTableEntryError, subtipo de ValueError; no devuelve None. Los manejadores citados ya reciben esa excepción. `ToolController.px_to_space` existe en 0.8 y devuelve una magnitud, con protección de escala sin lienzo. No se convierte una falta de capa en autorización para editarla. |
| 004: panel del primer documento | **Parcial y corregido en los estados alcanzables.** | El contexto del mismo anfitrión consulta el documento activo; al repetir la orden en otra pestaña ya recalculaba bien. Sí podía usar handles de filas antiguas al hacer doble clic tras cambiar de dibujo, compartir el panel entre dos ventanas o exportar después de cerrar/cambiar el dibujo en el selector. Se comprueba identidad de documento, propietario y contexto antes de cada acción. No cambia ninguna fórmula CTE. |
| 005: 56 `next` y particiones virtuales fuera de History | **El recuento no prueba fallos. La irreversibilidad no se reproduce.** | Las búsquedas de nivel parten de un catálogo validado; las de recinto se ejecutan después de `espacio`, que exige un único IfcSpace. La guía se genera al reconstruir la vista. No se elige otra planta por defecto. El marcado de pendiente de IngeTrazo es estado derivado del mismo paso nativo; las pruebas de fallo/Deshacer/Rehacer conservan el estado anterior. Añadir otra orden History rompería el paso único. |
| 006: desviaciones de documentación | **Mixto.** | La promesa de operaciones con coma en SOLAR tenía base, con el matiz de 007. Los identificadores de instalación, reactor, XDATA y rutas de usuario tienen funciones distintas; no deben igualarse por un literal. Tapajuntas automáticos son el contrato ofrecido, no una elección unilateral de cara. Las carencias documentales alegadas se contrastan en 008. |
| 007: SOLAR e identidad | **SOLAR: confirmado con matices y corregido. Identidad: no es un defecto.** | Con punto decimal, el anfitrión ya expandía operaciones antes de llamar al plugin. Con `2,5+3,10`, podía separar comas como X,Y y convertirlo en `2,8,10`. Se usa `PluginSpec.input_filters` para las medidas escalares y `core.calc.evaluate`, sin otro intérprete ni eval. Se conservan Espacio/Intro, coordenadas, Escape y órdenes transparentes. Los nombres persistentes de datos y cachés no tienen que coincidir con la carpeta de instalación. |
| 008: documentos ausentes y APIs sin contrato | **No se sostiene como defecto de la entrega.** | Los catorce nombres enumerados existen en docs y se incluyen en el ZIP. El dosier de código es deliberadamente solo código; no sustituye al ZIP completo. `arq_shared` lo genera el empaquetador y se comprueba aislado. La API pública 0.8 está documentada en `docs/plugins.md` del anfitrión; los contratos adicionales se verifican contra sus fuentes vigentes. La lista mezcla además módulos de IngeTrazo con los de IngeCAD. |
| 009: seguimiento de v1.48.90 | **Requiere matices.** | Repite hipótesis sobre capas nulas, widgets y reversibilidad ya contrastadas. No se presenta la ausencia de una guarda como demostración de un fallo ni se atribuye una corrección a v1.49.24 sin comprobar el historial y la ruta completa. |

### Detalle de las desviaciones D1–D5 del apartado 006

- **D1:** la promesa de operaciones con coma en SOLAR tenía base; corregida
  mediante el filtro público de entrada, como se explica en 007.
- **D2:** la identidad instalable coincide con el cargador. El nombre del
  reactor y las rutas persistentes no son identificadores de instalación.
  No se renombra el almacenamiento del usuario por semejanza de literales.
- **D3:** `parametros_tapajuntas` normaliza interior/exterior a automático si
  recibe esos valores por llamada directa. La interfaz y el manual ofrecen
  automático o ninguno; no prometen una opción de una cara que luego cambie.
  Se conserva la decisión de producto, sin presentar su normalización como
  una nueva capacidad de la ficha.
- **D4:** el marcado pendiente de particiones virtuales es estado derivado del
  paso nativo y se restaura con él; su fallo y reversibilidad se vuelven a
  comprobar. El defecto de historial del agarre sí se confirma y permanece
  pendiente de la API pública, incluido el efecto sobre Rehacer.
- **D5:** paridad comprobada sobre PluginSpec y el manual: 85 órdenes base,
  48 variantes con guion y 133 filas. En perfil térmico hay 29 alias; la
  declaración contiene 74 MenuItem y 19 ToolbarItem y el catálogo, 138 piezas.
  Los catorce documentos enumerados como ausentes están en docs. El paquete
  incluye la copia generada arq_shared y comprueba su igualdad con las fuentes.

## Correcciones de esta versión

1. **ESCALERAARQ interactiva:** control completo de la candidata, incluidos los
   peldaños recomendados, sin perder medidas anteriores ni el punto de arranque.
2. **SOLAR:** operaciones y coma decimal resueltas antes del analizador de
   coordenadas mediante la API pública 0.8. No se añade el intérprete AST
   sugerido: se reutiliza el calculador público. También se contienen errores
   aritméticos que de otro modo podrían escapar antes de llegar al plugin.
3. **Panel no modal:** los handles pertenecen al dibujo evaluado. Tras cambiar
   de pestaña se actualiza y se exige elegir de nuevo en sus filas actuales.
   No se reutiliza el panel de otro propietario ni se exporta otro proyecto
   si cambia el documento durante la elección de ruta.
4. **Localizar desde órdenes:** se corrige un fallo adicional encontrado al
   ejecutar el recorrido real. `integrity.highlight` solo consultaba `services`,
   propio de ToolContext; las órdenes reciben PluginContext con `host.tools`.
   Ambos contextos públicos seleccionan y encuadran ahora el elemento. Las dos
   pruebas usan entidades DXF reales; una fallaba antes del cambio. No es una
   adaptación a versiones antiguas ni una alteración del anfitrión.

## Límite pendiente: cancelación del agarre

No se ha aplicado el cambio a `drop=None` sugerido por Google. El contrato de
0.8 lo define como «conservar el agarre nativo». No equivale a cancelar y no
resuelve el paso vacío. La reproducción muestra **cero cambios de modelo, un
paso añadido y pérdida del Rehacer disponible** al rechazar una profundidad
negativa. Se clasifica como defecto de historial de gravedad **media**: no
corrompe la geometría, pero el rechazo no debería invalidar acciones deshechas.
Mientras se resuelve, la ficha o la edición textual de la vista rechazan esa
misma medida antes de registrar una orden.

La propuesta `PROPUESTA_INGECAD_cancelacion_agarres.md` pide una respuesta pública
de cancelación que restaure la captura sin ejecutar ni registrar otra orden.
Se entrega para revisión, con **identificador pendiente**. No se modifica IngeCAD,
no se publica una incidencia ni una comunicación y no se simula la cancelación
con acceso a sus pilas internas. Este punto queda pendiente; no se oculta entre
las pruebas correctas.

## Mejoras de rendimiento propuestas por Google

Los barridos, triangulaciones y funciones largas merecen medición, pero no todos
son trabajo redundante. La lectura de vistas ya mantiene contexto por operación y
el contraste de materiales ya construye un índice local. Un índice global necesita
resolver también Undo/Redo, cambio de documento, capas, fases y datos externos.
No se introduce una caché transversal ni se reescriben los solucionadores solo
por un recuento de líneas o de complejidad. Se propone medir, por este orden:
previsualización de mobiliario, selección de cotas en modelos grandes y recorte
de vistas; después comparar una instantánea local o poda espacial con su resultado
analítico y su invalidación. No hay promesa de aceleración global sin ensayo.

## Pruebas y documentación

Las correcciones tienen sus pruebas y commits. Se conserva la batería completa,
la carga del instalable aislado, la comprobación de las carpetas canónicas y los
manuales completos Word/PDF/Markdown. Las pruebas nuevas separan contexto de panel
(cuyo evaluador puede simularse en ese ensayo) y cálculos normativos existentes;
no se presentan filas de prueba como certificados ni se cambian criterios CTE.
Los recintos siguen midiéndose por sus caras interiores. Solo se ensayan los
anfitriones vigentes: IngeCAD 0.8.0 e IngeTrazo 0.6.5.1.

Resultado final de la batería: **5.133 casos únicos: 5.127 correctos, 6 omitidos,
cero fallos**, distribuidos en 54 lotes. Son 35 casos nuevos sobre la entrega
anterior. Los omitidos requieren catálogos/IFC reales no aportados, un JSON
externo limpio, una copia separada de IngeTrazo con la propuesta R48B o el DXF
opcional de vistas; no se contabilizan como pruebas superadas.

El recorrido X11 con ventana real verifica la recuperación del desnivel, la
colocación posterior de la escalera, un triángulo analítico de 6 m² con medidas
compuestas y Deshacer/Rehacer y el cambio de documento del panel. Su evaluador
se sustituye explícitamente en la parte del panel para aislar el contexto; sus
filas dicen «Ensayo de contexto, sin cálculo normativo». No es una certificación
del cumplimiento del edificio. Se adjuntan capturas, dos DXF sintéticos y JSON
de resultados, además de los registros de fallo previo y corrección.

El manual tiene **47 capítulos, nueve figuras y 54 páginas PDF**. Los capítulos
están presentes en Word y PDF y ambos usan el mismo Markdown. Compilan los
244 módulos de producción; el inventario de 56 next sin defecto se conserva
como inventario, sin convertirlo en 56 incidencias.
