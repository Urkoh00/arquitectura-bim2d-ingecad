# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: tabla de umbrales numéricos con su valor, dominio y motivo originales.
"""No unifica dominios ni cambia los números de la v1.49.71.

Los criterios térmicos, de soldadura y de proyección se mantienen separados.
"""

#: m: Distancia de soldadura de vértices sin redondear.
COINCIDENCIA_VERTICES = 1e-07

#: m²: Descarta piezas de área numéricamente residual.
AREA_RESIDUAL_POLIGONO = 1e-12

#: m: Distancia a la cuerda para reconocer un quiebro.
ALINEACION_VERTICES = 1e-08

#: m: Tolerancia de unión de los ejes antes de resolver encuentros.
ENCUENTRO_MUROS = 0.001

#: criterios del trazado: Umbral del trazado recto conservado.
TRAZADO_RECTO = 1e-09

#: criterios del trazado curvo: Umbral del trazado curvo conservado, independiente del recto.
TRAZADO_CURVO = 1e-09

#: m: Coincidencia geométrica en la proyección.
GEOMETRIA_VISTAS = 1e-07

#: m: Diferencia de profundidad que permite ocultar una arista.
PROFUNDIDAD_VISTAS = 1e-06

#: m: Flecha máxima al discretizar un arco.
FLECHA_DISCRETIZACION_CURVA = 0.001

#: m: Soldadura de sólidos; conserva su valor distinto del de vértices.
SOLDADURA_SOLIDOS = 1e-06

#: m: Reconoce un punto sobre el borde del recinto.
PUNTO_EN_CONTORNO_RECINTO = 1e-07

#: criterios del marco: Detecta cambios del marco, sin alterar sus comparaciones.
CONCILIACION_MARCO = 1e-09

#: m: Encuentros y cortes al editar tramos.
EDICION_TRAMOS_MURO = 1e-06

#: m: Admite un clic ajustado a la cara del muro.
DESIGNACION_CARA_MURO = 0.001

#: m: Oculta longitudes residuales en la cota temporal.
COTA_TEMPORAL_MINIMA = 0.0001

#: m: Banda vertical que utiliza el modelo térmico actual.
COINCIDENCIA_NIVEL_TERMICO = 0.3

#: m: Longitud mínima del eje que admite la creación.
EJE_CREACION_MURO = 1e-05

#: m: Longitud mínima usada por la auditoría; no se unifica con la creación.
EJE_AUDITORIA_MURO = 1e-05

#: m: Discrepancia admisible entre eje CAD y registro BIM.
AJUSTE_CAD_AUDITORIA = 1e-05

#: criterios de la rejilla: Umbral numérico previo de comparaciones de la rejilla.
PRECISION_REJILLA = 1e-09

#: criterios de acotación: Evita dimensiones y direcciones residuales en las cotas.
PRECISION_ACOTACION = 1e-09

#: criterios del esqueleto: Umbral previo para eventos y frente de cubierta; no se cambia el algoritmo.
PRECISION_ESQUELETO = 1e-09

#: criterios de pasos: Comparaciones del motor de pasos de muro.
PRECISION_PASOS = 1e-09

#: criterios de carpintería curva: Conserva las comparaciones de coincidencia del motor curvo.
PRECISION_CARPINTERIA_CURVA = 1e-09

#: criterios de armario: Conserva el umbral numérico de encaje del armario.
PRECISION_ARMARIOS = 1e-09

#: criterios de edición: Conserva los umbrales de orientación de la edición de muros.
PRECISION_OPERACIONES_MURO = 1e-09

#: criterios de designación: Conserva la decisión de orientación y coincidencia al designar curvas.
PRECISION_DESIGNACION_CURVA = 1e-09

#: criterios de designación: Conserva las comparaciones de designación del pilar.
PRECISION_DESIGNACION_PILAR = 1e-09

#: criterios de conversión: Conserva la separación de tramos del conversor de planos.
PRECISION_CONVERSION_PLANO = 1e-08

#: criterios de perspectiva: Conserva las comparaciones de la proyección geométrica.
PRECISION_PROYECCION_PERSPECTIVA = 1e-09

#: m: Admisión de un hueco dentro de su muro, con el umbral anterior de opening_record.
ENCAJE_HUECO_MURO = 1e-08

#: m: Agrupa espesores de tipos al presentarlos; no modifica el espesor calculado.
AGRUPACION_ESPESORES_TIPO = 1e-06

#: m: Coherencia entre espesor declarado y suma de capas, sin sustituir el dato coherente.
COHERENCIA_ESPESOR_TIPO = 1e-06

DOMINIOS = {
    'ENCAJE_HUECO_MURO': (ENCAJE_HUECO_MURO, 'm', 'architectural_v10', 'Admisión de un hueco dentro del muro, conservando el umbral anterior.'),
    'AGRUPACION_ESPESORES_TIPO': (AGRUPACION_ESPESORES_TIPO, 'm', 'parameters_arq', 'Agrupación visual de espesores sin redondear los datos.'),
    'COHERENCIA_ESPESOR_TIPO': (COHERENCIA_ESPESOR_TIPO, 'm', 'parameters_arq', 'Conserva el espesor declarado coherente al normalizar un tipo existente.'),
    'COINCIDENCIA_VERTICES': (COINCIDENCIA_VERTICES, 'm', 'geom/soldadura', 'Distancia de soldadura de vértices sin redondear.'),
    'AREA_RESIDUAL_POLIGONO': (AREA_RESIDUAL_POLIGONO, 'm²', 'geom/polygon', 'Descarta piezas de área numéricamente residual.'),
    'ALINEACION_VERTICES': (ALINEACION_VERTICES, 'm', 'geom/polygon', 'Distancia a la cuerda para reconocer un quiebro.'),
    'ENCUENTRO_MUROS': (ENCUENTRO_MUROS, 'm', 'geom/junctions', 'Tolerancia de unión de los ejes antes de resolver encuentros.'),
    'TRAZADO_RECTO': (TRAZADO_RECTO, 'criterios del trazado', 'geom/drafting', 'Umbral del trazado recto conservado.'),
    'TRAZADO_CURVO': (TRAZADO_CURVO, 'criterios del trazado curvo', 'geom/curved_drafting', 'Umbral del trazado curvo conservado, independiente del recto.'),
    'GEOMETRIA_VISTAS': (GEOMETRIA_VISTAS, 'm', 'geom/vistas', 'Coincidencia geométrica en la proyección.'),
    'PROFUNDIDAD_VISTAS': (PROFUNDIDAD_VISTAS, 'm', 'geom/vistas', 'Diferencia de profundidad que permite ocultar una arista.'),
    'FLECHA_DISCRETIZACION_CURVA': (FLECHA_DISCRETIZACION_CURVA, 'm', 'geom/curves', 'Flecha máxima al discretizar un arco.'),
    'SOLDADURA_SOLIDOS': (SOLDADURA_SOLIDOS, 'm', 'geom/solids', 'Soldadura de sólidos; conserva su valor distinto del de vértices.'),
    'PUNTO_EN_CONTORNO_RECINTO': (PUNTO_EN_CONTORNO_RECINTO, 'm', 'geom/spaces', 'Reconoce un punto sobre el borde del recinto.'),
    'CONCILIACION_MARCO': (CONCILIACION_MARCO, 'criterios del marco', 'frame', 'Detecta cambios del marco, sin alterar sus comparaciones.'),
    'EDICION_TRAMOS_MURO': (EDICION_TRAMOS_MURO, 'm', 'muros_edicion', 'Encuentros y cortes al editar tramos.'),
    'DESIGNACION_CARA_MURO': (DESIGNACION_CARA_MURO, 'm', 'muros_interaccion', 'Admite un clic ajustado a la cara del muro.'),
    'COTA_TEMPORAL_MINIMA': (COTA_TEMPORAL_MINIMA, 'm', 'temp_dims', 'Oculta longitudes residuales en la cota temporal.'),
    'COINCIDENCIA_NIVEL_TERMICO': (COINCIDENCIA_NIVEL_TERMICO, 'm', 'he_global_modelo', 'Banda vertical que utiliza el modelo térmico actual.'),
    'EJE_CREACION_MURO': (EJE_CREACION_MURO, 'm', 'architectural_v10', 'Longitud mínima del eje que admite la creación.'),
    'EJE_AUDITORIA_MURO': (EJE_AUDITORIA_MURO, 'm', 'integrity', 'Longitud mínima usada por la auditoría; no se unifica con la creación.'),
    'AJUSTE_CAD_AUDITORIA': (AJUSTE_CAD_AUDITORIA, 'm', 'quality', 'Discrepancia admisible entre eje CAD y registro BIM.'),
    'PRECISION_REJILLA': (PRECISION_REJILLA, 'criterios de la rejilla', 'grids', 'Umbral numérico previo de comparaciones de la rejilla.'),
    'PRECISION_ACOTACION': (PRECISION_ACOTACION, 'criterios de acotación', 'cotas', 'Evita dimensiones y direcciones residuales en las cotas.'),
    'PRECISION_ESQUELETO': (PRECISION_ESQUELETO, 'criterios del esqueleto', 'geom/esqueleto_cubierta', 'Umbral previo para eventos y frente de cubierta; no se cambia el algoritmo.'),
    'PRECISION_PASOS': (PRECISION_PASOS, 'criterios de pasos', 'geom/pasos', 'Comparaciones del motor de pasos de muro.'),
    'PRECISION_CARPINTERIA_CURVA': (PRECISION_CARPINTERIA_CURVA, 'criterios de carpintería curva', 'curved_carpentry', 'Conserva las comparaciones de coincidencia del motor curvo.'),
    'PRECISION_ARMARIOS': (PRECISION_ARMARIOS, 'criterios de armario', 'cabinets', 'Conserva el umbral numérico de encaje del armario.'),
    'PRECISION_OPERACIONES_MURO': (PRECISION_OPERACIONES_MURO, 'criterios de edición', 'wall_operaciones', 'Conserva los umbrales de orientación de la edición de muros.'),
    'PRECISION_DESIGNACION_CURVA': (PRECISION_DESIGNACION_CURVA, 'criterios de designación', 'curve_tools', 'Conserva la decisión de orientación y coincidencia al designar curvas.'),
    'PRECISION_DESIGNACION_PILAR': (PRECISION_DESIGNACION_PILAR, 'criterios de designación', 'column_tools', 'Conserva las comparaciones de designación del pilar.'),
    'PRECISION_CONVERSION_PLANO': (PRECISION_CONVERSION_PLANO, 'criterios de conversión', 'conversion_plan', 'Conserva la separación de tramos del conversor de planos.'),
    'PRECISION_PROYECCION_PERSPECTIVA': (PRECISION_PROYECCION_PERSPECTIVA, 'criterios de perspectiva', 'geom/perspectiva', 'Conserva las comparaciones de la proyección geométrica.'),
}
