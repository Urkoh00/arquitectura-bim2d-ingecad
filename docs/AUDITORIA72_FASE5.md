# Auditoría v1.48.72 — fase 5: documentación y defensas de representación

Base v1.48.75-dev (`dacd7a8`). Se abordan 010, 011 y la parte justificada de
007. La fase 4 y el resto de la fase 6 continúan pendientes.

## Referencia generada de órdenes

`scripts/inventario_ordenes.py` carga el plugin mediante IngeCAD y obtiene la
especificación de cada perfil. Escribe `docs/INVENTARIO_ORDENES.json` y el bloque
marcado del manual. `--comprobar` no escribe: falla si los archivos no coinciden
con el programa. Las pruebas comparan conjuntos completos de órdenes, alias,
menús y barras, además de detectar una barra alterada y marcadores ausentes.
El generador restaura el perfil del proceso y guarda el texto en UTF-8.

El inventario distingue órdenes registradas de órdenes ofrecidas: una función
que solo avisa de que requiere otro perfil no cuenta como disponible. Mantiene
las limitaciones de las utilidades heredadas; no las presenta como herramientas
BIM completas. La lista de variantes incluye `-ARQDIAG` y no inventa
`-CATALOGOEC`. El recuento del catálogo y los valores iniciales de carpintería
proceden de sus definiciones, sin otra lista paralela.

## Acceso visual y manual

LEYENDAARQ se ofrece en Documentación y en la barra Arquitectura, con icono
propio y el alias LY existente, en los tres perfiles. La herramienta conserva
su herramienta, datos, actualización y transacción; no se crea otra leyenda.
Se corrigen también el encabezado Capa y el espacio de los textos largos,
tras reproducir su solapamiento en el recorrido nativo.

Se corrigen las descripciones actuales de cubiertas y vistas, falso techo,
carpetas de fuentes e instalación, menú de utilidades heredadas, disponibilidad
por perfil, particiones virtuales y escritor IFC 0.6.4.2. La tabla de clases del
contrato ya no promete que todas se conserven en el IFC oficial. Se mantiene la
advertencia de intercambio experimental, sin certificar modelos para cálculo.

Los valores iniciales de ventana en el dibujo (antepecho 1,00 m) se distinguen
de la conversión LINEASAMURO (0,90 m). Los cambios de documentación no modifican
esos parámetros. Las filas históricas se conservan literalmente; las propuestas
anteriores no se confunden con capacidades ya publicadas del anfitrión.

## Defensa de miniaturas

Si el proyector devuelve trazos vacíos, una geometría de extensión nula o
coordenadas no finitas, la miniatura muestra «Geometría no disponible».
No se inventa una extensión mínima ni una dimensión. Un tamaño de imagen que
no deja espacio al margen se rechaza con una explicación.
No se modifica el modelo, su símbolo CAD, la inserción ni la caché de geometrías
válidas. Las 138 entradas válidas conservan exactamente los píxeles anteriores.

Se registra como defensa de una entrada límite reproducida, no como prueba de
que alguna pieza válida del catálogo se bloquease antes. No se añaden divisores
artificiales a los esquemas de cubierta o niveles: la revisión ya comprobó sus
precondiciones y no reprodujo el supuesto fallo con datos válidos. Tampoco se
atribuye un fallo de manilla vacía a la memoria sin un caso válido que lo demuestre.
Las capturas de entrada CAD y cuestionarios pertenecen a la fase 4 pendiente.

## Material para el auditor

La entrega añade `docs/REFERENCIAS_API_AUDITORIA.md`, inventario, manual, guía,
changelog y los documentos técnicos identificados en 011, con sus huellas.
No se concluye que una API o un documento faltan en el producto porque no
estuvieran en el dosier recibido. Las referencias identifican las fuentes
consultadas de IngeCAD 0.8.0 e IngeTrazo 0.6.4.2; no se modifican los anfitriones.

Las pruebas nuevas incluyen trece regresiones sobre la base exacta y siete
comprobaciones del generador. El recorrido visible pulsa el botón real de
leyenda, coloca su cuadro y verifica un Deshacer/Rehacer, además del aviso de
miniatura. El informe de la entrega recoge la batería completa y sus límites.
