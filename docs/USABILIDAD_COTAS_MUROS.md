# Cotas editables de muros — v1.48.89-dev

Fecha: 06-12-2026. Base: v1.48.88-dev, `ca88f42`.

La selección de un único muro recto comparte los controles Qt, el aspecto,
las unidades y el ciclo de edición/cancelación de las cotas de carpintería.
No se añaden órdenes, diálogos, capas ni cotas persistentes al DXF.

## Medidas y anclaje

**Longitud de referencia** mide a → b de la referencia dirigida del muro;
no es una longitud libre de paramento. Se conserva a y se modifica b. La misma
operación de la paleta/agarres mantiene esquinas coincidentes y distancias de
carpinterías respecto al extremo fijo. Si un vecino gira, sus huecos se recalculan
con esa misma regla. La identidad de las fuentes y sus enlaces no cambia.

**Espesor** une dos caras longitudinales físicas enfrentadas. Se busca un tramo
común en los contornos actuales, ya cortados por vanos. Sus testigos no se sitúan
en un hueco ni se deducen de una caja XY. Si no queda tramo común se omite la
cota de espesor. El cambio conserva la referencia de dibujo. Si el tipo contiene
capas, la medida es de lectura: no se desliga implícitamente del catálogo.

## Integridad

Se rechazan medidas no finitas, nulas, negativas, huecos fuera del anfitrión,
referencias obsoletas, identidades duplicadas y fuentes incompletas. Selección,
revisión, capas y documento se comprueban antes de aplicar. La validación
geométrica y la edición de fuentes son las existentes, sin otra implementación.

Para esta interacción directa se preservan además los contactos que ya reconoce
el motor de encuentros: nodos, T a eje o cara y cruces. Si un cambio los pierde,
se rechaza y se pide ajustar explícitamente los muros involucrados. No se cambia
el trazado de un ramal para hacerle seguir una cota por inferencia. La comprobación se separa por bandas de altura con solape físico: un muro
pasante conserva sus contactos en la planta superior y dos muros a distinta
altura sin solape no aportan contactos falsos. Las curvas conservan sus herramientas.

Una aceptación ejecuta un solo comando arquitectónico con regeneración.
Deshacer/Rehacer conserva identificadores, carpinterías, contornos y recintos.
Las superficies se recalculan por las caras interiores, nunca por ejes. Una
cancelación o un rechazo no cambia el modelo ni el historial. Zoom solo reproyecta
la lectura actual; no resuelve otra vez el modelo.

## Pruebas y entrega

- `test_usabilidad7_cotas_muros.py`: tres referencias, giros, caras libres de vanos,
  esquina con carpinterías en ambos muros, capas, T/cruces, validación, historia,
  fuentes dañadas y recintos con áreas analíticas.
- `test_usabilidad7_interfaz.py`: edición desde el mismo control, cambio de muro
  a puerta sin etiquetas residuales, cancelación y caché de zoom.
- `ventana_usabilidad7.py`: clics nativos, ancho/longitud, esquina, recinto,
  Deshacer/Rehacer, rechazo, tipo con capas, puerta y DXF realmente reabierto con
  comparación del contrato. Se repite con la carpeta instalable aislada.
- Batería completa y recorridos de regresión de carpintería y perspectiva.
- Cuatro archivos habituales, informe, parches, capturas, evidencias y SHA256SUMS.

No cambia IngeCAD 0.8.0 ni IngeTrazo 0.6.4.2; no se prueban versiones anteriores.
El instalable conserva solo `arquitectura_ingecad` y `arquitectura_ingetrazo`.
El ZIP de fuentes conserva la estructura del repositorio para desarrollar.
