# Consulta adicional: Arquitectura de maxQtu y futuras mejoras

Revisión de lectura solicitada por el propietario. No incorpora código ajeno ni
funciones nuevas a la v1.49.72-dev y no supone una prueba de instalación del otro
complemento. No se han enviado mensajes ni propuestas a su autor.

## Qué versión se ha podido comprobar

La consulta final del repositorio público identifica **Arquitectura 0.42.1**, con
publicación de 24-12-2026. El `main` consultado es
`0120f6df0b5f64320d45b3c28cfc42abc8171787`. Esto actualiza la primera lectura,
que todavía encontraba la 0.41.1. El autor declara ensayos con IngeCAD 0.8.2;
no se ha reproducido aquí esa declaración de compatibilidad.

Fuentes consultadas:

- [Versión 0.42.1](https://github.com/maxQtu/Arquitectura/releases/tag/v0.42.1)
  y [novedades acumuladas de 0.42.0](https://github.com/maxQtu/Arquitectura/releases/tag/v0.42.0).
- [README del commit consultado](https://github.com/maxQtu/Arquitectura/blob/0120f6df0b5f64320d45b3c28cfc42abc8171787/README.md).
- [Generación y huellas de vistas](https://github.com/maxQtu/Arquitectura/blob/0120f6df0b5f64320d45b3c28cfc42abc8171787/arquitectura/automatic_views_2d.py),
  [aviso al abrir](https://github.com/maxQtu/Arquitectura/blob/0120f6df0b5f64320d45b3c28cfc42abc8171787/arquitectura/view_open_notice.py)
  y [niveles y referencias](https://github.com/maxQtu/Arquitectura/blob/0120f6df0b5f64320d45b3c28cfc42abc8171787/arquitectura/independent_views.py).
- [Respaldo al guardar](https://github.com/maxQtu/Arquitectura/blob/0120f6df0b5f64320d45b3c28cfc42abc8171787/arquitectura/dxf_save_default.py)
  y [sus pruebas](https://github.com/maxQtu/Arquitectura/blob/0120f6df0b5f64320d45b3c28cfc42abc8171787/tests/test_save_backup.py).

El README actual indica GPL-3.0-or-later para el código principal y BSD-3-Clause
para la biblioteca de esqueleto recto. Esta consulta toma comportamientos como
referencia. Una eventual reutilización de fuentes exigiría revisar y conservar
los avisos de cada componente. `NOTAS_RELEASE.md` sigue describiendo la 0.41.0;
para distinguir las novedades se han usado las publicaciones y el README actual.

## Qué puede mejorar nuestro complemento

| Comportamiento observado o declarado | Contraste con ARQBIM-CTEX y recomendación |
| --- | --- |
| Añadir vistas a un DXF derivado independiente, enlazado a un maestro y sus plantas | Nuestro `VISTASARQ` ya conserva posiciones y anotaciones independientes en el dibujo del modelo. Sería útil ofrecer además un DXF de documentación enlazado, con receta de procedencia, aviso de obsolescencia y actualización expresa. No sustituiría al modelo ni convertiría sus líneas en otra fuente de datos. |
| Huella del contenido al abrir vistas, sin confundir guardar o cambiar el zoom con editar | La 0.42.1 corrige el uso de fecha y tamaño. Nosotros ya tenemos huellas del modelo en `vistas_estado`, `vistas_huella` y `proyecciones`. Conviene conservar ese criterio y añadir casos de guardar/abrir sin cambios si se incorpora el DXF enlazado. Su lector de etiquetas no se copia. |
| Progreso al actualizar vistas y memoria | Es una buena siguiente mejora de uso en proyectos grandes. Debe informar por fases, permitir cancelar antes de aplicar y conservar una sola transacción. No basta con mostrar una barra mientras la interfaz permanece bloqueada. |
| Respaldo `.bak` antes de sobrescribir el dibujo | Es una protección útil, pero conviene resolverla mediante un punto público del anfitrión. No añadiría otro reemplazo de sus métodos de guardado: chocaría con el objetivo del adaptador de esta entrega. |
| Impresión en coordenadas UTM y convivencia con cortar, pegar y editar entidades nativas | Las notas de 0.42.0 declaran correcciones en estas áreas. Son buenos casos para ampliar nuestra aceptación con dibujos sintéticos y coordenadas grandes; no prueban por sí solas que exista el mismo defecto en nuestro complemento. |
| Temas e iconos gobernados por IngeCAD 0.8.2 | Antes de añadir funciones, conviene una entrega separada de adaptación al nuevo anfitrión. La v1.49.72 se verifica con la IngeCAD 0.8.1 exigida por su encargo y conserva sus referencias; no se cambia el anfitrión a mitad del banco. |
| Remates de cubiertas, chaflanes y llamadas constructivas en sección | Merecen una etapa posterior con una misma geometría para planta, sección y exportación. Las llamadas deben salir de materiales y pendientes reales. Nuestro estudio de tolerancias no implementa estos detalles. |
| Cuadros de superficies exteriores y tratamientos de parcela | Puede ampliarse ARQPARCELA con superficies clasificadas y cuadros derivados. La validación catastral existente y las superficies útiles interiores tienen fines distintos y deben conservar sus criterios propios. |

Ya están cubiertas las ideas de ejecutar desde la ayuda, selección por atributos,
proyecciones entre plantas, conservación de anotaciones y aviso previo a imprimir,
tratadas en la entrega integrada antes de esta versión. No conviene implementarlas
otra vez. También se conserva la decisión del propietario: doble clic para editar
y «Crear similar» como acción independiente, aunque el otro complemento use una
convención distinta.

El orden recomendado después de cerrar esta entrega es comprobar la adaptación
al anfitrión nuevo, mejorar el progreso de las operaciones largas y preparar el
DXF de documentación enlazado. Los detalles de cubierta y parcela irían después,
con su encargo y sus pruebas. Esta es una propuesta para revisión, no una lista
de funciones ya implementadas ni una certificación de los vídeos del autor.

## Vídeos explicativos y acceso al equipo

Sí es posible preparar de forma autónoma demostraciones sin voz: abrir un caso
sintético, ejecutar un recorrido controlado en la aplicación real, grabar la
pantalla y añadir rótulos, pausas, acercamientos y subtítulos. La grabación de la
interfaz real permite explicar un funcionamiento comprobable. Deben revisarse
el resultado y los datos visibles antes de publicarlo. No se ha generado ningún
vídeo, conforme a lo solicitado.

La «zona reservada de Claude» es una separación temporal de ficheros para evitar
ediciones simultáneas; está definida en el encargo de esta versión. No es una
carpeta oculta ni un nivel especial de GitHub. La autorización general para usar
GitHub no elimina esa coordinación. El entorno de nube tampoco accede por sí
solo a los directorios del ordenador del propietario. Para trabajar directamente
en ellos se puede abrir Codex localmente en cada carpeta de proyecto, o conectar
un entorno que las comparta. El acceso a repositorios depende además de los
permisos concedidos a la integración en GitHub. No hace falta enviar contraseñas
ni tokens por el chat.
