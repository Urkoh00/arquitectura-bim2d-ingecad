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

## Segundo parche de la serie

El segundo parche añade radios, pared hueca y selección SHS/RHS por familia.
La serie completa se aplica en orden sobre v1.48.35-dev.
