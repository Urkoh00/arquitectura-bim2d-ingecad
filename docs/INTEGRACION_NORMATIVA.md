# Preparación de la integración del programa normativo traducido desde LISP

## Decisión de esta entrega

Se ofrecen los modos acumulativos **2D**, **2D+BIM** y **2D+BIM+Normativa**.
El código interno conserva `planos`, `bim` y `termico`; `NORMATIVA` es el alias
semántico del tercero. La preferencia se guarda en QSettings, fuera del DXF,
y se aplica al reiniciar IngeCAD porque la API pública registra menús al cargar.
Los datos y las identidades de los objetos no cambian de un modo a otro.
No se duplica un modelo «2D» y otro «normativo».

## Base que debe conservar la fusión

- Geometría y cantidades: `exchange.build`, `esquemas_modelo`, `frame` y módulos
  de geometría actuales. El proveedor de normativa recibe una **copia de lectura**
  de datos en metros, m² y m³; no vuelve a medir por los ejes. Los recintos se
  delimitan por las caras interiores reales y sus particiones virtuales.
- Datos de proyecto: `parameters_arq`, `datos_partida`, `usos` y bibliotecas de
  materiales actuales. No sustituir automáticamente una zona climática ni deducir
  un uso DB-SI a partir de un uso DB-HE. Las ausencias se comunican como pendientes.
- Resultados: el panel existente `cumplimiento` ya distingue documento, artículo,
  exigencia, estado, valor, límite, detalle, alcance y ayuda orientativa. El nuevo
  programa debe adaptarse a esa estructura, conservando resultados por elemento
  y su id/handle para localizarlo. No crear un segundo panel con criterios distintos.
- Validación e interfaz: la ficha, la paleta y las variantes con guion deben usar
  las mismas validaciones. Las comprobaciones de normativa se ofrecen únicamente
  en el tercer modo. La ocultación no elimina datos existentes.

## Condiciones para aceptar cada módulo traducido

1. Inventariar sus fórmulas, tablas, supuestos, unidad de cada magnitud y ámbito
   de aplicación. Registrar URL oficial, artículo, edición y fecha de contraste;
   conservar la procedencia y licencia del código. Una traducción correcta de
   LISP a Python no prueba que una regla sea normativa ni que esté vigente.
2. Reutilizar o sustituir de forma explícita una comprobación existente. Elegir
   una única implementación; no sumar resultados contradictorios de dos motores.
3. Declarar los datos mínimos y rechazar valores no finitos, unidades desconocidas,
   estados ambiguos y catálogos no identificados. Si faltan uso, ocupación o una
   excepción, el resultado queda pendiente/revisar, nunca «cumple» por defecto.
4. Cada resultado debe indicar alcance y condiciones no comprobadas. Las ayudas
   orientativas no constituyen una certificación del edificio ni un certificado
   energético. No emplear un semáforo verde para requisitos no implementados.
5. Ejecutar casos analíticos independientes, fronteras a ambos lados del límite,
   datos ausentes y excepciones de aplicación. Probar también el modo 2D: ningún
   cambio de modo debe modificar geometría, cantidades, ids o datos guardados.
6. Las propuestas de corrección geométrica se muestran primero; solo se aplican
   por acción expresa y una transacción con Deshacer/Rehacer. Evaluar es leer.
7. Los módulos de cálculo deben cargar sin IngeCAD ni IngeTrazo y sin ventanas.
   No ejecutar LISP ni código recibido dinámicamente desde el modelo. Cuando se
   reciba el Python traducido, revisar dependencias y añadir su adaptador explícito.

## Lo que esta versión no presupone

El programa traducido no se ha recibido en este encargo: no se integra un sustituto
imaginado ni se anuncian sus comprobaciones como disponibles. El modo Normativa
ofrece el conjunto parcial actual y deja documentado el punto de unión para la
fusión posterior. Esta entrega contrasta específicamente las indicaciones de
escaleras modificadas con el DB-SUA oficial; no revalida toda la legislación
estatal y autonómica ni todas las tablas térmicas del plugin.
