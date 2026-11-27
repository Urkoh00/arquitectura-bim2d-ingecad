# R34b — brochales de patio y perfiles SHS/RHS

Base: v1.48.35-dev. R37 y sus parciales 17/18 ya están integrados; no se
reaplican. Este tramo cierra las dos reservas sin ampliar los estados límite
comprobados: `OK` sigue significando flexión y flecha instantánea bajo R37.

## Brochales de patio

El generador de R34 consultaba `faceta.holes`. En B0-04 manual, el patio está
repartido entre los contornos exteriores de los ocho paños y esa lista está
vacía en todos ellos. Ahora se recorren las aristas de la solución completa
que referencian lados identificados de los anillos interiores de la fuente.
Se crea un brochal por cada borde real de patio, dentro del mismo generador.
Para B0-04 hay exactamente cuatro, uno por lado; no se duplican los que antes
ya existían en un paño con hueco interior.

Cada brochal conserva papel `brochal`, nivel, sección y UUID de R34. Su referencia
usa las incidencias del paño y el lado fuente. No contiene coordenadas como
identidad. El formato de referencia de los brochales ya existentes se mantiene.

La declaración derivada `support_declaration` identifica el anillo, los lados
fuente y los miembros de apoyo de cada extremo mediante sus referencias
semánticas. En B0-04 son las limas que llegan a las esquinas del patio. El enlace
puede estar en el extremo acreditado de una lima; en un par receptor exige una
posición interior. Un cruce par–correa no se convierte en apoyo.

Los pares que terminan en el patio usan ese brochal declarado. Si se retiran
los brochales, los 24 pares que carecían de apoyo vuelven a `SIN DATOS`; los
cuatro pares de esquina que ya remataban en una lima conservan ese apoyo.
No se acredita un brochal que no tenga resueltos sus enlaces de montaje.

`estructura_enlaces.py` separa la transmisión de reacciones de la preparación
de cargas de R37. Acumula primero los hijos y después verifica sus receptores,
en orden topológico: par → brochal → miembro de apoyo. Las reacciones son
puntuales; no se sustituyen por una carga uniforme media. Se conserva la regla
de R37 para no sumar dos veces a las limas el paquete de cubierta que ya
integran como medio triángulo. Los enlaces cíclicos o no resueltos se diagnostican.

En el patio de referencia, los 24 pares pasan a tener cálculo ELU/ELS y los
cuatro brochales reciben sus reacciones. Esto no acredita las cumbreras o los
otros nudos que ya carecían de apoyos/cargas suficientes en R37. La comprobación
local de un par no se confunde con la capacidad o el diagnóstico global de
otro miembro.

Generar, retirar o editar estos brochales usa la transacción de cubierta
existente, con un único Deshacer/Rehacer. La copia remapea los UUID y las
referencias sin compartir identidades con el original.

## Tubos SHS/RHS: geometría y criterio de radios

El catálogo conserva las 29 filas y todas las propiedades resistentes y masas
tabuladas de R37. A los cuatro SHS/RHS se añaden, en metros:

- `espesor = t`;
- `r_ext = 2t`;
- `r_int = t`;
- `criterio_radios = "r_ext=2t; r_int=t"`.

Es un **criterio de modelado idealizado**, autorizado por R34b para el tubo
conformado en frío; no se presenta como radio certificado de un fabricante.
Las esquinas interior y exterior son concéntricas y conservan pared de espesor t.
Cada cuadrante usa dieciséis cuerdas. El área de la malla se contrasta con el
área analítica del rectángulo redondeado exterior menos el interior.

La extrusión tiene contorno exterior, hueco interior en ambas tapas y caras de
pared interiores/exteriores. No se exporta como un macizo. Área, volumen y
superficie geométricos incluyen el hueco. La masa y las propiedades resistentes
son las tabuladas; se conserva la densidad equivalente de R37 para hacer
coincidir masa nominal con volumen de malla × densidad del registro. Esa
densidad no sustituye la del material térmico ni se recalculan Iy/Wy a partir
de una caja envolvente.

El contrato incluye espesor y radios en `params.section`, junto al criterio.
Las escalas uniformes multiplican espesor y radios por s y mantienen las reglas
de área, inercia y módulo de R37. La edición ordinaria de ancho/canto o la opción
«Sin clase» no convierten silenciosamente el tubo en un rectángulo macizo.

## Cómo hacer que la propuesta elija un tubo

Con el catálogo actual, cada uno de los cuatro tubos está dominado por un IPE
de menor área/masa y mayores Iy/Wy, con los mismos E y fd. Por tanto, **ninguna
carga hace que un tubo sea el mínimo si se admiten las 29 filas indistintamente**.
No se alteran las cifras para forzar ese resultado.

En **Configurar**, cada papel ofrece ahora «familias admisibles para proponer»:
todas, tubulares SHS/RHS, SHS, RHS, IPE, HEB, UPN o rectangulares de madera.
La elección queda en `structure.verification.families`. El valor inicial es
«Todas las familias» y no cambia el comportamiento ni el material por defecto.

Para una solución tubular, el usuario declara una sección/material de acero
y elige la familia admisible de ese papel. La propuesta sigue escogiendo la
menor área que pasa entre los candidatos admisibles, recalculando su peso propio.
Si la familia no tiene perfiles del material elegido, Configurar lo explica;
no cambia el material en silencio. La familia filtra la propuesta, no fuerza
la sección ya dibujada. Ficha y variante con guion comparten campos y acciones.

La propuesta no modifica el modelo. Solo «Aplicar propuesta» asigna perfiles,
con una transacción y un Deshacer. En el recorrido nativo, los pares reciben
SHS-100x5 y los brochales RHS-150x100x5; U/REDO restaura exactamente el contrato.

## Comprobaciones y entrega

Las pruebas cubren las cuatro aristas del patio, los 24 pares, reacciones en
los apoyos declarados, retirada de brochales, UUID/copia, persistencia DXF,
geometría hueca estanca, volumen por caras, masa nominal, radios escalados,
mínimo por familia y paridad de interfaces. Las dos expectativas antiguas que
documentaban las reservas en `test_r37_modelo.py` pasan a comprobar su cierre.

Los recorridos nativos incluyen generación y verificación en IngeCAD, asignación
SHS/RHS, variante con guion sin cuadros ni selectores y capturas 3D en IngeTrazo.
El techo y otros objetos se ocultan solo en presentación para inspeccionar las
barras. Las capturas axiales de los tubos usan cámara paralela y muestran el
hueco real de las tapas; no se editan las imágenes ni la geometría para la captura.

La extensión recibe los mismos módulos puros mediante el empaquetador común.
No se modifican los anfitriones, no se añaden dependencias externas, no se usa
código Lisp ni planos privados, y no se usan bibliotecas de SketchUp.
