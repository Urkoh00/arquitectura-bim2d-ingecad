# Biblioteca paramétrica para plantas, alzados y secciones — R49

30-11-2026. Base v1.48.47-dev. Propuesta para revisión e integración de Claude.
No sustituye una versión oficial. Los muebles físicos ya generan sólidos para las vistas y el contrato.

## Seleccionar e insertar

1. Ejecutar **BLOQUE** en el perfil **Planos 2D**.
2. Elegir una familia o escribir en el buscador. Seleccionar una miniatura.
3. Elegir la **planta del edificio**, y revisar ancho, fondo, alto, giro y montaje sobre suelo. La galería muestra miniaturas axonométricas de los objetos físicos; la vista grande permite
   Planta, Axonométrica, Alzado, Lateral y Sección con los parámetros elegidos.
4. Elegir el **punto de inserción** entre las cuatro esquinas de la huella,
   siempre en el plano del suelo de la planta elegida.
   El aspa roja de la vista previa indica el punto que se situará en el clic.
5. Aceptar y señalar el punto en IngeCAD. Antes del clic no se crea nada.

Las medidas son metros. El giro es antihorario. El anclaje inicial es la esquina
**posterior izquierda**, junto a la cara que se coloca contra el muro. Se puede
elegir también posterior derecha, anterior izquierda o anterior derecha. El aspa
es solo una ayuda de elección: no se añade al bloque ni al documento. No se ofrecen
puntos centrales o en altura. En una huella curva, la esquina corresponde a su
rectángulo de implantación; en una huella en L sigue siendo una de sus esquinas exteriores.

La pieza queda como **un INSERT CAD nativo** en `ARQ-MOBILIARIO`, con UUID y datos
propios. La planta se guarda con su identificador y usa las subcapas de niveles existentes.
Por defecto se propone la activa; elegir otra no cambia la planta activa del dibujo.
Se mueve, gira, escala, refleja y copia con las órdenes de IngeCAD. La copia
tiene su identidad y Deshacer/Rehacer la conserva. Un Deshacer retira una inserción
completa, incluida su definición de bloque cuando no queda otro usuario de ella.

## Catálogo renovado

Las 27 piezas previas se han rehecho con el mismo generador que las 64 nuevas.
Se conservan sus identificadores de tipo. No hay una segunda colección de piezas
«antiguas» con los mismos nombres. Total: **91 piezas en nueve familias**.

| Familia | Piezas |
|---|---:|
| Dormitorio | 11 |
| Salón-comedor | 15 |
| Cocina | 18 |
| Baño/aseo | 15 |
| Garaje/otros | 10 |
| Lavandería y aparatos | 6 |
| Instalaciones visibles | 5 |
| Vegetación y exterior | 7 |
| Accesibilidad gráfica | 4 |

Se incluyen, entre otras: litera, cuna, cómoda y tocador; sofá rinconero, aparador,
vitrina y librería; módulos de cocina, columna, isla y barra; fregadero doble,
campana, microondas y placas; mueble de lavabo, doble lavabo, inodoro suspendido,
mampara y accesorios; lavadora, secadora y acumulador; radiador, caldera y unidad
interior; vehículos, aparcabicis, jardín y ayudas gráficas.

Horno, lavavajillas y sillón ya existían: se rehacen y se conservan, sin duplicarlos.
Los diseños son genéricos y propios; no corresponden a productos de un fabricante.
El atlas de la entrega muestra las 91 piezas, sus medidas iniciales y anclajes.

## Parámetros y medidas

Ancho y fondo son la **huella total**. En las mesas con sillas y en la barra incluyen
los asientos, para que el dibujo no oculte vuelos sobre otras piezas o recintos.
En la mesa redonda la huella es circular y la mesa se representa dentro de ella;
no confundir diámetro total con diámetro del tablero. Ancho y fondo deben ser iguales
en las piezas circulares. Los círculos de giro son solo plantillas de referencia.

Las mesas permiten elegir de 4 a 10 sillas. En la rectangular se distribuyen por
parejas. Los módulos de cocina y las librerías permiten variar sus divisiones. Los muebles
con frentes admiten hasta doce módulos por lado, dentro del presupuesto gráfico.
Los muebles de cocina tienen **puertas y tiradores frontales físicos**, visibles
en alzados y secciones; los frentes en L siguen las dos alas. Los tiradores tienen
medida propia: cambiar el ancho no los estira. ESCALA sí transforma el objeto completo.
La cantidad elegida queda guardada: **ESCALA transforma lo dibujado, no añade
componentes automáticamente**. La ficha muestra un diagnóstico si una combinación
no es válida y no permite aceptarla.

El alto es una dimensión real del objeto 3D. Al cambiarlo se recalculan las piezas
físicas, sus alzados y secciones, desde la misma definición que usa la planta. **Montaje sobre suelo** es la distancia entre el suelo de la planta y la base
del cuerpo del mueble. Por ejemplo, planta a +3,00 m y montaje a 1,50 m sitúan
el cuerpo a +4,50 m, manteniendo el punto de inserción a +3,00 m.
Cambiar la elevación de la planta o usar NIVELASIGNAR conserva ese desfase, con
Deshacer/Rehacer. En elementos de pared hay que indicar el montaje deseado;
el usuario puede ajustarlo. Las recetas usan 0,90 m para la placa y 1,20 m para el
acumulador como valores de partida editables, sin atribuirles carácter normativo.

Los bloques antiguos ya insertados no se sustituyen en masa al abrir el dibujo.
La biblioteca nueva se usa al insertar desde R49. La edición nativa conserva
los datos y el dibujo de cada instancia, con sus referencias y Deshacer.

## Variante sin cuadros de diálogo

**-BLOQUE** usa el mismo catálogo, validación y creación. No abre una ficha ni un
selector de archivos. Ejemplo:

```text
-BLOQUE
Tipo libreria
Ancho 2.4
Fondo 0.35
Alto 2.1
Montaje 0
Modulos 4
Punto posterior_izquierda
Giro 30
3,4
```

`Tipo` admite identificador, nombre o número del catálogo. Las seis primeras
posiciones mantienen su orden. `Planta` recibe el nombre o identificador del nivel
existente y `Montaje` su desfase en metros. `Cota` sigue admitiendo la elevación
absoluta del cuerpo. `Fin` cancela. `Ficha` en la variante con guion
solo vuelve a mostrar el catálogo textual.

## Amueblar un recinto

En la ficha marcar **Amueblar un recinto por su uso al señalarlo**, o escribir
`Recinto` dentro de **-BLOQUE**. A continuación señalar un punto interior de un
recinto de la planta activa. El uso debe estar declarado en su ficha.

- Cocina: módulo bajo, fregadero doble, placa y frigorífico.
- Baño/aseo: inodoro, mueble de lavabo y ducha.
- Lavandería/lavadero: lavadora y acumulador.
- Dormitorio: cama doble, mesita y armario exento.
- Salón/comedor: sofá, mesa de centro y aparador.

Se prueban posiciones junto a los bordes y cuatro giros, usando el contorno real
del recinto y sus islas. No se invade un mueble existente ni un pilar. Para las
puertas se reserva una **caja conservadora del barrido**: puede dejar más espacio
del estrictamente necesario. No es una comprobación de circulación, accesibilidad
o cumplimiento normativo ni una optimización de interiorismo.

Las piezas que no caben se enumeran con su motivo, sin reducir medidas para hacerlas
caber. Las que sí caben se insertan juntas en **un solo Deshacer**. Si ocurre un
fallo durante la creación, se revierte el conjunto. Al repetir la propuesta se
omiten los tipos que ya están asociados al recinto; no se reemplaza el mobiliario
colocado por el usuario ni se crean duplicados de esa receta.

Para recintos con geometría complicada la búsqueda puede no encontrar una posición
que exista: la alternativa sigue siendo la inserción individual. Nunca se anuncia
que una receta incompleta sea un recinto totalmente amueblado.

## Ayudas solo 2D y exportación

Hay 14 tipos con `solo_2d=True` y alto cero: vehículos, vegetación esquemática,
contorno de piscina, aparcamientos y ayudas gráficas. No representan un sólido
constructivo. Las plantillas de giro y accesibilidad no certifican DB-SUA.

Los **77 tipos físicos son objetos paramétricos 3D esquemáticos**: bastidores,
colchones, cojines, respaldos, patas, tableros, carcasas y baldas donde procede.
Las vistas no se dibujan como bloques independientes: ALZADOARQ y SECCIONARQ
consumen las mismas caras del contrato. El volumen es el de la unión de sus
piezas, sin contar dos veces los encuentros. No son modelos de fabricación.

El modelo se conserva igual en los perfiles Planos 2D, Modelo BIM y Modelo Térmico.
El perfil solo decide qué funciones se ofrecen. En IngeTrazo 0.6.4.1 las clases
específicas de mobiliario todavía no están en la lista del escritor: se emplea
**IfcBuildingElementProxy** con el tipo y clase original preservados en los datos.
No se falsean clases MEP ni se anuncia IFC de mobiliario nativo completo. La
exportación IFC continúa siendo experimental. La edición paramétrica de estos
muebles se hace en IngeCAD: esta entrega no añade un editor de mobiliario a la
extensión de IngeTrazo. Véase `NOTA_IFC_R49.md`.

Las miniaturas son proyecciones de los sólidos. La planta añade trazos convencionales
ligeros a sus perfiles. Las cotas y transformaciones se comparten: una segunda
geometría independiente para los alzados no existe. Las vistas generadas conservan
las dependencias del mueble y detectan su movimiento como un cambio del modelo.

## Puerta fusionada

El criterio añadido por el propietario a R49 conserva la puerta de **v1.48.47-dev**
y añade tapajuntas por las dos caras y manillas visibles en planta. La base sigue
calculando hoja, cerco, hueco, mano y sentido. **No se sustituye por la puerta v9.1**
ni se reproduce su manilla interior incorrecta.

Los tapajuntas se ajustan en CARPINTERIA y en las variantes textuales: ancho,
espesor y caras. Ancho cero los desactiva; no se activa una sustitución global
de puertas al abrir un dibujo. En las láminas se usa ancho 70 mm en ambas caras.
Las manillas de planta se proyectan desde las piezas actuales del plugin y se
comprueban reflejadas y giradas. La lámina identifica expresamente la fusión
como la opción correcta.


**Corrección final de la lámina.** Se conserva la manilla interior junto al arco,
y se refleja la exterior respecto al eje de la hoja. La prueba compara los tres
puntos de cada L en doce orientaciones, además de conservar las coordenadas de la
interior aceptada por el propietario.
