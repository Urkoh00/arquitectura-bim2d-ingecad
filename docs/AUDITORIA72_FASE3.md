# Auditoría v1.48.72 — fase 3: amueblado por planta

Base v1.48.74-dev (`b6c2a77`). Incidencia 009 de la auditoría.
No se incluyen las fases 4 y 5 ni el resto de la fase 6.

## Comportamiento corregido

BLOQUE, en modo de amueblado por uso, selecciona el recinto por la identidad de
la planta activa. La elevación no sustituye al identificador: dos plantas a la
misma cota siguen siendo diferentes. El suelo del recinto puede tener desfase
respecto de su planta; no tiene que coincidir con la elevación nominal.
Los componentes se asocian al recinto y a su planta y toman su suelo real,
conservando las alturas de montaje de los componentes que las necesitan.

La base de una puerta se obtiene del muro anfitrión más su antepecho, porque
el registro de la puerta no contiene una base absoluta. Se usa el mismo
resolutor de planta para las capas de las puertas y para los barridos.
En muros de varias plantas, una puerta corresponde a la planta de su cota real.
Si varias plantas a esa cota no se pueden distinguir por el muro, se rechaza
la operación y se pide revisar la planta: no se elige una arbitrariamente.

Las colisiones consideran la altura física. Los pilares que atraviesan la
planta cuentan aunque su planta base sea otra. El mobiliario de una planta
coincidente distinta no bloquea el recinto. También se comprueba la huella de
cada pieza del baño, incluidos los accesorios, contra puertas y obstáculos;
no basta con comprobar las reservas de transferencia y el giro.

Se conservan los criterios geométricos anteriores: reserva conservadora del
círculo completo en el amueblado general; envolvente del sector de apertura en
el baño. Son reservas de colocación, no una certificación de accesibilidad.
No se añaden comprobaciones normativas ni dimensiones nuevas.

La propuesta no modifica el dibujo. Su aplicación crea todas las piezas en
**un único Deshacer**; Rehacer conserva sus identificadores. Si la planta no
se puede resolver, no deja piezas, capas ni cambios parciales.

Las estancias continúan midiéndose por la cara interior del muro o partición.
No se modifica el motor de superficies. Los casos sintéticos y el banco de
medidas utilizan ese perímetro interior, sin sumar espesores de muros.

## Verificación y reutilización

Se añaden 47 casos funcionales y 8 de rendimiento: cotas 0/3/6 m, desfase del
suelo, antepecho, manos y lados, plantas coincidentes, muros y pilares de varias
plantas, cambio de elevación, rechazo sin efectos parciales y Deshacer/Rehacer.
El informe de la entrega contiene el resultado completo y el contraste sobre
la base original. El recorrido visible usa IngeCAD 0.8.0, perfil Planos 2D,
la orden BLOQUE y su ficha, con cocina y baño elevados, guardado DXF y capturas.

Se reutilizan solamente tres optimizaciones revisadas de la propuesta de
Claude. Se aplican después de la corrección funcional y se contrastan con
ella, no con el comportamiento erróneo de la base. Medidas, procedencia y
límites en `docs/RENDIMIENTO_P6.md`. No se da por terminada la fase 6.
