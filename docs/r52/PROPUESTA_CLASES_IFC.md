# Identificador pendiente: clases específicas de mobiliario y equipos

Documento para Claude; sin PR, incidencia, comunicación ni código upstream.

IngeTrazo 0.6.4.2 conserva las piezas físicas de esta propuesta como proxies.
La intención se guarda en `params.ifc_class`, `ifc_predefined_type`,
`ifc_object_type` y el conjunto `ARQ_Mobiliario` del contrato.
No se altera el validador del anfitrión para aparentar soporte.

Propuesta futura: admitir IfcFurniture (TABLE, DESK, CHAIR, SHELF y USERDEFINED),
IfcSanitaryTerminal (TOILETPAN, WASHHANDBASIN, SHOWER y USERDEFINED),
IfcElectricAppliance/USERDEFINED e IfcFurnishingElement para las piezas
correspondientes. Las denominaciones se han contrastado con el esquema IFC4
mediante IfcOpenShell. CUTTING_PLOTTER y 3D_PRINTER son ObjectType de usuario;
no se inventan entradas en las enumeraciones oficiales.

Antes de admitir cada clase habría que añadir pruebas que fallen sin el cambio,
conservación de colocación y unidades, materiales, cantidades, jerarquía espacial,
lectura posterior y validación EXPRESS. Ninguna biblioteca de SketchUp se ha
usado en esta propuesta ni en sus pruebas. Los cambios al anfitrión, si se
preparan, deberán seguir su idioma, PEP 8, 100 columnas y la revisión de Claude.
