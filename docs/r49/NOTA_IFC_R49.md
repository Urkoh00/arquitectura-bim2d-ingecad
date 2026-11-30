# R49 — clases de mobiliario e instalaciones para la fase posterior

Propuesta interna, identificador pendiente. No enviada a IngeTrazo.
Revisión de las fuentes oficiales locales de IngeTrazo **0.6.4.1**.

`core/turkiye_delivery.rules()` carga una matriz de campos de un perfil específico.
Su lista de 15 clases no incluye mobiliario ni los equipos de R49. La selección
efectiva de entidades del escritor general está en `core.bim.IFC_CLASSES`;
`formats/ifc.py` emplea `IfcBuildingElementProxy` si la clase recibida no figura allí.
No confundir ambas listas ni atribuirles un soporte que no tienen.

| Familia | Intención IFC4 |
|---|---|
| Muebles | IfcFurniture / IfcSystemFurnitureElement |
| Aparatos sanitarios | IfcSanitaryTerminal |
| Electrodomésticos | IfcElectricAppliance |
| Radiador | IfcSpaceHeater |
| Caldera/acumulador | IfcBoiler |
| Unidad interior | IfcUnitaryEquipment |
| Cuadro y contadores | IfcElectricDistributionBoard |
| Accesorios | IfcDiscreteAccessory / IfcFurnishingElement |

`IfcDistributionBoard`, mencionado en el encargo inicial, no es una entidad IFC4.
La clase correcta se valida mediante el esquema IFC4 de IfcOpenShell, solo como
herramienta de pruebas, sin añadirlo como dependencia de ejecución del plugin.

Con la ampliación del propietario, R49 ya aporta sólidos por piezas desde la
misma definición, unión sin doble volumen, alzados, secciones, clasificación,
exclusión de ayudas y recorrido DXF → contrato → IGZ → IFC mediante proxies.

Queda pendiente para ofrecer clases específicas:

1. Admitir sus atributos y tipos en el escritor, revisando las firmas de las
   entidades y la herencia de los terminales MEP, no solo añadiendo nombres a una lista.
2. Aplicar juegos de cantidades y propiedades específicos, y comprobar su lectura
   en aplicaciones receptoras; un proxy con geometría no acredita esa semántica.
3. Definir la política de degradación cuando una clase específica no esté admitida,
   conservando la intención original y el aviso correspondiente.
4. Mantener pruebas EXPRESS y semánticas de cada familia, cantidades, materiales,
   plantas, GUID y edición al ampliar ese soporte.

La ampliación posterior del propietario ya incorpora en R49 los sólidos, las
vistas y cantidades desde la definición común, y la exclusión de ayudas. Se ha
ensayado la cadena real con 77 proxies. Queda pendiente la semántica específica
de clases de mobiliario/MEP, no su geometría. No se modifica el anfitrión ni se
ofrece la exportación IFC como función publicada del perfil Planos 2D.
