# Informe de v1.49.73-dev — cierre de la 72 y adaptación a IngeCAD 0.8.2.1

28-12-2026. Rama `codex/v1.49.73-dev`, propuesta para revisión de Claude, sin fusionar.
Base integrada: `ebffa4b3a01135cfadb1a767cc6e017570523d7a`.

## Estado de los bloques del encargo

- **A: terminado, integrado y entregado.**
- **B: cambios subidos; verificación completa en curso.** No se da por aceptado hasta cerrar Windows y Linux.
- **C: en pausa por indicación del propietario.** Se espera la fuente de la vivienda sencilla cuando Claude esté disponible. No se han modificado el contrato, las comprobaciones normativas ni los ejemplos documentales. No se presenta esta entrega como cierre de C.

## A. Cierre de v1.49.72

El ensayo de `6a8dfcb` descubrió en Linux una carrera al copiar bytecode que otro
proceso podía reemplazar. `21dd096` excluye `__pycache__` y `*.pyc` de las cinco
copias de fuentes afectadas; la regresión falla antes del cambio. No cambió los
módulos de la aplicación.

[CI 52170470638](https://github.com/Urkoh00/arquitectura-bim2d-ingecad/actions/runs/52170470638),
commit `21dd09687cf4dee99a3d49ab0ffb3f5bfdcc5900`:

| Plataforma | Batería | Cadena IFC | Instalable |
| --- | --- | --- | --- |
| Linux | 6904 correctas, 6 omitidas | 7 correctas | Construido y comprobado |
| Windows | 6904 correctas, 6 omitidas | 7 correctas | Construido y comprobado |

Esta CI utilizó **IngeCAD 0.8.1**, commit `42a39660198e48f44cd427f967174fe8cc7f7da6`,
e IngeTrazo 0.6.6. El ensayo de 0.8.2.1 corresponde a B.

Tras el verde se fusionaron PR #4 (`4f108e3`) y PR #3 (`ebffa4b`), mediante
commits de fusión. La comparación de archivos con el commit ensayado está vacía.
`integraciones/v1.49.72-dev` conserva el integrado.

[Entrega A: ZIP, SHA256SUMS e informes](https://github.com/Urkoh00/visor-unificado-bim/tree/deliveries/igz01-coordenadas/entregas/ARQBIM_CIERRE_v1.49.72-dev_2026-12-27).
El ZIP se construyó desde `ebffa4b` y se comprobó con `scripts/comprobar_paquete.py`:
76 copias verificadas y tres cargas correctas. SHA-256:
`1afcf201d01ca2992115ce2c0ad4266df429e70f8a091526cb4ec2d16081e6f3`.

## B. Opciones de la línea de órdenes

Objetivo: **IngeCAD 0.8.2.1**, etiqueta oficial, commit
`6ba2c2fb8447da6d3f2255c856b027559fb57ad4`, e **IngeTrazo 0.6.6**.
No se han modificado los anfitriones ni enviado comunicaciones a sus repositorios.

`anfitrion.preparar_opciones` adapta el aviso al `shown_options` público del
anfitrión. Añade pistas explícitas inequívocas, conserva los nombres completos y
`#n`, y evita las palabras reservadas de referencias a objetos. Un conmutador
no mezcla su estado Sí/No con la abreviatura. Una barra de una etiqueta numerada
se presenta como `∕`, sin alterar el valor que recibe su campo: `PYL 78/48` y
`Alicante/Alacant` siguen siendo una opción cada uno. El adaptador conserva la
explicación completa en la línea y el rótulo abreviado junto al cursor.
Los códigos de los nombres numerados, como «(RHS)» y «(EPS)», se conservan;
se separan tipográficamente de la pista que interpreta el anfitrión. Repetir
un aviso ya preparado tampoco altera el nombre del catálogo.

La prueba usa **MainWindow, ToolController, CommandLine y sus botones reales** con
Qt `offscreen`. Cada botón se compara con el nombre escrito: estado de la
herramienta, siguiente aviso, mensajes, diálogos, metadatos BIM, parámetros e
historial. No compara solo que el handler devuelva True. Recorre todas las
órdenes registradas sin un límite de 14 opciones, continúa por las preguntas
siguientes y prueba por separado la selección de fuentes y los puntos guiados.
Las fichas iniciales válidas se aceptan mediante su botón real antes de recorrer
las opciones de dibujo. En el recorrido guiado, las coordenadas se introducen
después de completar la configuración textual con valores válidos; el censo
completo ya comprueba esa configuración.
Las variantes con guion tienen una aserción que prohíbe tanto fichas como
selectores de archivo, también al pasar a otra herramienta.

### Resultado antes del cambio y correcciones adicionales

El primer recorrido de seis órdenes reunió **228 comparaciones, 51 avisos y
208 diferencias de efecto**. Está conservado en
`docs/evidencias_v14973/botones_foco_antes.json`. Era un recorrido dirigido a
las causas conocidas, no un censo completo de la versión anterior.

El recorrido ampliado detectó además:

- Rótulos descriptivos que perdían la palabra significativa («punto de Inserción»,
  «altura de Texto», capas de muro/pilar/carpintería). Se conserva su clave declarada.
- EJES/REJILLA y EDITAREJE anunciaban opciones que requerían un argumento junto
  al nombre. Ahora piden el dato y reutilizan la validación que ya tenían.
- ARMARIOBIM no atendía Fin. Usa el mismo cierre que Intro.
- RECINTO ofrecía Retroceder sin puntos y CUMPLIMIENTOCTE mostraba una instrucción
  numérica como si fuese una opción. Solo se ofrecen las acciones disponibles.
- SUPERFICIES conserva el agrupado por planta y la escalera textual da prioridad
  a las acciones del trazado, como su orden con ficha.
- La opción Armario de `-CARPINTERIA` arrancaba `ARMARIOBIM` con ficha. Continúa por
  `-ARMARIOBIM`, sin cambiar la geometría ni los campos compartidos.
- En BLOQUE, el resumen de ancho, fondo y giro ocupaba el primer par de corchetes:
  el anfitrión lo convertía en un botón y no ofrecía las acciones del mueble.
  Las medidas se muestran entre paréntesis y las acciones siguen entre corchetes.
- Desactivar el plugin retiraba un filtro del antecesor del viewport, aunque
  estaba instalado en el viewport. La retirada usa su dueño real y tolera los
  eventos que ya estaban encolados.

Las pruebas nuevas de entrada de valores fallan en los **nueve casos** al
aplicarlas a las fuentes anteriores. Evidencia roja y verde en
`docs/evidencias_v14973/opciones_valor_*.log`. Las referencias congeladas y el
registro de avisos estáticos admitidos no se han regenerado.

### Abreviaturas que eran ambiguas

Un nombre completo y una abreviatura inequívoca conservan su respuesta. Una
abreviatura que nombraba varias opciones se rechaza con un mensaje; no se elige
la primera. Entre los casos comprobados:

| Aviso | Clave anterior ambigua | Opciones que se distinguieron |
| --- | --- | --- |
| DATOSCTE textual | R, A, F | Radón/Rayo/Ruido; Aparcamiento/Agua caliente; Fachadas/Fotovoltaica |
| TIPOLOGIAS textual | A, E | Asignar/Actualizar; Editar/Exportar |
| ALZADOARQ | O, A | cOtas/Obsoletas; Actualizar/Alcance |
| SECCIONARQ | O | cOtas/Obsoletas |
| LINEASAMURO | P | Procedencia/Paralelismo |
| ARMARIOBIM y otros avisos con Ficha/Fin | F | Ficha/Fin |

La prueba previa de LINEASAMURO que escribía `p` ahora escribe `paralelismo`:
`p` ya era ambigua con Procedencia. Mantiene la misma comprobación del valor
0,02 y de los muros, pilar, puerta y capas creados. La prueba del mensaje completo
solo admite las nuevas pistas entre paréntesis: sigue comprobando que no se
pierda ninguna palabra ni se recorte el aviso de la línea.

### Temas y documentación

Se revisaron los **83 iconos** y las fichas de muro, carpintería, escalera,
cubierta y tipologías, la línea de opciones y la validación de parcela en claro
y oscuro. Las **16 capturas reales** están en
`docs/evidencias_v14973/capturas.json` y esa carpeta.

El texto de validación de parcela tenía contraste 3,46 en el caso que fallaba:
ahora usa la paleta efectiva y una relación mínima de 4,5. El icono de perspectiva
se perdía en oscuro: utiliza el trazo que el anfitrión adapta a ambos temas. Las
pruebas alternan el tema con la ficha abierta y renderizan el icono real.

Se actualizaron versión, README, guía rápida, guía del código, CHANGELOG y
novedades del manual. La CI queda anclada a las versiones indicadas y ejecuta
también las cuatro pruebas lentas.

## Resultados de verificación

Los resultados finales de la batería y del recorrido están pendientes de cierre.
No se confunden las ejecuciones interrumpidas o fallidas con pruebas aceptadas.

Ya comprobado localmente:

- 16 controles dirigidos a las regresiones de CI, sin fallos.
- 69 opciones en 11 avisos de MURO, PILAR, RECINTO y ESCALERAARQ después de aceptar
  sus fichas iniciales por el botón real: sin diferencias.
- Cuatro pruebas lentas, sin fallos.
- Siete pruebas obligatorias de la cadena IFC, sin omisiones ni fallos.
- 146 opciones después de seleccionar la fuente: 40 avisos, sin diferencias.
- 236 opciones y 60 avisos de `-CARPINTERIA`, incluido el paso a `-ARMARIOBIM`,
  sin diferencias y sin abrir ninguna ficha ni selector de archivo.
- 33 comparaciones en cuatro avisos de BLOQUE y -BLOQUE, sin diferencias tras
  corregir los corchetes informativos; 88 pruebas de opciones, inserción,
  catálogo y colocación junto a paredes correctas. Los dos casos nuevos fallan
  antes del cambio. Véanse `bloque_botones.json` y `medidas_mueble_*.log`.
- En dos DXF sintéticos congelados antes de B, el expediente y el BC3 se conservan
  **byte a byte**. Se fijaron en ambos escritores la fecha, la versión del generador
  y el título del documento para comparar el contenido. Son 59 comprobaciones en
  la vivienda y 56 en el bloque; se conservan las huellas de modelo.
  Véase `docs/evidencias_v14973/exportaciones_B.json`. Son casos propios de
  regresión, no las fuentes de los ejemplos documentales de C.

La repetición local de la batería completa se detuvo al agotarse el espacio del
contenedor por las copias de las pruebas, sin contarla como aceptada. Se retiró
solo su directorio temporal exclusivo, conservando el registro. La aceptación
completa se ejecuta en las dos máquinas de GitHub.

El bucle de prueba de Qt despacha expresamente `DeferredDelete`, porque no hay
un `exec` exterior. También libera las fichas iniciales de la medición anterior
después de cancelar su herramienta; conserva las fichas visibles y permite leer
sus campos tras `exec`. Ambas correcciones tienen pruebas que reproducen la
acumulación anterior. Son cambios del arnés, no del ciclo de vida de las fichas
en la aplicación. La CI conserva los XML y los recorridos como artefactos.

La primera batería local extensa quedó invalidada por una colisión entre
limpiezas de directorios temporales de ejecuciones de pytest simultáneas. Se
repite con un `--basetemp` exclusivo. En CI, la primera ejecución completa de B
identificó las regresiones descritas arriba; Windows detectó además que el arnés
intentaba borrar su propio directorio de trabajo. El arnés sale de ese directorio
antes de limpiarlo, también al producirse una excepción. No se relajaron las
comprobaciones para ocultar estos fallos.

## C. Datos para MEMORIAS-CTEX: pendiente

Están disponibles el encargo y las once solicitudes. Se han identificado las
funciones y preparado dos modelos propios para comparar antes y después.
**No se ha aplicado una ampliación parcial de C al producto.**

Para regenerar ambos ejemplos se ha contrastado la fábrica de pruebas con sus
identidades documentadas. El modelo **DB-HR ya se ha recuperado**: 42 identidades,
236 registros; reproduce exactamente la huella
`425b554cd2c4cce4bdc14bf9122676b62273347be5b721d0826134bebe9d4dfd` y todo el
contenido del expediente, excluidos los campos volátiles. Es un DXF reproducido
con el mismo modelo BIM, no una copia binaria del dibujo original.

En la **vivienda sencilla falta la identidad BIM original del único recinto R**:
no figura en el expediente anterior. Sus demás identidades y los datos del tipo
de ejemplo están documentados, pero no bastan para verificar la huella
`df9986ed1e9e73da761fe352b0fe3ddcedae3aee9e1b2f37822767e8577926d1`. Se ha pedido
la ruta del dibujo o del generador original, o ese identificador completo.
No se le ha trasplantado la huella a otro modelo ni cambiado la referencia para
que parezca conservada. La fuente DB-HR verificada y los scripts de comprobación
quedan preparados fuera del producto para completar C cuando se disponga del
dato que falta.
El propietario ha indicado que no puede facilitarlo hasta que Claude esté
disponible a las 17 h y ha autorizado detener C. La hora por sí sola no sustituye
al dato pendiente: se retomará cuando llegue el DXF, su generador o la identidad.

Cuando estén esas fuentes se completará C como bloque separado: datos
aditivos, prueba de retirada de claves nuevas, actualización del contrato,
ejemplos regenerados y respuesta completa de las once solicitudes. Las 003,
009, 010 y 011 continúan fuera del alcance, sin versión prevista.
