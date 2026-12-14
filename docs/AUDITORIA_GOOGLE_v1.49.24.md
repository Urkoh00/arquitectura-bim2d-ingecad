# Contraste de la auditoría Google y correcciones v1.49.24-dev

Fecha: 14-12-2026. Base de trabajo: v1.49.23-dev, `791a335`.
El documento recibido analiza **v1.49.18-dev**, no la última entrega. El `main`
público accesible sigue en `b33c425`; el repositorio privado no está accesible en esta sesión. Se
conserva por tanto la última entrega desarrollada y publicada, v1.49.23, sin
sustituir `main`. La nueva versión queda en su rama de integración y de entregas.
Sus propuestas se han considerado hipótesis, no instrucciones de implementación.
La revisión se limita a este informe y sus rutas relacionadas; no acredita la
corrección total del plugin ni el cumplimiento normativo.

## Resultado por hallazgo

| Hallazgo de Google | Veredicto sobre la base vigente | Acción y evidencia |
| --- | --- | --- |
| HC-01: escaleras fuera del reactor, sincronización y captura de bloqueo | **Confirmado, prioridad alta.** Una copia podía conservar identidad y la metadata de posición no se reconciliaba con la orden CAD. El catálogo de niveles sí incluía `stair`; no faltaba en todos los subsistemas. | Escaleras en `reactor.KINDS`, `sync.KINDS`, captura de bloqueos, capas de planta y nombre del diagnóstico. Pruebas de COPY, MIRROR, ROTATE con copia, movimiento, UNIONESARQ, dos plantas con estados de capa y un Deshacer/Rehacer con UUID estable. |
| HC-01: escala vertical de escalera | **Confirmado parcialmente.** No bastaba multiplicar un desfase: una escala podía separar las medidas del modelo y el símbolo CAD. | Semejanza en planta y escala Z positiva transforman anchura, huella, mesetas, ojo, desnivel y losa; conservan contrahuellas. Desfase referido al plano fijo de nivel, como el mobiliario. Lectura, sólido y edición posterior coherentes. Deformación no uniforme/inversión Z: diagnóstico explícito, sin sólido supuesto. |
| HC-02: `next`, errores de entrada y vista previa de escalera | **Mixto.** Los dos `next` del nivel activo están respaldados por `levels.load/validate`. La medida booleana y la terminación de la variante textual sí se reproducen. La vista previa tiene mínimo 300×180; no se ha reproducido la escala negativa propuesta. | Rechazo de booleanos en medidas y `ErrorValidacionCampo` para repetir el campo, sin cerrar la orden ni sustituir sus opciones válidas; también con desnivel finito extremo `1e308`. No se asigna silenciosamente la primera planta como sugería el informe. |
| HC-03: `PerspectivaTool` termina insertando con `datos=None` | **No se reproduce.** Ante la opción inválida permanece `esperando`; `on_point` rechaza la inserción antes de usar los datos. | Prueba con Marco `1e-300`, negativo, NaN, infinito y texto; clic bloqueado y recuperación escribiendo un valor válido. Se conserva el control existente. |
| HC-04: división por cero y asimetría paleta/cota | **Mixto.** La ruta de paleta valida el muro antes de dividir; extremos coincidentes producen mensaje y ninguna mutación. Sí se reproduce que una T protegida por la cota podía desconectarse desde la paleta. | Paleta y cotas comparten `conservar_encuentros` al editar el trazado (longitud, espesor, referencia o centro), incluida T a cara y cruce. Los cambios expresos de planta o altura conservan su funcionamiento propio. Rechazo antes de escribir, selección sin cambios e historia sin entrada vacía; alargar conserva el encuentro y es reversible. |
| HC-05: tapajuntas «ambas» | **No es un defecto en el comportamiento ofrecido.** La ficha ofrece cálculo automático según cerco/espesor o ausencia; no promete una cara para sustituirla después. | Se conserva la solución constructiva y el umbral configurable por el proyectista. Los 20 cm no se convierten en una constante obligatoria. Pruebas existentes de geometría, dos caras, espesores y parámetro. |
| HC-06: límite superior de la manilla vertical | **Confirmado en la función de piezas; impacto acotado.** `openings.alturas_manillas` ya comprueba arriba y abajo en la ruta habitual. | `manillas.piezas` recibe la misma defensa superior. Se mantiene la L de 5/12 cm y sección de 12 mm, sin encoger para caber. Pruebas de contacto exacto y excesos superiores mayores que TOLERANCIA. |
| HC-07: excepciones y todos los `next` sin defecto | **Generalización no demostrada.** `layers.get` ausente lanza `ValueError`, ya capturado; no devuelve `None`. Los anfitriones vigentes tienen Qt. El número de llamadas no demuestra un estado alcanzable. | Revisión de invariantes y pruebas de capas, datos dañados y órdenes. No se añade compatibilidad para anfitriones sin Qt ni sustituciones automáticas de nivel. La paleta ya informa del hueco huérfano en esta base. |
| HC-08: geometría redondeada, GML e historial de particiones virtuales | **Mixto.** Las comparaciones con `round` son reales: ocultan desplazamientos mayores que la tolerancia y separan puntos coincidentes junto a fronteras decimales. El identificador GML sin validar puede producir XML inválido. La derivación de particiones fuera de otra orden History es deliberada y debe comprobarse por su resultado al deshacer. | Soldador compartido, contornos cíclicos y diagnóstico de aristas dañadas sin interrumpir ARQVALIDAR; GML con identificador validado y DTD rechazado por parser incluso en UTF-16. Recorrido de partición inválida/Deshacer/Rehacer con anfitrión real. No se demuestra lectura de entidades externas por el parser anterior ni se presenta como explotación confirmada. |

La tolerancia sigue siendo la del módulo común `geom/soldadura.py`:
**1e-7 m**, no los 1e-6 m citados por Google. No se aumenta para ocultar diferencias.

## Documentación y estructura

- El manual completo de v1.49.23 ya describe los tres perfiles y las escaleras.
  Las contradicciones del informe contra documentación anterior no se reintroducen.
- `id="arquitectura_ingecad"` coincide con la carpeta de instalación. El nombre
  interno del reactor no sustituye al propietario que registra el cargador.
  El paquete se carga de forma aislada en ambos anfitriones antes de entregarlo.
- `_arqbim_sync` es un adaptador del anfitrión IngeTrazo: importar su History
  allí es legítimo. Los módulos geométricos compartidos no importan IngeCAD.
- Se actualiza la convención vigente de la guía a IngeTrazo 0.6.5.1 y se retira
  la frase obsoleta «ambas versiones de IngeCAD». No se ensayan versiones viejas.

## Rendimiento y mantenimiento

Confirmado: `catalogo_constructivo.contrastar` reconstruía el índice completo de
materiales en cada capa. Ahora construye uno local por contraste, sin caché global.
La prueba de 25 capas acredita **una** construcción frente a **25**, conserva los
resultados y prueba que otra biblioteca ambigua no hereda ese índice. No se cambia
ninguna fórmula térmica ni prioridad de fuentes. Esta es una reducción de trabajo
medida por operaciones, no una promesa de aceleración global del programa.

Los recuentos de funciones largas y complejidad sirven para priorizar revisiones,
pero no justifican una reescritura masiva en esta corrección. La separación futura
por responsabilidades debe preservar las pruebas de contrato, identidad e historia.
No se han aplicado en bloque las listas de excepciones o de `next`: ocultar un nivel
perdido eligiendo otro degradaría la integridad del proyecto.

## Pruebas y alcance

Cada corrección tiene su commit y su prueba. La entrega conserva los registros
rojo/verde de las reproducciones, el resultado de la batería completa y el recorrido
en ventana nativa, además de parches contra la base y SHA256SUMS. Se comprueba solo
IngeCAD 0.8.0 e IngeTrazo 0.6.5.1. Las capturas son de Linux/X11 con OpenGL; no se
presentan como ensayo de los binarios Windows/macOS. No se modifican los anfitriones.

Los recintos mantienen el cálculo por caras interiores. La deducción por escaleras
sigue siendo manual; no se cambia a partir de una afirmación del informe sin fijar
antes la regla de medición aplicable. La normativa y su absorción siguen separadas.


## Resultado final de verificación

- **5.098 casos únicos: 5.092 correctos, 6 omitidos y 0 fallos.** 54 lotes de
  batería completa; las repeticiones del observador y la paleta se consolidan
  por identificador de prueba, sin sumarlas otra vez. La revisión final añade
  dos regresiones para cambios expresos de planta y altura; las 109 pruebas
  afectadas de paleta, cotas y edición desde vistas vuelven a pasar.
- **244 módulos fuente compilan.** Inventario estático actual: 56 `next` sin
  segundo argumento, que no equivalen a 56 fallos ni a 56 búsquedas de planta.
- **Instalación aislada:** 60 módulos compartidos idénticos y carga correcta
  de las dos carpetas canónicas, sin modificar los anfitriones.
- **IngeCAD visible con OpenGL:** escaleras recta/L/U, copia y escala con
  Deshacer/Rehacer, ficha y ocho PDF nativos. Control no imprimible sin tinta.
- **IngeTrazo visible con OpenGL:** partición virtual y dos recintos de
  18,095 m² / 54,285 m³, con tres ciclos Deshacer/Rehacer. El caso inválido
  recupera el estado previo y vuelve a pendiente al rehacer en su prueba nativa.
- **Manual completo:** Word, PDF y Markdown; 53 páginas A4, 47 capítulos,
  nueve figuras y las 133 órdenes vigentes. Extracción del PDF sin errores.

La interrupción puntual de la conexión del ejecutor no detuvo la batería;
se comprobó su proceso y se conservaron los lotes completados, sin relanzarlos.
