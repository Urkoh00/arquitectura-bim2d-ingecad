# Auditoría v1.48.72 — fase 6: rendimiento y responsabilidades

Base: **v1.48.77-dev**, `10501472a8ce67624570c8c1459d749d543f8337`.
Entrega: **v1.48.78-dev**. Fecha: 05-12-2026.

Se cierra la parte pendiente de la fase 6 del plan aceptado. Las tres
optimizaciones de amueblado integradas en fase 3 se conservan; no se reaplican.
No se cambia el motor de encuentros, el modelo geométrico ni el catálogo.

## Medidas reproducibles

```bash
python scripts/medir_fase6.py --tamanos 1 2 4 --repeticiones 5 \
  --modelos modelos_sinteticos --salida medidas
```

El banco crea DXF sintéticos y los vuelve a usar en ambas versiones: mismos
identificadores, entidades, geometría y parámetros. La cuadrícula tiene un
muro por lindero compartido, una puerta por celda y recintos de 4,70 × 4,70 m
entre caras interiores (22,09 m²). Se añade un recinto independiente de ensayo
«Aseo accesible» de 3 × 3 m para aislar el coste de su distribución. La columna
Recintos distingue la cuadrícula de ese recinto adicional; no es una simulación
normativa de un edificio completo. No se utilizan planos privados.

Se toma un calentamiento, cinco repeticiones sin perfilador y una captura de
operaciones con cProfile por flujo. La mediana es orientativa y depende de la
máquina. Las pruebas exigen contadores y equivalencia; nunca tiempos máximos.
La construcción del DXF y la del contrato quedan fuera de la medida de la vista;
esta mide exclusivamente el recorte y la proyección. La medida de regeneración
incluye Deshacer para volver al mismo modelo; se identifica así en el JSON.

| Recintos | Entidades | Lecturas propuesta (auto/baño) | Lecturas regenerar + Deshacer | Transformaciones de vista | Elementos al corte exacto |
|---:|---:|---:|---:|---:|---:|
| 1 + 1 | 27 | 55 → 28 | 573 → 485 | 480 → 64 | 5 → 3 |
| 4 + 1 | 90 | 181 → 91 | 1887 → 1596 | 1920 → 250 | 16 → 7 |
| 16 + 1 | 330 | 661 → 331 | 6879 → 5816 | 7392 → 946 | 56 → 7 |

Las **12 salidas JSON son idénticas byte a byte** a la base, incluidos registros,
identificadores, posiciones, omisiones, contornos y vistas. Los SHA-256 de los
DXF y las huellas canónicas de salida (sin el salto de línea final), muestras
de tiempo y contadores se incluyen en la entrega. SHA256SUMS verifica los bytes
exactos de cada archivo, incluido ese salto de línea.
En el caso mayor, las propuestas mantienen 32 intersecciones en autoamueblado
y 332 en baño: la mejora nueva elimina lectura repetida, sin alterar sus
criterios de colisión ni atribuirse la poda ya integrada en fase 3.

## Cambios y límites de invalidación

- **Amueblado y baño:** una lectura de entidades por propuesta se comparte con
  los barridos. La lectura individual del recinto suma una llamada. La lista
  no se guarda en el documento ni en una variable global. La función independiente
  de barridos mantiene su funcionamiento anterior si no recibe esa lectura.
- **Regeneración:** se leen juntos los cuatro tipos de detalles derivados,
  manteniendo el orden por categorías. El recuento de recintos reutiliza la
  lista ya recorrida. No se conserva una clasificación entre comandos; los
  diarios de capas, grupos, metadatos y Deshacer siguen siendo los existentes.
- **Vistas:** un contexto por llamada reutiliza coordenadas locales exactas
  de vértices compartidos. Una prueba conservadora de semiespacios descarta
  solo sólidos completamente fuera del alcance. El recorte exacto sigue
  decidiendo los candidatos; un muro largo que cruza la franja se conserva.
  La cámara recibida y los elementos permanecen intactos. La memoria temporal
  es proporcional a los vértices únicos del cálculo y se libera al terminar.

La selección por envolventes reduce en el caso mayor de 56 a 7 los elementos
que llegan al corte exacto. Se mantiene la rejilla local de ocultaciones que
ya existía. No se justifica un nuevo índice espacial persistente: exigiría
invalidez por edición, copia, borrado y Deshacer/Rehacer y añadiría un segundo
estado del modelo. El contexto temporal evita ese riesgo. No se afirma que la
ocultación de caras densas o cualquier producto N×M se conviertan en lineales.

## Separación de responsabilidades

`configuracion_ficha.py` lee el protocolo de controles sin importar Qt y
trabaja sobre una copia. `parameters_arq.validate_defaults` sigue siendo el
validador único y `parameters_arq` conserva la persistencia DXF. La ficha de
`bim_dialogs` delega la lectura sin copiar esa validación. Un valor rechazado
ya no deja modificado el diccionario recibido; también la lectura aceptada
devuelve una copia. Es una defensa comprobada de lectura, no una afirmación
de que la ficha nativa permita teclear valores fuera de sus rangos.

`vistas_huella.py` serializa los datos seleccionados; `vistas_estado.py` conserva
el alcance y la decisión de obsolescencia; la ficha presenta ese estado. La
serialización conserva el mismo esquema, UTF-8, orden, rechazo de no finitos y
bytes SHA-256, sin redondear geometría. No se introduce una migración ni se
marcan vistas correctas como obsoletas por cambiar el serializador.

La extracción es limitada a responsabilidades concretas. No se hace un cambio
masivo de formato ni se reescriben los motores para satisfacer una métrica.

## Verificación

**31 casos nuevos:** 15 fallan en la base exacta y pasan con el cambio;
16 son controles que ya pasaban. Incluyen contadores en tamaños crecientes,
giros de 0°, 30° y 90°, secciones/alzados frente al camino sin optimizar,
reutilización de cámara con otra geometría, lectura de fichas sin mutar su
entrada, y huella canónica. El banco se ensaya dos veces con el mismo DXF.

La copia CAD real de mobiliario, su reidentificación al regenerar, el borrado
y tres ciclos de Deshacer/Rehacer comprueban que cada propuesta lee el estado
actual y conserva los identificadores. Se comprueba también la regeneración
con tres ciclos, metadatos de recintos y áreas interiores sin cambios.
La lectura agrupada ignora tipos ajenos aunque no sean hashables y conserva
sus metadatos. Esta defensa se añade antes de reiniciar la batería definitiva.

El recorrido visible usa IngeCAD 0.8.0, Planos 2D: BLOQUE con cocina y baño
elevados, cuatro y catorce piezas respectivamente, PARAMETROSARQ, UNIONESARQ,
SECCIONARQ, ALZADOARQ y Actualizar. Conserva IDs, un único Deshacer por operación,
DXF sin errores, y ambas vistas al día. La entrega contiene capturas y DXF.
La batería completa se ejecuta con ARQ_PERFIL=termico y se identifica su commit
congelado. Solo se ensaya IngeTrazo 0.6.4.2; no se modifican los anfitriones.

Ruff: **1958 → 1957 avisos**, ninguno nuevo; se retira una duplicación de
ramas en la lectura extraída. El intercambio IFC sigue experimental. No se
emplean bibliotecas SketchUp, ni se publican PR o comunicaciones externas.
