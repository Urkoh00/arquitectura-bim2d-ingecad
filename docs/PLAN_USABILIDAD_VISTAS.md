# Implementación de las mejoras de vistas y manejo

Base inicial: v1.49.18-dev, `cdadc35f90fe38797dc84036d2a3d099265a6507`.
Solicitud del propietario: implementar por fases, generar una versión en cada
una y, al terminar la última, manuales completos en Word, PDF y Markdown.

La referencia de interacción es el estudio de OpenCalque entregado el 13-12-2026.
La implementación usa el modelo y las API públicas existentes de Arquitectura.
No se incorpora código del programa de referencia ni se modifican los anfitriones.

| Fase | Entrega | Alcance delimitado |
|---|---|---|
| 1 | v1.49.19-dev | Guías ortogonales editables, flechas, profundidad, ficha y paleta; separación de guía y dibujo. |
| 2 | v1.49.20-dev | Cámara de perspectiva existente editable: posición, objetivo, alturas, campo visual y recorrido geométrico. |
| 3 | v1.49.21-dev | Selección y edición del elemento fuente desde un alzado; referencias persistentes y elección ante ambigüedad. |
| 4 | v1.49.22-dev | Alzados interiores a partir de las caras interiores del recinto y gestión de vistas. |
| 5 | v1.49.23-dev | Coherencia de propiedades, recorrido de documentación hasta PDF y manuales completos en los tres formatos. |

Cada versión parte de la anterior, mantiene identidad y notas, incluye pruebas
con regresiones y un recorrido nativo cuando cambian gestos o controles.
El número exacto de versiones posteriores se fija al cerrar cada fase; no se
reservan versiones que puedan coincidir con una integración concurrente.

La cámara, la guía y la colocación del dibujo son conceptos distintos. Editar
una vista no modifica el modelo. Editar desde un alzado sí modifica su fuente
canónica y debe dejar las demás vistas diagnosticadas como desactualizadas.
Los recintos se miden por las caras interiores, nunca por ejes o envolventes.

La perspectiva es geométrica. No se incluyen imágenes fotorrealistas ni un
asistente de IA. La absorción normativa, las bases de precios y las zonas
climáticas siguen sus contratos y planes específicos, fuera de estas fases.

Las entregas se depositan en la rama autorizada del repositorio de entregas,
con ZIP instalable, fuentes, dosier MD, manual de la fase, informe, pruebas,
parche y SHA256SUMS. Los manuales finales se consolidan sobre el estado de la
última versión y no se limitan a un suplemento de novedades.


Las cinco fases están implementadas en las ramas de integración y depositadas
por versión en la rama de entregas. La última incluye el libro consolidado en
Word/PDF/Markdown y el recorrido hasta la impresión nativa. IFC, normativa,
catálogos externos y la absorción del otro módulo conservan sus planes propios.
