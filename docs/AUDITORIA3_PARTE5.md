# Auditoría 3 — Parte 5: persistencia y catálogo de niveles

Base: v1.48.68-dev, `82307c2bc71ecddca2b18b1c1225f0d227ebaec4`.
Se conservan las partes 1–4 integradas. No se modifican los anfitriones.

## Escritura atómica (018 y Mejora 3)

Los contratos .arqbim y los JSON de biblioteca térmica y catálogo constructivo
usan `escritura.abrir_atomico`, como los CSV. Cada operación reserva un temporal
propio en el mismo directorio, escribe y cierra su contenido, y sustituye el
archivo de destino mediante os.replace. Ante un fallo de escritura, cierre o
sustitución se intenta eliminar siempre su temporal. Los errores de limpieza
se propagan: no se oculta que el sistema no permita retirar un archivo.

Un temporal ajeno no se sobrescribe. Dos escrituras solapadas no comparten
archivo temporal; prevalece la última sustitución completada. Esto evita
colisiones, pero no añade bloqueo ni arbitraje entre editores simultáneos.
La sustitución atómica no equivale a garantizar durabilidad ante pérdida de
alimentación. No se añaden sincronizaciones fsync ni dependencias externas.

`modo_json=True` usa UTF-8 sin BOM y saltos LF. El modo CSV conserva UTF-8 con
BOM y newline vacío. EXPORTARBIM exige elementos antes de abrir el destino;
la API write conserva la posibilidad de escribir contratos vacíos si su
llamador no pide esa condición. Ya no hay un segundo temporal ad hoc en la
orden de exportación.

El escritor también viaja en arq_shared, generado durante las pruebas y el
empaquetado. La prueba de biblioteca carga un paquete de datos aislado para
resolver ese import relativo sin ejecutar el registro de IngeCAD. Se conservan
todas sus comprobaciones; no se añade una ruta alternativa de producción para
sostener una carga artificial de un módulo suelto.

## Catálogo corrupto (020)

Un ARQ_BIM_LEVELS presente e inválido es un problema del documento, marcado con
`scope=document`, con los handles de sus elementos para localizarlo. No es un
problema omitible de una sola entidad. La omisión normal sigue dejando fuera
la carpintería defectuosa y conserva su muro anfitrión.

La auditoría carga el catálogo una vez. Si falla, lo informa una vez y usa el
catálogo predeterminado solo como contexto diagnóstico. No resuelve alturas o
niveles sobre esa sustitución: conserva los últimos valores guardados y
continúa las comprobaciones independientes de geometría, identidad y medidas.
Un defecto real de carpintería sigue apareciendo. Las comprobaciones que
necesitan elevaciones fiables quedan pendientes hasta recuperar el catálogo;
no se convierten en avisos falsos de datos, huérfanos o vistas obsoletas.

Se elige la alternativa del encargo **exigir reparación previa**: EXPORTARBIM
cancela antes de escribir y -EXPORTARBIM termina antes de pedir la ruta. No se
ofrece «omitir» como solución a este problema documental. Las API estrictas
build/read_model/bind señalan CatalogoNivelesInvalido, un ValueError con una
indicación de reparación. Incluso pasar problems=[] no elude la protección.
La lectura strict=False sirve solo para diagnóstico; no valida una exportación.

Para recuperar el documento, restaure una copia válida del catálogo o del
DXF/DWG. No se reemplaza el registro por uno nuevo, no se reasignan plantas y
no se inventan alturas. Esta parte no incorpora un reparador automático.
El modelo y el historial permanecen intactos durante la revisión y cancelación.

La expectativa antigua de una prueba de R16, que aceptaba un contrato vacío
ante corrupción documental, se sustituye por la excepción de reparación
explícita. Se mantiene la comprobación de omitir entidades con nivel no registrado
cuando el catálogo sí es válido. No se elimina ninguna prueba.

## Verificación y límites

Las pruebas fuerzan fallos al escribir y al sustituir, con y sin archivo previo,
en las cuatro rutas de guardado; verifican limpieza, colisiones y JSON sin BOM.
Los modelos sintéticos de catálogo incluyen muros, puerta, pilar, forjado y
cubierta. Se ensayan JSON truncado, estructura inválida, tipo DXF incorrecto y
cota desbordada, además de un documento sin entidades. El dosier adjunta los
resultados completos, la comparación de base y propuesta y la reaplicación.

No se ensayan versiones anteriores ni se mantienen migraciones nuevas. Siguen
pendientes las partes 6–7, el recorrido completo hasta PDF y el recálculo de
recintos al mover ayudas de partición virtual en IngeTrazo.
