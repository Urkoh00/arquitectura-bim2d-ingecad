# R52: baño accesible y equipamiento de centros juveniles

Propuesta para revisar sobre v1.48.53-dev. Solo IngeCAD 0.8.0 e IngeTrazo
0.6.4.2. La versión del plugin no se renumera antes de la integración de Claude.

## Elegir y colocar

Abra **BLOQUE**, filtre una familia y elija una miniatura. El aspa roja señala
la esquina de inserción; es una marca de la interfaz y no se dibuja en el plano.
La esquina preferida sigue siendo la posterior izquierda sobre el suelo de la
planta elegida. En equipos murales o colgados el punto continúa en el suelo:
la geometría lleva su cota de montaje. Elija otra planta o un desplazamiento de
montaje en la misma ficha; se utilizan los niveles y capas existentes.

Planta, Alzado, Lateral, Sección y Axonométrica salen de la definición física.
Ancho y Fondo cambian el diseño. ESCALA transforma la pieza completa y sus
herrajes; abrir la ficha conserva esa escala de detalle. Las nuevas barras usan
secciones facetadas ligeras. No se incluyen modelos ni bibliotecas ajenos.

**Coronación sobre suelo** es la cota superior del conjunto mural sobre su base,
no la altura de material. En el plato enrasado se muestra **Espesor bajo suelo**.
El contrato mide el ancho, fondo y altura reales del cuerpo en su marco local:
un espejo colocado hasta 1,50 m no se mide como una placa de 1,50 m de alto.
Las dimensiones nominales y el montaje quedan conservados en los parámetros.

## Baño accesible

La familia reúne inodoro con cisterna/respaldo, asiento anular y descarga de gran
superficie; lavabo suspendido sin pedestal, vaso abierto y palanca gerontológica
alargada; barras fija, abatible con retorno, en U y vertical; espejo inclinado;
ducha enrasada con pendiente y rejilla; grifería de ducha con palanca y rociador;
asiento abatible con respaldo; llamada con cordón y placa para señalización.
La placa es un soporte geométrico: no sustituye al símbolo normalizado ni acredita
contraste o señalización reglamentaria. El símbolo PMR existente sigue disponible.

Se han revisado los gráficos del Manual de accesibilidad universal para el sector
de la construcción (Junta de Extremadura, abril de 2022), fichas 36, 37 y 38,
páginas 46–48. Se utilizan como referencia explicativa; los requisitos proceden
de las fuentes oficiales enumeradas en NORMATIVA_Y_ALCANCE.md. No se copian sus
fotografías, productos ni ilustraciones dentro de los bloques.

Valores iniciales: asiento a 0,47 m; borde de lavabo a 0,85; espacio inferior
sin pedestal; barras con diámetro nominal 35 mm y agarre horizontal a 0,7325;
espejo con borde bajo a 0,90 e inclinación de 10° hacia la persona; ducha sin
bordillo, material bajo el suelo, pendiente máxima inicial 2 %; asiento de ducha
real de 0,40 × 0,40. Las cotas se refieren a las superficies modeladas. No se
impide documentar un elemento existente diferente: la ficha muestra avisos.
Después de una escala no uniforme se debe revisar la pendiente de la ducha.

**Asiento, Borde, Diámetro, Inclinación y Lado** se ofrecen solo en las piezas
que los utilizan. La variante textual comparte el catálogo y su validación:

```text
-BLOQUE
tipo barra_abatible
longitud 0.70
lado derecha
diametro 0.035
2,3
```

En la barra abatible Longitud modifica Fondo; en las demás piezas modifica
Ancho. Un parámetro específico que no corresponde a la pieza se rechaza.

## Amueblar un recinto accesible

Defina un recinto por polilínea y asigne el uso **Aseo accesible** o **Baño
accesible**. En BLOQUE active el amueblado por recinto, o use:

```text
-BLOQUE
recinto
1.5,1.5
```

La acción termina al señalar el recinto: no hace falta escribir Fin. Se propone
un conjunto completo de **14 INSERT**: 13 físicos y una ayuda de giro. El caso
sintético de 3 × 3 m sirve para estudiar la distribución, no como tamaño mínimo
universal del aseo. El buscador prueba orientaciones de sus bordes, respeta
contorno, islas, pilares y barridos conservadores de puertas, y comprueba el giro
como un círculo analítico de Ø1,50 m. Las cinco reservas miden 0,80 × 1,20:
dos laterales del inodoro, frontal del lavabo, y laterales de ducha y asiento.
La separación entre los ejes físicos de las barras del inodoro es 0,675 m.

Las reservas pueden compartir suelo libre. Los apoyos y mecanismos murales
prescritos no se tratan como armarios en esas reservas. El informe no sustituye
la comprobación del itinerario desde la entrada, la apertura hacia fuera o
corredera, ni las condiciones de instalación, fijación y funcionamiento.

La operación usa **un Deshacer** y restaura las mismas identidades al Rehacer.
Un fallo intermedio revierte muebles, bloques, capas y recursos creados.
Si el conjunto no cabe no se deja un baño parcial. Si ya hay muebles asociados
al recinto se pide revisión manual, sin duplicarlos ni eliminar objetos propios.
Las ayudas de transferencia pertenecen al mismo INSERT de su aparato y viajan
con él; no son entidades independientes que se queden atrás al moverlo.

## Equipamiento juvenil

- Informática: puesto corrido de 1–4 módulos, silla de oficina, CPU, monitor,
  impresora abierta/cerrada, trazador de corte y rack de 1–4 módulos con bobinas.
- Skate: cuarto de tubo, rampa doble, plataforma con rampas y raíl, cajón,
  raíl, bank, plataforma baja y pirámide. Altura y desarrollo son editables.
- Parkour/calistenia: plataformas, barras de salto, muro, estructura, dominadas,
  barra fija, paralelas, espaldera y anillas.
- Danza: barras de ballet mural/de pie, aro/telas con anclaje representado,
  y espejo mural de sala.
- Juegos: ping-pong abierto y plegado, futbolín, mesa modular y silla apilable.
  Abierto/plegado son dos tipos de catálogo, no una animación de plegado.
- Fotografía: mesa húmeda con cubetas vacías, ampliadora y armario opaco.

Son modelos genéricos de planificación, no proyectos de fabricación ni aparatos
con prestaciones deportivas certificadas. No se calculan cargas, caídas,
anclajes, distancias de seguridad del deporte o comportamiento de las telas.
La opacidad, ventilación del laboratorio y secado son intención de uso, no una
instalación calculada. Consulte dimensiones y clasificación de cada pieza en
INVENTARIO_R52.json y sus láminas de vistas.

## Persistencia y exportación

El dibujo sigue usando INSERT nativos con UUID, definición compartida y nivel.
Se conserva la persistencia DXF y el recorrido de regeneración existente.
La clase IFC específica se declara, pero el escritor vigente recibe proxies
explícitos. No se anuncia un IfcFurniture o IfcSanitaryTerminal nativo inexistente.
La exportación IFC sigue siendo experimental y no se ofrece en Planos 2D;
el perfil cambia la oferta, nunca los datos ni el volumen del modelo.

La reserva heredada de SIMETRÍA seguida de Deshacer en portadores INSERT sigue
fuera de R52: véase la incidencia y el reproductor R51. No se ha modificado
IngeCAD, IngeTrazo ni el reactor general para ocultarla.
