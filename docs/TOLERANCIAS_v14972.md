# Criterios numéricos centralizados

Esta entrega reúne treinta criterios de 28 módulos. Cada entrada conserva su número y su dominio. `evidencias_v14972/tolerancias_semantica.json` comprueba por AST que, al expandir los nombres a sus valores y retirar solo los imports de la tabla, los 28 módulos son idénticos a los anteriores a esta sustitución.

| Nombre | Valor | Dominio | Procedencia | Motivo |
| --- | --- | --- | --- | --- |
| `COINCIDENCIA_VERTICES` | `1e-07` | m | `geom/soldadura` | Distancia de soldadura de vértices sin redondear. |
| `AREA_RESIDUAL_POLIGONO` | `1e-12` | m² | `geom/polygon` | Descarta piezas de área numéricamente residual. |
| `ALINEACION_VERTICES` | `1e-08` | m | `geom/polygon` | Distancia a la cuerda para reconocer un quiebro. |
| `ENCUENTRO_MUROS` | `0.001` | m | `geom/junctions` | Tolerancia de unión de los ejes antes de resolver encuentros. |
| `TRAZADO_RECTO` | `1e-09` | criterios del trazado | `geom/drafting` | Umbral del trazado recto conservado. |
| `TRAZADO_CURVO` | `1e-09` | criterios del trazado curvo | `geom/curved_drafting` | Umbral del trazado curvo conservado, independiente del recto. |
| `GEOMETRIA_VISTAS` | `1e-07` | m | `geom/vistas` | Coincidencia geométrica en la proyección. |
| `PROFUNDIDAD_VISTAS` | `1e-06` | m | `geom/vistas` | Diferencia de profundidad que permite ocultar una arista. |
| `FLECHA_DISCRETIZACION_CURVA` | `0.001` | m | `geom/curves` | Flecha máxima al discretizar un arco. |
| `SOLDADURA_SOLIDOS` | `1e-06` | m | `geom/solids` | Soldadura de sólidos; conserva su valor distinto del de vértices. |
| `PUNTO_EN_CONTORNO_RECINTO` | `1e-07` | m | `geom/spaces` | Reconoce un punto sobre el borde del recinto. |
| `CONCILIACION_MARCO` | `1e-09` | criterios del marco | `frame` | Detecta cambios del marco, sin alterar sus comparaciones. |
| `EDICION_TRAMOS_MURO` | `1e-06` | m | `muros_edicion` | Encuentros y cortes al editar tramos. |
| `DESIGNACION_CARA_MURO` | `0.001` | m | `muros_interaccion` | Admite un clic ajustado a la cara del muro. |
| `COTA_TEMPORAL_MINIMA` | `0.0001` | m | `temp_dims` | Oculta longitudes residuales en la cota temporal. |
| `COINCIDENCIA_NIVEL_TERMICO` | `0.3` | m | `he_global_modelo` | Banda vertical que utiliza el modelo térmico actual. |
| `EJE_CREACION_MURO` | `1e-05` | m | `architectural_v10` | Longitud mínima del eje que admite la creación. |
| `EJE_AUDITORIA_MURO` | `1e-05` | m | `integrity` | Longitud mínima usada por la auditoría; no se unifica con la creación. |
| `AJUSTE_CAD_AUDITORIA` | `1e-05` | m | `quality` | Discrepancia admisible entre eje CAD y registro BIM. |
| `PRECISION_REJILLA` | `1e-09` | criterios de la rejilla | `grids` | Umbral numérico previo de comparaciones de la rejilla. |
| `PRECISION_ACOTACION` | `1e-09` | criterios de acotación | `cotas` | Evita dimensiones y direcciones residuales en las cotas. |
| `PRECISION_ESQUELETO` | `1e-09` | criterios del esqueleto | `geom/esqueleto_cubierta` | Umbral previo para eventos y frente de cubierta; no se cambia el algoritmo. |
| `PRECISION_PASOS` | `1e-09` | criterios de pasos | `geom/pasos` | Comparaciones del motor de pasos de muro. |
| `PRECISION_CARPINTERIA_CURVA` | `1e-09` | criterios de carpintería curva | `curved_carpentry` | Conserva las comparaciones de coincidencia del motor curvo. |
| `PRECISION_ARMARIOS` | `1e-09` | criterios de armario | `cabinets` | Conserva el umbral numérico de encaje del armario. |
| `PRECISION_OPERACIONES_MURO` | `1e-09` | criterios de edición | `wall_operaciones` | Conserva los umbrales de orientación de la edición de muros. |
| `PRECISION_DESIGNACION_CURVA` | `1e-09` | criterios de designación | `curve_tools` | Conserva la decisión de orientación y coincidencia al designar curvas. |
| `PRECISION_DESIGNACION_PILAR` | `1e-09` | criterios de designación | `column_tools` | Conserva las comparaciones de designación del pilar. |
| `PRECISION_CONVERSION_PLANO` | `1e-08` | criterios de conversión | `conversion_plan` | Conserva la separación de tramos del conversor de planos. |
| `PRECISION_PROYECCION_PERSPECTIVA` | `1e-09` | criterios de perspectiva | `geom/perspectiva` | Conserva las comparaciones de la proyección geométrica. |

No se unifican criterios que hoy difieren: el encuentro de muros emplea 0,001 m, la soldadura de sólidos 0,000001 m y la de vértices 0,0000001 m. Tampoco se igualan la coincidencia entre plantas térmicas (0,30 m) y la profundidad de ocultación de vistas (0,000001 m). Esa diferencia es previa a la entrega; modificarla exige revisar por separado cada algoritmo con Claude.

La tabla no convierte dimensiones de piezas ni límites reglamentarios en tolerancias. Tampoco reescribe los módulos reservados. Permanecen literales locales de otros algoritmos: clasificarlos por el número escrito, sin fijar antes su dominio, no justifica compartirlos con estos criterios. No se afirma que se hayan eliminado todos los literales numéricos del repositorio.
