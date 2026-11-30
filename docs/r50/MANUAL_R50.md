# R50 — cantidades contrastadas y presentación USDZ

30-11-2026. Propuesta sobre v1.48.47-dev. Objetivo: IngeCAD 0.8.0 e IngeTrazo 0.6.4.2.
Las funciones descritas son del perfil **Modelo BIM** y del **Modelo Térmico**;
la edición publicada en Planos 2D conserva sus funciones y sus datos.

## Abrir el modelo

En el perfil BIM de desarrollo, exporte con EXPORTARBIM o -EXPORTARBIM desde
IngeCAD y abra el `.arqbim` en IngeTrazo con la extensión completa instalada.
Copie todos los archivos y `arq_shared` del ZIP de la propuesta; no mezcle un
archivo nuevo con compañeros de una entrega anterior.

Los perfiles de desarrollo se eligen como en el plugin, mediante `ARQ_PERFIL=bim`
o `ARQ_PERFIL=termico` antes de arrancar. La oferta se decide al cargar la
extensión. La geometría y los datos son iguales entre perfiles; no se convierten
los objetos al cambiarlo. R50 no publica el perfil BIM en la versión 1.0.

## Comparar cantidades

En Extensiones, elija **Comparar cantidades de Arquitectura…**.

La tabla muestra elemento, planta, cantidad, unidad, referencia del contrato,
medida de IngeTrazo, diferencia y estado. Por defecto se ven solo diferencias
y avisos. Quite ese filtro para consultar también las coincidencias. La revisión
incluye objetos ocultos, igual que el metrado nativo de todo el modelo.

- **Diferente:** los dos valores superan el margen indicado en la ayuda de la fila.
- **Sin medida nativa:** el escritor no aporta esa magnitud. No significa cero.
- **Unidad distinta:** no se realiza una conversión implícita.
- **No comparable:** no se conoce la unidad de esa cantidad de referencia.
- **Objeto ausente:** queda su referencia de origen, pero no un objeto BIM medible.

Un `GrossVolume` no sustituye a un `NetVolume` ausente. Aunque existan cantidades
parecidas, R50 no las renombra para hacerlas coincidir. Las medidas se conservan
con su precisión; el margen de comparación figura en la ayuda de la fila.

Seleccione una fila y pulse **Seleccionar en el modelo** para señalar el objeto
por el GlobalId que usa el IFC. No se enciende ni se desbloquea su capa. Las
instancias copiadas tienen identidades nativas distintas aunque procedan de una
misma referencia de Arquitectura.

Pulse **Actualizar** tras una edición. Las propuestas pendientes de reconstruir
en IngeCAD y las capas de material no admitidas se indican como avisos. Una fila
que coincide no declara que todo el modelo o todo el IFC sean correctos.

## Guardar el CSV

**Guardar comparación CSV…** exporta todas las filas, incluidas las coincidencias,
y los avisos de copias, clases y sincronización. El filtro de la pantalla no
recorta el archivo. Las incidencias sin una cantidad tienen esa celda vacía.

El CSV es UTF-8 y conserva modelo, `source_id` y `global_id`. Una medida ausente
queda vacía, separada de un valor numérico cero. No sustituye las cantidades del
contrato ni del modelo. Si la escena ha cambiado, se vuelve a leer antes de guardar.
Si falla la escritura, se conserva el archivo anterior.

## Exportar USDZ

**Exportar escena a USDZ…** utiliza la geometría, jerarquía, transformaciones,
unidades en metros y materiales del escritor nativo de IngeTrazo. Exporta la
escena, incluida otra geometría que corresponda según ese escritor; no se limita
al objeto seleccionado en la tabla. El archivo es para presentación en un visor
compatible con USDZ; no sustituye `.arqbim`, IGZ ni IFC.

Se exporta el modelo que existe, no la geometría futura de propuestas todavía
pendientes de sincronizar. Atienda a esos avisos antes de preparar la presentación.
No se garantiza una ida y vuelta BIM ni la conservación de GlobalIds IFC en USDZ.

**Caso de contenido oculto:** si un grupo visible contiene elementos ocultos que
el escritor 0.6.4.2 podría incluir, R50 no genera el archivo y explica el motivo.
Revise esa jerarquía o use una escena sin esos elementos. No se recompone el
modelo para sortear el problema. Un fallo de salida conserva el USDZ anterior.

## Límites conocidos

Las capas IFC de IfcWall siguen rechazadas por el escritor; se guardan en IGZ.
Los recubrimientos conservan discrepancias de NetArea y la relación con su pilar
no está resuelta en IFC. R50 permite ver y localizar esos casos, sin declarar
corregido el exportador. Las clases no admitidas siguen como proxies explícitos.

Componentes dinámicos, matrices y estados de reforma no se convierten en datos
gestionados por Arquitectura automáticamente. El mobiliario R49 es una entrega
separada, pendiente de la integración que corresponda.
