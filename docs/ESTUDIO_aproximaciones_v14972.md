# Estudio de las aproximaciones numéricas de la v1.49.72

Los motores no se modifican. El ensayo reproducible es `python -m scripts.estudiar_aproximaciones`, con el repositorio de IngeCAD en `PYTHONPATH`. Los resultados completos están en `evidencias_v14972/aproximaciones.json`. Son casos matemáticos, no verificaciones nuevas del CTE.

## Paso fijo al atravesar la envolvente

Se comparan ocho configuraciones de sólidos con su primera salida exacta: una capa, capas contiguas y solapadas, giro de 30°, una discontinuidad de 2 mm, una lámina mucho menor que el paso y los dos lados del alcance de 3 m. Las salidas exactas proceden de los intervalos conocidos del rayo, no de otro muestreo.

El error no tiene una cota general igual a 1 cm. El muestreo puede saltarse una cámara de aire más estrecha que el paso y alcanzar otro sólido posterior. Además, una salida entre la última muestra y los 3 m puede confundirse con haber agotado el alcance. La lámina muy fina muestra la sobreestimación de su espesor. El JSON declara por separado la distancia y la coincidencia del alcance; un resultado `null` no se convierte en distancia cero.

Propuesta para otra versión: intersección exacta del rayo con las aristas de cada polígono, clasificación de los intervalos interiores y unión de los intervalos contiguos desde el origen. El primer intervalo exterior da la distancia de salida. Se puede construir con operaciones vectoriales y las tolerancias geométricas existentes, sin añadir dependencias. Antes de adoptarlo hay que decidir el tratamiento de la sonda inicial, las cámaras, las tangencias y la salida exactamente a 3 m, y aprobar el cambio de resultados térmicos.

## Superficie de captura por 1500 franjas

Se comparan siete casos de área exacta conocida: cuadrado, triángulo, triángulo girado, plantas idénticas a distinta altura, unión disjunta, coordenadas UTM y una relación de aspecto extrema. Para un polígono convexo ampliado con arcos circulares, la fórmula de Steiner es `A + P*r + pi*r²`; para copias se toma el radio mayor y, en la unión disjunta, se suman las áreas.

Los máximos del JSON solo describen esos casos; no constituyen una cota para polígonos cóncavos ni para uniones arbitrarias. El caso muy estrecho y largo expone la dependencia del error respecto de la extensión vertical del conjunto.

La fórmula de Steiner sería exacta y sin dependencias para un único contorno convexo. No resuelve por sí sola el caso general actual de contornos solapados con radios distintos: no debe sumarse la fórmula de cada planta. Una alternativa general exige una unión de segmentos y arcos, con tratamiento robusto de intersecciones. No se propone sustituir todas las franjas por la fórmula de un solo polígono. Claude debe decidir si interesa un camino analítico limitado a convexos demostrados o una integración adaptativa con control de error; ambos cambiarían resultados normativos y quedan fuera de esta versión.

## Máximos observados

En estos casos, el mayor error finito de salida es **0,5950004 m**, al saltar la discontinuidad de 2 mm. La salida exacta a 2,999 m se clasifica como alcance agotado, y se declara aparte: no entra en un máximo de diferencias finitas. En captura, el máximo absoluto es **0,0085841 m²**; el máximo relativo es **0,0004061 %**, en otro caso. No son cotas generales ni justifican cambiar el motor sin revisar los criterios físicos con Claude.
