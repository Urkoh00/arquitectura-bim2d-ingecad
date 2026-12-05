# Auditoría v1.48.78 — fase 4: auxiliares del modelador

Entrega v1.48.83-dev, 5-12-2026. Base v1.48.82-dev,
`b0519747c84a2b589e001f29ed62e84b11e3ebf6`.

## Cambio comprobado

`__import_edit` y `_auxiliar_revision` ejecutaban de nuevo sus archivos cada
vez que se solicitaban. La reimportación cargaba además otra copia del
sincronizador. Ahora las tres rutas usan `_auxiliar_revision`.

`_paquete_auxiliares` identifica una carpeta resuelta mediante una huella de su
ruta. Crea un paquete privado de soporte con `ModuleSpec`, sin ejecutar otro
`__init__`. Python carga sus submódulos mediante `import_module`: mantiene
`sys.modules`, el cerrojo de inicialización y la retirada del módulo que falla.
No se devuelve un módulo parcialmente inicializado ni se conserva el error;
una llamada posterior puede reintentar la carga. Las anotaciones y la
introspección pueden resolver el módulo de sus clases.

La huella es identidad de código, no de geometría ni de objetos BIM. Dos nombres
de carga de la misma extensión resuelven el mismo auxiliar; carpetas distintas
no comparten esos auxiliares. La copia `arq_shared` conserva su mecanismo vigente
para la única extensión instalada: esta fase no propone cargar dos versiones
geométricas diferentes a la vez. Tras sustituir archivos hay que reiniciar
IngeTrazo; no se añade actualización de código en caliente.

## Código compartido, ventanas independientes

No se cachea `setup(app)`. Cada ventana crea sus paneles, temporizadores,
observadores y reservas asociados a su aplicación. El paquete privado guarda
código, sin aplicaciones ni escenas. Se mantienen los catálogos, propuestas,
grupos, capas y los historiales de cada documento, y las transacciones existentes.
No se crea una segunda pila de Deshacer ni se cachean resultados del modelo.

## Medición reproducible

Desde un intérprete aislado con IngeTrazo 0.6.4.2 accesible:

```bash
python -I scripts/medir_auxiliares_ingetrazo.py /ruta/fuentes resultado.json
```

La variable `INGETRAZO_SRC` indica las fuentes oficiales vigentes. El script
carga siete auxiliares una vez y luego mide cinco muestras de 700 solicitudes
repetidas, con la misma instrumentación antes y después.

| Medida | Base | Corregido |
| --- | ---: | ---: |
| Mediana de 700 solicitudes | 94,48 ms | 1,44 ms |
| Ejecuciones de archivos en todo el ensayo | 3507 | 7 |
| Ejecuciones adicionales tras la carga fría | 3500 | 0 |

Son medidas de este entorno y de **carga de código auxiliar**. No miden el
arranque, la pintura, el cálculo de recintos ni la importación completa de un
modelo. La primera llamada sigue haciendo el trabajo necesario. No se convierte
la proporción del microensayo en una promesa de aceleración de la aplicación.
Las series y los tiempos fríos se entregan completos en JSON.

## Guardas de pintura Qt

La auditoría proponía más guardas para tres esquemas. Se repite el contraste
sobre la versión vigente: Qt respeta sus tamaños mínimos al pedir 10 × 10;
la cubierta colineal se rechaza al validar su solución, antes de pintar.
La figura de niveles mantiene un margen mínimo positivo en sus cotas.

El recorrido nativo muestra los tres widgets con sus restricciones vigentes y
una cubierta válida. No se demuestra el fallo anunciado desde estos controles
y datos admitidos. No se añaden capturas generales de excepciones ni escalas
inventadas. Esta comprobación no acredita inmunidad ante mutaciones directas de
atributos privados o ante tamaños forzados eludiendo expresamente los mínimos.

## Pruebas y recorrido

17 casos nuevos: 16 fallaban en la base y uno es control. Quince comprueban
identidad y registro de los seis auxiliares sin dependencia directa del núcleo,
aliases de carga, carpetas independientes, calentamiento, cargas simultáneas,
clases con anotaciones y tres tipos de fallo recuperable. Dos ejecutan el núcleo
real de IngeTrazo con Planos 2D y Modelo Térmico.

En cada perfil se abren dos ventanas con el mismo contrato sintético, se edita
un muro en una, se comprueba un Deshacer/Rehacer y que la otra conserva sus datos,
objetos e historial. Se guarda y relee cada IGZ con identidades y datos iguales,
y se cierra una ventana sin invalidar la otra. Se instrumentan las cargas reales:
una ejecución por auxiliar y ninguna recarga en las solicitudes repetidas.
El recorrido con ventana visible exige `xcb` y OpenGL y conserva capturas.

Cada corrección tiene su commit con prueba. La entrega añade batería completa,
comparación de omisiones, reaplicación del parche, carga aislada del instalable,
manual DOCX y manifiesto de sus documentos. Se mantienen las mediciones de
recintos por caras interiores, las correcciones anteriores, los agarres y la
paleta. No se modifican IngeCAD ni IngeTrazo.

## Cierre de esta auditoría

Quedan atendidas las cuatro fases de los defectos confirmados. No se presentan
como defectos corregidos las hipótesis no reproducidas. No se repiten las
optimizaciones de lectura compartida, descarte AABB o vistas ya integradas,
ni se añade una caché espacial persistente o una refactorización general.
Las siguientes etapas de usabilidad se retoman después de esta entrega; no
se desarrollan aquí. Se mantiene la exclusión de imágenes fotorrealistas.
