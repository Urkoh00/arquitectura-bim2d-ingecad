# R53 — parcial 01 para revisión de Claude

Fecha: 2-12-2026. Base: ZIP v1.48.57-dev aportado por el propietario.
SHA-256 del ZIP base:
`e0b11714e111224b41f7fd98547429a8f03317d990ff77a1128dd947fc4a2355`.
La instantánea Git local es `4d3871d3bb65f3d4a24e165616372213567edd3b`;
**no es un commit del main privado**. La consulta del repositorio privado devuelve 404.
No se identifica un main posterior ni se reaplica una entrega anterior.

Es una propuesta parcial, no el cierre de R53 ni una nueva versión oficial.
El propietario autorizó su depósito en la rama habitual de entregas el 2-12.
No se envían incidencias, comentarios, PR ni propuestas a los anfitriones.

## Resultado para el usuario

El diálogo de cubierta organiza la edición por pestañas y muestra la planta y
una sección de la solución real. Para una cubierta nueva creada por la orden,
curvas, pendientes, nombres y cotas nacen activados; el cuadro se solicita aparte.
Los modelos existentes conservan sus opciones. CUBEDIT permite volver a la ficha
sin crear otra cubierta y CUBCSV escribe su medición sin modificar el dibujo.

Las manillas se apoyan en la hoja y siguen la mano de apertura. Con tapajuntas,
el cerco ocupa todo el espesor hasta 20 cm; en espesores mayores se exige una
posición enrasada y se representa la única cara correspondiente. No se coloca
un tapajuntas flotante para aceptar una combinación imposible.

## Matriz de alcance

| Apartado | Estado en este parcial | Evidencia y límite |
| --- | --- | --- |
| A001 | Resuelto | El submenú de legado ya existía: se aclaran nombre y ayuda, sin duplicarlo. |
| A003 | Resuelto | EXPORTARBIM informa que el límite virtual no se edita en IngeTrazo. |
| A004 | Resuelto | Aviso de clase declarada distinta de proxy; el contrato conserva su clase real. |
| A005 | Pendiente | No se añade una conversión de unidades incompleta; véase el apartado siguiente. |
| A002 | Abierto | Medianera resuelta; patios y arranques distintos conservan los límites del motor. |
| B1 | Resuelto | Retirados los cuatro vehículos del catálogo, tipos y trazos; aparcabicicletas conservado. |
| B2 | Pendiente | La base ya edita separación y lado con EDITARCOTA; falta el recorte de las líneas en las burbujas. |
| B3 | Resuelto | Ensayos de mano/lado, ángulos y muro recto/curvo; símbolo derivado del mismo motor. |
| B4 | Resuelto | Espesores, posición, memoria y cantidades; retranqueo incompatible rechazado expresamente. |
| B5.1 | Parcial | Trazado y cuadro/CSV de pluviales y vistas comprobados; no se cierra el estado fuera de tabla. |
| B5.2 | Resuelto | Ficha con controles y figura propios, apoyada en la representación existente de Claude. |
| B5.3 | Resuelto | Porcentaje, grados y m/m explícitos; el texto sin sufijo siempre significa porcentaje. |
| B5.4 | Parcial | Medianera sin avance ni faldón; no se amplía aquí el solucionador automático de patios/desniveles. |
| B5.5 | Resuelto | CUBEDIT y variante de línea, identidad estable, operación no destructiva, un Deshacer. |
| B5.6 | Resuelto | CUBCSV y variante de línea: ruta escrita y escritura atómica del cuadro real/proyectado. |
| B6 | Pendiente | Falta la figura acotada del forjado en la definición de plantas. |
| B7 | Pendiente | Faltan los dos modos de altura de muro/pilar vinculados al forjado superior. |

## Decisiones y correcciones adicionales

1. La pendiente se almacena en m/m. Solo las entradas humanas se analizan con
   unidades; Intro conserva el valor ya calculado. El selector reformatea sin
   introducir una deriva numérica. `32`, `32%` y `0,32 m/m` describen el mismo
   faldón. `0,32` sin sufijo describe **0,32 %**, conforme a la regla expresa.
2. La sección de la ficha interseca los planos y los contornos de los paños.
   No muestrea un hastial ni inventa un forjado. La cota máxima suma planta y
   desfase; el sólido, el área y la figura usan la misma solución.
3. Se detectaron dos defectos en la representación de la base: las entidades
   anotadas se acumulaban al regenerar y la cota de cumbrera omitía la elevación
   del nivel y el desfase. Ambos tienen corrección y prueba de regresión.
4. La comprobación visual encontró además el nombre del faldón superpuesto a
   su pendiente. Se separan en bandas de texto, con prueba geométrica para el
   caso ortogonal y girado. La batería completa descubrió también que Deshacer
   dejaba las capas nuevas de anotaciones: ahora se crean con órdenes públicas
   dentro de la transacción y se conservan las capas preexistentes del usuario.
   No se cambia su geometría ni su identidad.
5. Medianera utiliza el papel existente de piñón, con avance cero y un atributo
   explícito. No se crea otro motor. Marcar todos los lados sin aleros rechaza
   el cierre. Los datos avanzados existentes de borde se conservan.
6. PLUVIALCUBIERTA puede ofrecer el trazado en Planos 2D; sus datos de cálculo
   siguen sujetos al perfil correspondiente. El perfil no cambia el modelo.
   La casilla de representación controla el plano; las vistas consumen las
   piezas reales conservadas. Sin red, la ficha indica la orden para generarla.
7. El cuadro de pluviales añade pendientes y posiciones reales de bajantes.
   El CSV puro rotula su cota como relativa: no afirma una elevación absoluta
   que no recibe. Se conservan las cantidades del motor existente.
8. Cada cubierta conserva su UUID y su contorno; no existe un estado global
   de «última cubierta». Se reutilizan las salidas existentes, no código LISP.

## Reservas que no deben darse por resueltas

**Patios y arranques a diferente cota.** El modo automático continúa rechazando
los casos que el motor no soporta. La edición manual existente no equivale a
haber añadido un solucionador automático. Debe completarse A002 con casos
analíticos propios antes de afirmar su cierre.

**Pluviales fuera de tabla.** El motor existente conserva su rechazo y no
inventa un diámetro máximo. Falta completar y probar un estado persistente
«pendiente de resolver» que permita conservar la cubierta sin anunciar un
cálculo hidráulico válido. Este parcial no certifica el cumplimiento del DB-HS5.

**Unidades A005.** Sigue pendiente una conversión explícita de milímetros a
metros que escale también espesores, desfases, niveles, referencias y cantidades.
Escalar solo los vértices dañaría el modelo. Debe operar sobre una copia para
exportación, con confirmación y prueba de que el dibujo original y su historial
permanecen intactos. La variante con guion debe pedir esa confirmación por texto.

**B2, B6 y B7.** El recorte de los ejes debe conservar el portador designable y
sus vínculos de pilares. Para B6/B7, el espesor debe provenir del forjado real:
con más de uno, ausente o ambiguo, no se puede adivinar una cara inferior. La
transacción debe recalcular muros, pilares y recintos en un solo Deshacer.

## Verificación y entrega

La pasada integral detectó cuatro fallos de Deshacer por las capas de cubierta
(corregidos con la prueba de capas propias y preexistentes) y cinco pruebas que
aún exigían vehículos retirados por B1. La previsualización se comprueba ahora
con el aparcabicicletas. La instantánea histórica R51 no se altera: sus cuatro
casos de vehículos exigen ahora el rechazo del tipo, sin suprimir esos casos ni
relajar la igualdad de las piezas conservadas. Los registros de esa pasada roja
se conservan aparte de la batería final y no se suman a ella.

Los registros rojo/verde, la batería completa y sus omisiones se entregan en
`evidencias/`. `RESULTADOS_VERIFICACION.json` contiene el recuento final y las
versiones exactas; no se suman ejecuciones repetidas como pruebas distintas.

El recorrido nativo usa IngeCAD 0.8.0, Qt con pantalla X11 y OpenGL válido,
perfil Planos 2D y un modelo propio: 10 × 8 m, 32 %, alero a 2,85 m y cumbrera
a 4,13 m. Incluye la figura, cambio a grados, representación, plano, DXF y CSV.
Comprueba identidad geométrica, una entrada de historial y Deshacer/Rehacer.
La captura requiere esperar a que termine la regeneración asíncrona del anfitrión.

La batería usa IngeTrazo 0.6.4.2 oficial, sin modificarlo, e IngeCAD 0.8.0,
con ARQ_PERFIL=termico. No se prueban instalaciones antiguas. Los ensayos de
la propuesta IFC no integrada requieren su copia aislada y, sin ella, se omiten
explícitamente: no se presenta esa capacidad como oficial.

Se entregan parches git am independientes por corrección, documentación,
fuentes modificadas, pruebas, evidencias y modelos sintéticos. Claude revisa e
integra; no se cambia el número de versión de la base. El fichero de reaplicación
comprueba que los parches reconstruyen exactamente el árbol propuesto y que
autor y committer usan la dirección privada autorizada.
