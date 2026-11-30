# R50 — registro de incidencias y propuestas

30-11-2026. Registro interno para Claude. Ninguna incidencia se ha enviado a los
anfitriones. Los identificadores R50 de este documento son locales.

## Resueltas en la propuesta

| Referencia | Problema | Corrección y prueba |
|---|---|---|
| R50-01 | La cadena de R48 exige 0.6.4.1 | VERSION_ENSAYADA = 0.6.4.2, prueba sobre el modelador real |
| R50-02 | CI y comprobación R43 ancladas a 0.6.4.1 | CI usa 0.6.4.2; la prueba comprueba coherencia con VERSION_ENSAYADA |
| R50-03 | Aviso del escritor sin revisar | Referencia a la publicación comprobada y reservas vigentes |
| R50-04 | Comparar cantidades podía perder avisos en el CSV | El CSV incluye cantidades e incidencias, aunque una medida coincida |
| R50-05 | Una escritura fallida truncaba el CSV anterior | Salida temporal y sustitución al terminar; prueba de fallo inyectado |
| R50-06 | Cantidades IFC conocidas sin unidad declarada en la nueva comparación | Tabla explícita para áreas de sección/huella y diámetros; no inferir por sufijo ni mezclar bruto/neto |

Los fallos del 04–06 pertenecen al desarrollo de R50 y se corrigen antes de la
entrega. No se atribuyen a la base publicada. Los logs negativos y positivos
permiten comprobar qué detectaba cada prueba.

## Reservas del escritor IFC que siguen abiertas

**Capas de muros.** El candidato bien formado se rechaza con
`Material layers are only implemented for IfcCovering`. La protección del plugin
se conserva. No habilitar capas de IfcWall sin corregir y verificar el referencial
local, especialmente para muros girados. R48B no se integra por actualizar de versión.

**Recubrimientos.** La comparación muestra diferencias tanto en GrossArea como
en NetArea. En el pilar sintético, la partición tiene 6,48 m² de referencia frente
a aproximadamente 11,8632 m² brutos y 11,5432 m² netos del escritor. El aislamiento
tiene 4,80 m² de referencia frente a aproximadamente 8,72 y 8,54 m². La geometría
conserva su volumen. No se sustituye la superficie del contrato por estas áreas.

**Soporte del recubrimiento.** El IFC del caso previo no lleva
IfcRelCoversBldgElements hacia el pilar, aunque el contrato identifica su soporte.

**Otras relaciones y clases.** Las reservas de huecos, fronteras de espacio y
clases no admitidas continúan. La comparación de cantidades no las valida. No se
publica IFC de cálculo fiable por obtener cero errores EXPRESS en los ejemplos.

Propuesta para un trabajo del escritor: conservar estos casos, definir la
superficie medible de cada recubrimiento y comprobar cantidades y relaciones en
un receptor. No se altera el anfitrión en R50.

## USD: hijo oculto incluido — identificador pendiente

**Fuente verificada:** IngeTrazo 0.6.4.2, `65e2ed8`.
**Efecto:** el exportador nativo puede incluir un hijo oculto de una raíz visible.

`formats/gltf.py::_file_hierarchy`, reutilizado por USD, comprueba visibilidad de
raíces, pero el recorrido de sus hijos no aplica la misma comprobación. El caso
mínimo de R50 demuestra el efecto, no solo la lectura del código.

Reproducción, con las fuentes oficiales y la extensión propuesta:

```sh
INGETRAZO_SRC=/ruta/ingetrazo python scripts/caso_usdz_oculto_r50.py /tmp/caso_r50
```

Se generan:

- `hijo_oculto.igz`: un cubo oculto dentro de un contenedor visible.
- `escritor_nativo.usdz`: el escritor nativo incluye `Oculto_para_ensayo`.
- `RESULTADO.json`: confirma ese resultado y el rechazo previo de R50.

R50 no genera `salida_protegida.usdz` en ese caso. No reconstruye ni aplana una
copia para ocultar el límite, y conserva un destino anterior si la escritura falla.

**Propuesta para el anfitrión:** aplicar la visibilidad efectiva en todo el árbol
de exportación, incluidos grupos anidados y capas heredadas, conservando las
transformaciones, materiales y referencias de componentes. Pruebas mínimas:
hijo oculto por objeto; por capa; ancestro oculto; dos instancias con visibilidad
distinta; objetos enteramente visibles. Revisar entonces la guarda de R50.

No se ha enviado esta propuesta ni creado PR o incidencia. El identificador
externo sigue pendiente.
