# T-15: clases de mobiliario y equipos en el escritor IFC

Propuesta local para Claude. 01-12-2026. **Preparada, sin enviar.**
No se modifica el código del plugin ni el IngeTrazo publicado; los cambios se
prueban en una rama aislada. Sin PR, incidencia, push ni comunicaciones externas.

## Base y alcance real

Anfitrión: IngeTrazo 0.6.4.2, commit publicado
`65e2ed8de377faa1909a379b4932050b2ba8e508`.
Plugin: v1.48.53-dev aportada, con la entrega R52 ya preparada y ensayada
(`9e59b884fc094f35c9da1eb9d8084087594670f9`, todavía con versión 1.48.53).
La consulta del `main` privado no ha sido posible (403); no se presenta esa
instantánea local como una revisión obtenida del repositorio privado.
La documentación de T15 no altera ningún archivo de ejecución del plugin.

El encargo cita 128 piezas. El contrato R52 disponible y su inventario contienen
**127 físicas**: 72 IfcFurniture, 16 IfcSanitaryTerminal, 22 IfcElectricAppliance,
4 IfcFurnishingElement y otras 13. Por tanto las cuatro clases solicitadas cubren
**114/127**, no todo el catálogo. Las otras 13 siguen como proxy: 6
IfcSystemFurnitureElement, 2 IfcBoiler, 1 IfcSpaceHeater, 1 IfcUnitaryEquipment,
2 IfcElectricDistributionBoard y 1 IfcDiscreteAccessory. No se inventa una pieza
128 ni se cambia su clasificación a Furniture para aparentar cobertura completa.
La implementación no depende de este número: aplica a cualquier objeto que
lleve una de las cuatro clases admitidas y datos válidos.

## Dos parches para decisiones separadas

**0006 — Clases nativas y campos explícitos.** Añade las cuatro clases a
`core.bim.IFC_CLASSES`, cuenta sus objetos en unidades y conserva las cantidades
geométricas. `IfcFurnishingElement` necesita **ocho atributos** y no tiene
PredefinedType; las otras tres necesitan nueve. Se conservan colocación,
material principal recibido, cantidades, propiedades y jerarquía espacial
existentes. Los campos nuevos se validan antes de escribir para no sustituir
un IFC anterior por una exportación con metadatos inválidos.

Se leen las claves existentes `delivery`, `predefined`, `enums`, `attributes`,
`ifc_predefined_type`, `ifc_object_type`, `material`, `psets` y `quantities` del
tag cuando corresponde a estas clases. No se deducen clases, tipos ni masas
a partir del nombre, la biblioteca o la geometría. USERDEFINED exige ObjectType;
los datos contradictorios o no finitos se rechazan. La geometría continúa en
el escritor original: no se añade otro motor ni redondeo de identidades.

**0007 — Declaración explícita de R52 en un proxy.** Admitir las clases no basta:
el plugin actual crea la escena con `group.ifc['class']=IfcBuildingElementProxy`.
La intención se conserva en `group.ifc['psets']['ARQ_Mobiliario']`, con
`ClaseIFCDeclarada`, `TipoIFCDeclarado` y `TipoPersonalizado`. Este segundo parche
lee esa declaración solo para las cuatro clases y solo si el tag aún es proxy.
Una clase nativa elegida expresamente prevalece. No se cambia la etiqueta del
modelo, el contrato, las identidades ni el código del plugin.

El adaptador se entrega separado porque conoce una convención del productor:
Claude puede revisar o discutir ese acoplamiento sin perder el soporte genérico
de 0006. No importa módulos del plugin ni accede a sus datos internos `ext`.
El marcador USERDEFINED del Pset de un IfcFurnishingElement se conserva como
propiedad y ObjectType; **no** se escribe un noveno atributo que no existe.

Los cambios solo actúan en la exportación normal. No se amplía la matriz
verificada del perfil de entrega de Türkiye ni su modalidad completa. Esos
perfiles mantienen sus condiciones actuales; no se les atribuyen categorías
nuevas sin un estudio específico.

## Enumeraciones y cantidades contrastadas

`ESQUEMAS_VERIFICADOS.json` conserva atributos, enumeraciones y plantillas
consultados en los esquemas IFC4 e IFC4X3_ADD2 distribuidos con IfcOpenShell.
Las pruebas contrastan las tablas del escritor con esos esquemas. IfcOpenShell
solo se utiliza para desarrollo, pruebas y lectura independiente; no se añade
como dependencia del escritor ni a sus requisitos de ejecución.

| Clase | Atributos | Criterio |
|---|---:|---|
| IfcFurniture | 9 | Enumeración oficial completa: incluye TABLE, DESK, CHAIR, SHELF, BED, SOFA y demás valores válidos; TECHNICALCABINET solo en IFC4.3 |
| IfcFurnishingElement | 8 | ObjectType; sin atributo PredefinedType |
| IfcSanitaryTerminal | 9 | TOILETPAN, WASHHANDBASIN, SHOWER, BATH, SINK, BIDET y restantes valores oficiales |
| IfcElectricAppliance | 9 | Enumerados oficiales; 3D_PRINTER y CUTTING_PLOTTER son ObjectType con USERDEFINED, nunca enumerados inventados |

No hay `Qto_FurnitureBaseQuantities` ni `Qto_FurnishingElementBaseQuantities` en
las plantillas contrastadas. Las plantillas sanitarias y de electrodomésticos
contienen **GrossWeight**, que no puede calcularse sin datos de masa. Por ello
se conservan las cantidades geométricas o recibidas en **BaseQuantities** y
el metrado por unidad, sin inventar un Qto estándar o una densidad. Una superficie
abierta no declara volumen. Ancho, fondo, altura y NetVolume suministrados por
el productor se conservan; no se reemplazan por una caja envolvente girada.

La asociación IFC mantiene el material principal de la etiqueta. No se ha
ampliado el desglose de materiales por pieza ni el coloreado de caras del
escritor. Las propiedades conservadas en esta propuesta son escalares tipados;
no se convierten estructuras arbitrarias en texto para simular que se exportan.

## Pruebas y reproducciones

**Resultado final:** plugin **3557 correctas, 5 omitidas**, 828,33 s, contra
IngeTrazo publicado; anfitrión aislado con ambos parches **424 correctas,
3 omitidas**, 474,57 s. Cero fallos y cero errores. Entre las del anfitrión
hay 45 casos nuevos y guardas de clases, datos, límites y regresión. Las
omisiones son externas y están identificadas en `OMISIONES.json`: dos ensayos
de PDF/A que requieren veraPDF, el checkout de IngePresupuestos, y los cinco
datos opcionales del plugin. Ninguna omite las clases de T15.

El código oficial falla las **28 pruebas nuevas** de clases/campos; el primer
parche las supera. Una prueba adicional compara byte a byte la exportación de
muro, puerta y recinto con un IFC generado por el anfitrión oficial, fijando hora
e identidades: no cambia su salida. Los 14 casos iniciales del segundo parche
producen 11 fallos y 3 aciertos antes de aplicarlo y pasan después. Se añaden
casos que exigen conservar como proxy clases válidas fuera del alcance.

Las pruebas leen el IFC con IfcOpenShell, ejecutan **validación EXPRESS** y
comprueban entidades, enumerados, material, propiedades, cantidades, geometría
girada y desplazada, contención en la planta, IGZ e identidades. Los tests IFC
oficiales permanecen intactos; solo se añaden módulos nuevos y una referencia
ASCII generada por el código oficial. La selección final y sus omisiones
externas se incluyen en las evidencias de la entrega.

El ejemplo de cuatro familias usa piezas reales del contrato sintético de R52:
mesa de ordenadores, placa de señalización, lavabo accesible e impresora 3D.
El escritor oficial produce **4 proxies**; la propuesta produce **4 clases
correctas y 0 proxies**, con cero errores EXPRESS en IFC4 e IFC4.3. Se comparte
la escena IGZ inicial para comparar los mismos GUID, sin reconstruir objetos con
identidades nuevas para cada escritor.

El ensayo completo utiliza el contrato R52 intacto. La referencia oficial IFC4
produce **127 proxies**. Con la propuesta, tanto IFC4 como IFC4.3 producen
**114 clases correctas y 13 proxies fuera de alcance**, con cero errores EXPRESS. Se conservan los **127 GUID**, las etiquetas proxy del modelo, el hash
del contrato, las plantas y los volúmenes dentro de la tolerancia de la cadena
float32 ya existente. Los valores de cantidades del productor se verifican tras
leer el IFC, con la precisión de escritura de la versión oficial.

La batería del plugin se ejecuta con `ARQ_PERFIL=termico` contra el anfitrión
**oficial sin los parches**. La propuesta no necesita alterar el plugin para
presentar un resultado favorable. Se adjuntan los resultados finales y los
motivos de omisión, además de las pruebas de la rama aislada.

Los dos parches se han reaplicado sobre `65e2ed8` en otra copia limpia.
Su árbol Git coincide exactamente con la propuesta: véase
`REAPLICACION_NATIVA.json`. Autores y confirmadores utilizan exclusivamente
`Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`. El código publicado
de IngeTrazo permanece limpio y sin cambios.

## Límites, siguientes pasos y envío

- Permanecen 13 piezas de seis clases adicionales. Su estudio queda con
  **identificador pendiente**, sin reinterpretación automática, código añadido
  para esas clases ni comunicación externa.
- La referencia de recinto asociada al mueble no crea una relación nueva de
  contención en IfcSpace: se conserva la jerarquía espacial que ya exporta el
  anfitrión, con contención por planta. No se inventa un vínculo de recinto a
  partir de coordenadas o del nombre.
- La validación EXPRESS no certifica por sí sola el contenido completo del IFC,
  ni transforma las comprobaciones normativas orientativas del plugin en una
  certificación. No se amplía T04 (huecos), T06/R48B (capas), ni la corrección
  general pendiente de SIMETRÍA/Deshacer de INSERT.
- Ninguna biblioteca, SDK, OpenSKP ni modelo de SketchUp se ha utilizado en
  estos cambios o reproducciones. El código del anfitrión está en inglés,
  con 100 columnas y sin dependencias de modelos de terceros.

El propietario decide cualquier envío formal. Que T01/T02 estén atendidas en
el código publicado no autoriza a abrir PR, incidencias, comentarios o versiones.
Esta entrega se limita a preparar los parches, documentarlos y registrarlos
para revisión de Claude.
