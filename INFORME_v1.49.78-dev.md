# Informe de ARQBIM-CTEX v1.49.78-dev

01-01-2027 · Rama `codex/v1.49.78-dev`, base `f279b61b11998617a5a2c12fcd7753e6b1abf65b`.
Para revisión e integración de CLAUDEM, sin fusionar.

## Estado

F, D y E están implementados. D está contrastado con el banco de seis y doce plantas;
la verificación ampliada de E supera 108 pruebas locales, incluido el juego común
byte a byte y los recorridos de reimportación y persistencia. La aceptación completa
Windows/Linux se consulta en las comprobaciones del [PR #8](https://github.com/Urkoh00/arquitectura-bim2d-ingecad/pull/8).
Este informe no presupone que una comprobación pendiente o fallida haya pasado.

Se incorporan mediante merge, sin rebase, los commits de coordinación de `main`
`5ac1f71` y `4dac8af`: solo AGENTS.md y el plan, reglas comunes v1.3. La lectura
de FOTOCADEX queda prevista para la versión posterior a esta, según el propio plan.
No se modifican los repositorios de los demás programas ni los anfitriones.

## F.1. Huella del modelo en el IFC directo

EXPORTARBIM y `exchange.write` llaman a `expediente.huella(dibujo)`, la misma
función de EXPEDIENTEARQ. El escritor recibe ese valor explícitamente y añade
`ARQ_Origen` a IfcProject: HuellaModelo, Generador y EsquemaExpediente. No hay
fechas ni rutas en el conjunto. Se añade al final: las referencias STEP previas
permanecen intactas. No cambia el `.arqbim` ni su versión de contrato.

Primero se reprodujo el fallo por ausencia de ARQ_Origen. Después pasan nueve
casos específicos: orden y API para vivienda, DB-HR y seis plantas; repetición,
edición con conservación de GlobalId, escritor de contrato con fecha fija y
comparación del `.arqbim`. El prefijo de entidades STEP previo al conjunto nuevo
coincide byte a byte; introducir la procedencia no renumera la geometría.
Los dos casos de seis plantas pasan también con reglas EXPRESS activadas.

| Modelo del juego | Huella del expediente | Huella del IFC |
| --- | --- | --- |
| 01_vivienda | `27fbeac6a60969cea04aa12d2245cd5bab5acdf794d985b23016d3541826f870` | Igual, comprobado por el lector IFC |
| 02_edificio_dbhr | `dd99d09dcff0c84ca6ebdd1ad2e758b03f060e6b78e85c5045e14d96135bb895` | Igual, comprobado por el lector IFC |
| 03_unidades_m | `1f5a00674bbd66ee93d64b77c5a4be750a5e88ebc65ebe9831de1465e71062af` | Igual, comprobado por el lector IFC |
| 04_unidades_mm | `bb87af4c40e451ff20c9f455d05d8453704eb9e3fde1e5ee7cc92c315d0545ae` | Igual, comprobado por el lector IFC |
| 06_sin_funcion | `27fbeac6a60969cea04aa12d2245cd5bab5acdf794d985b23016d3541826f870` | Igual, comprobado por el lector IFC |

El escritor de bajo nivel puede recibir un contrato sin el dibujo. En ese caso
se le aporta `huella_modelo`: no deriva una segunda huella de los sólidos ni
inventa una procedencia. La API de documento lo hace automáticamente.

## F.2. Juego común de datos de prueba

`docs/juego_comun/` contiene once casos inventados, 823.712 bytes en total:
vivienda y DB-HR con ARQ_Partidas; la misma caja en m/mm; nulos frente a ceros;
una asignación sin función; PENDIENTE y NO COMPROBADO; claves duplicadas, NaN,
JSON truncado y una entrada gzip con salida mayor que 1 MiB. No hay proyectos reales.

Cada caso tiene ESPERADO.json y cada fichero está identificado por SHA-256.
Los casos que solo contrastan un dato reutilizan los ficheros de otro por ruta
relativa: se copia toda la carpeta. No se comparte código. Las cantidades son
geométricas, por GlobalId y función; no se calculan cantidades de presupuesto.

El generador fija semilla, fecha y versión de ensayo. No sobrescribe salidas
existentes. El gzip no incorpora nombre, fecha ni identificador de sistema
operativo. La prueba regenera en otra carpeta y compara cada byte. Git conserva
los bytes mediante `.gitattributes`. No se modifica ninguna referencia previa.

Las quince pruebas del juego pasan: cada caso se lee con nuestros lectores
estrictos y validadores, el IFC se comprueba con IfcOpenShell/EXPRESS, la ausencia
de función queda sin medir y las superficies coinciden con el valor analítico.
La caja de 6 × 4 m y muros de 0,25 m tiene 21,5625 m² útiles y 26,5625 m²
construidos. m/mm conservan identidades, cantidades y superficies exactamente.
El criterio de rechazo puede tener otro mensaje en otro programa; se mantiene
el motivo, no la redacción de la excepción.

## D. Rendimiento

Código medido: `9072328`. Se usa el mismo banco `scripts/medir_rendimiento.py`,
los mismos DXF sintéticos y tres repeticiones por operación, cada una en otro
proceso. La preparación y apertura quedan fuera del tiempo; la instrumentación
se conserva. No se ejecutan pruebas o renderizados locales durante la medida.
La línea de partida es la publicada en v1.49.77, no una referencia regenerada.
Los JSON originales y los de después conservan las magnitudes sin redondear.

| Orden | Antes 6 plantas (s) | Después 6 (s) | Antes 12 (s) | Después 12 (s) |
| --- | ---: | ---: | ---: | ---: |
| regenerar | 4.119940119 | 3.451525796 | 9.968073501 | 7.194576780 |
| cumplimiento | 19.455852644 | 16.407805275 | 39.743790687 | 32.452082513 |
| expediente | 23.879616245 | 19.060606338 | 46.503925180 | 38.689762979 |
| mediciones | 14.026093643 | 11.088742751 | 24.583855259 | 21.867814237 |
| ifc | 13.421227590 | 10.442728990 | 26.303464843 | 21.609042743 |
| igz | 29.548364562 | 23.941477633 | 52.328700887 | 47.194881239 |
| vistas | 14.630736580 | 11.492995863 | 26.843202474 | 25.438364728 |
| validar | 15.285366528 | 12.493186962 | 28.244300921 | 26.875128931 |

Las ocho huellas de resultados y las ocho de entidades son idénticas en cada
tamaño: `.arqexp`, IFC del banco, BC3, IGZ, comprobaciones, regeneración, vistas
y validación. El banco usa el escritor IFC de contrato, sin procedencia del
DXF; el conjunto ARQ_Origen se contrasta aparte en F.1 por la API de documento.
No se cambia un fichero ni se normalizan cantidades para hacer coincidir las
huellas. Todos los tiempos finales son menores que los de la línea de partida;
son medianas de tres repeticiones, no una garantía de latencia de cualquier proyecto.

### Cambios

- Un ámbito de lectura compartido para exportación, diagnóstico, mediciones y
  acabados, sincronización, contrato de rejillas y reparto de capas. Este último
  solo cambia capas, no el catálogo ni los datos BIM. No se amplía una lectura
  a las fases de escritura de la regeneración.
- `levels.load`, `general_options` y `opening_level` reutilizan las consultas
  dentro del ámbito; entregan copias de resultados mutables. No se guardan
  errores ni quedan consultas entre órdenes o documentos.
- Cubiertas: una validación completa al final, después de preparar las
  identidades. Los lectores externos siguen validando. El aplazamiento interno
  se limita al objeto construido y se retira incluso si falla. El caso con
  estructura y pluviales pasa de trece validaciones a una.
- Un índice conservador de cajas descarta solo candidatos separados y conserva
  el orden original. Se emplea en dominios, solapes y bordes, sin cambiar sumas
  ni tolerancias. Once soluciones completas coinciden byte a byte con la base F;
  SHA-256 `02efe372d53928d00ea4ba1fc6ddfea50ea2af6a1c80088ccc7f2165d689ca20`.
- El emparejado energético busca por recinto, adyacente y elemento, manteniendo
  la cola y el orden de los recortes. La prueba evita la búsqueda global sobre
  cien límites incompatibles y conserva los motivos de límite 2b.
- PILAR indexa los extremos y conserva una lectura de fuentes por revisión.
  MOVERCARP reutiliza su estado geométrico, pero calcula la escala y la cota
  activa con sus valores actuales. Edición, Deshacer y Rehacer invalidan la
  lectura. Solo se conserva una entrada por herramienta.
- Ruido y pluviales usan las entidades del ámbito de lectura. El cambio en
  ruido se limita a ese punto autorizado del bloque D.

Pruebas locales: seis de consultas; cincuenta de integración y guardas; veintiocho
con regeneración del juego y ámbitos, incluidas las lentas; 87 de cubiertas,
índices y energía; 65 de previsualizaciones, pilares, cotas y guardas. Los fallos
iniciales se conservaron antes de introducir las optimizaciones. El resultado
de la matriz Windows/Linux se consigna en las comprobaciones del PR.

El contraste de contenido se repitió después de E con una ejecución nueva por
operación y los mismos DXF. Las ocho salidas y las ocho huellas de entidades
coinciden exactamente también en seis y doce plantas. Esta pasada comprueba
contenido; no sustituye las tres repeticiones de la tabla de rendimiento.

## E. Mantenibilidad

### Contextos y guía

Cinco dataclasses de carpintería y tres de conversión agrupan las referencias
que antes se transportaban como listas de parámetros. Conservan los controles,
las funciones de validación y los argumentos de señal originales. No se copia
el modelo ni se guarda un contexto en XDATA. Las ocho firmas quedan reducidas;
las pruebas de fichas, conversión y esquemas conservan su comportamiento.
El formateo va en su propio commit: los AST de los nueve ficheros afectados
coinciden exactamente antes y después.

GUIA_DEL_CODIGO.md describe el estado actual, los módulos reales de muros,
MEMORIACARP representación 6 e IngeCAD 0.8.3/IngeTrazo 0.6.6. La guía anterior
queda íntegra, byte a byte, en HISTORIAL_DECISIONES.md: 222.522 bytes,
SHA-256 `3684e8118b121505da88df588883a6cfb09b21e968905ec53d4beb15d1bc8131`.
Se conservan las atribuciones y licencias en la guía actual y en el historial.

### Limpieza y regresiones

- El registro elimina importaciones sin uso, la asignación de selección que se
  sobrescribía y los nombres estándar reexportados por el paquete. El manejador
  final mantiene menú contextual y cotas de selección.
- `create_wall` descarta la variable `corners`, conservando la llamada que valida
  eje, espesor y cara. La preparación de patios recibe el documento obligatorio
  y usa sus parámetros; desaparece el respaldo inalcanzable de 3 m.
  La escritura muerta `options['seccion']` ya no aparece en esta base: no se
  introduce otro cambio para simular una corrección ya resuelta.
- `opening_record` usa `ENCAJE_HUECO_MURO`, con el mismo 1e-8 anterior y su dominio
  documentado. La suma de capas no se redondea a seis decimales. Se suman exactamente
  los decimales declarados con aritmética racional de la biblioteca estándar y se
  convierte el total al tipo numérico del modelo. La agrupación del listado usa
  tolerancia sin modificar los valores.
  Así 0,025 + 0,07 + 0,025 conserva 0,12 sin truncar 0,120000003 cuando se declara.
  Un tipo que ya guarda un espesor nominal coherente con sus capas conserva ese
  valor mediante comparación con tolerancia; abrir o exportar no lo recalcula.
  La sustitución inicial por suma binaria se rechazó porque cambiaba la huella del
  expediente; se conserva ese fallo y no se regeneran las referencias.
- RECINTO reconoce un anillo con otro inicio o sentido mediante distancia y
  tolerancia, evitando duplicarlo. Crear similar de una defensa conserva albardilla
  y vuelo. DIVIDEMURO interpreta la respuesta de partes como un entero, sin
  reenviarla como otra opción. Se separan las variables de cortes y alturas en vistas.
- Duplicar una tipología añade sufijos numerados sin repetir nombre ni identidad.
  Deshacer de parcela restituye las etiquetas XDATA originales aunque fuesen
  ilegibles; también conserva la ausencia del registro y permite Rehacer.

### Extensión y miniaturas

La huella de `_arqbim_sync` incluye conectividad de aristas y caras, huecos,
orientación y marca de cara interior. No depende del orden de almacenamiento o
del vértice inicial y sigue ignorando el aspecto. El caso real de dos triangulaciones
del mismo cuadrado tiene cuatro vértices, cinco aristas y dos caras en ambos casos:
ahora se distingue la sustitución de la diagonal. No se modifica IngeTrazo.

La caché de miniaturas limita memoria a 256 iconos y 16 MiB de imagen, con retirada
de lo menos usado recientemente, y disco a 32 MiB de PNG propios, retirando los
más antiguos. La limpieza conserva nombres de archivo ajenos. El límite de imagen
no pretende medir la sobrecarga interna de objetos Qt; el número de entradas
también está limitado. La caché sigue siendo prescindible ante fallos de disco.

### Curvas3D: estudio, sin modificación

`legacy_tools.Curvas3DTool._finalize` crea una LINE por segmento con los puntos
recogidos, un rótulo Z junto al centroide y una POLYLINE 3D con la cota calculada
`base + i * paso`. Las LINE sirven de trazado en planta y la polilínea lleva el
relieve, pero comparten capa y no una identidad que explique su relación.
Además, se ejecutan varias órdenes independientes y el respaldo por círculos
solo actúa si falla la creación de la polilínea. No es un modelo de terreno ni
una triangulación de superficie.

Propuesta para otro encargo: decidir expresamente si la planta debe ser la
proyección de la polilínea 3D o un auxiliar persistente; separar capas y relacionar
ambas representaciones por identidad si se conservan; preparar todas las curvas,
rótulos y auxiliares en una única transacción, con validación previa y prueba de
cancelación, error, Deshacer/Rehacer y reapertura. No se elimina aquí ninguna
representación ni se modifica la herramienta.

## Guardas

El inventario inicial permanece inmutable (SHA-256
`30f97aa71a296a290e990dddf22e511bffc0d5b237021273aef67169badcb884`).
Quedan cero dependencias hacia capas superiores y cero excepciones de lectura externa.
Las únicas llamadas privadas pendientes son las tres reservadas por el encargo:
`ruido_hr` a `cumplimiento._num`, y `cubiertas_huecos_modelo` y
`cubiertas_huecos_tools` a `cubiertas_huecos._cm`.

| Firma larga restante | Parámetros | Justificación individual |
| --- | ---: | --- |
| `architectural_v10.edit_wall` | 26 | Interfaz de edición con opciones de dominio y consumidores existentes |
| `geom.esqueleto_cubierta._iterar_frentes` | 16 | Estado del algoritmo de frentes; reestructurarlo exige un alcance propio |
| `incendio_instalaciones.dotacion` | 14 | Magnitudes independientes de una comprobación normativa, con unidades distintas |
| `muros_recintos.create_space` | 14 | Fábrica con atributos del recinto, sin cableado de controles |

Una guarda nueva exige exactamente esas cuatro excepciones; no admite una firma
nueva de forma implícita. Las listas iniciales no se amplían ni se regeneran.

## Verificación y alcance pendiente

La matriz de aceptación exige Windows/Linux, nativo 0/1, batería completa, lentas,
cadena IFC sin omisiones, opciones en ventana real e instalación del paquete.
Además de las 108 pruebas ampliadas pasan 51 de remate, con empaquetado,
manual, guardas, vuelo cero y evento de cursor repetido sin desplazamiento global.
El último contraste de lectura pasa 43 pruebas, con conservación del espesor
nominal, juego común regenerado byte a byte, tipologías y ficha sin pérdida de
precisión. Los tres tipos de cada banco de seis y doce plantas mantienen también
su normalización exacta antes y después de proteger el nominal declarado.
DEFENSA supera 18 comparaciones de opciones en ventana real con OpenGL válido,
sin fallos; sus cuatro avisos se conservan en el informe del recorrido.
Las evidencias locales se entregan en [el ZIP de verificación](docs/evidencias_v1.49.78-dev.zip);
los resultados de cada combinación
se conservan además como artefactos de CI durante tres días.
SHA-256 del ZIP: `1cb5415913d16c8dea8809f12d453985cb1aecc9b2c1928645e7710ede24a271`.
El manifiesto interior identifica cada fichero; los XML rojos se distinguen
expresamente de las comprobaciones finales correctas.

En la primera ejecución de F falló el literal de versión de `test_spec`, que aún
esperaba 1.49.77. Se corrigió. La ejecución posterior de F+D pasa en Windows
0/1 y detecta en Linux la diferencia de presencia de `_last_cursor` de DEFENSA.
El diagnóstico demuestra que no cambiaban modelo ni historial: el movimiento
espontáneo del cursor rellenaba la caché en una entrada y no en la otra. También
se comprobó que QTest.mouseMove no entrega dos movimientos si la posición no cambia.
El arnés envía ahora un QMouseEvent síncrono al widget real, con la misma posición
antes de cada comparación, sin mover el puntero global de los otros trabajadores.
No excluye ese campo ni debilita la igualdad. La matriz final es la que debe
confirmar el cierre.

La CI de `f797349` confirmó 7.317 pruebas correctas y seis omisiones, pero falló
en dos recorridos de opciones: 42 comparaciones mostraban únicamente otra posición
de `_last_cursor`. Enter, Leave y la activación del visor podían adoptar el puntero
global después del movimiento controlado. Se reprodujo el problema con un evento
ajeno encolado. El arnés aísla ahora esos eventos solo en el visor del recorrido
de teclado y botones, desde antes de mostrar la ventana, y admite su movimiento
controlado síncrono. No afecta a los demás widgets ni a las pruebas de gestos.
Pasan las tres pruebas de aislamiento y las 42 comparaciones reales antes fallidas,
todas idénticas y aceptadas; no se elimina un caso ni un campo de la comparación.
El artefacto fallido completo se conserva en las evidencias. La aceptación exige
la nueva matriz completa, no esos resultados parciales de la ejecución anterior.

No entran el lector FOTOCADEX ni el traslado de entregas desde visor-unificado-bim:
ambos están previstos para la versión posterior a integrar la 1.49.78. No se borra
ninguna rama ni ningún fichero de aquel repositorio. Word y PDF los genera CLAUDEM
solo si el propietario los pide. Las zonas reservadas permanecen intactas salvo
el cambio de lectura expresamente autorizado de `ruido_hr` en D.
