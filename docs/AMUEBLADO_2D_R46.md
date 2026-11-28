# Biblioteca paramétrica de amueblado 2D

Propuesta R46 sobre v1.48.43-dev, para revisión de Claude. Solo Fase 1:
inserción manual de símbolos paramétricos en Planos 2D. La colocación automática
por recinto y la representación 3D quedan para fases posteriores.

## Uso

`BLOQUE` abre el catálogo si hay ventana. Seleccione una pieza, ancho y fondo
totales, giro antihorario en grados y cota en metros. La vista previa representa
los mismos trazos que se insertan. Acepte y designe el punto base con las
referencias a objetos y el rastreo normales de IngeCAD.

Un **aspa roja** señala el punto de inserción en la imagen de elección. Mantiene
un tamaño visible al redimensionar la ficha; es una ayuda de la imagen y no se
guarda como un trazo del bloque en el plano.

El punto base es la **esquina inferior izquierda de la huella local**. Ancho = X
local y fondo = Y local antes de girar. Un giro positivo es antihorario. La
esquina designada permanece fija. La cota inicial es la del nivel activo.

`-BLOQUE` presenta la misma biblioteca y nunca abre cuadros. Permite elegir por
número, identificador o nombre; después, colocar o cambiar parámetros:

```text
-BLOQUE
tipo encimera_l
ancho 3.2
fondo 2.1
giro 30
cota 0
4,5
```

También se pueden introducir `Tipo`, `Ancho`, `Fondo`, `Giro` o `Cota` y responder
a la pregunta siguiente. Las medidas escritas admiten m, cm, mm y coma decimal.
`Ficha` vuelve al catálogo visual en la orden normal y muestra las opciones de
texto en la variante con guion. `Fin` o Escape cancelan sin insertar. Un clic
antes de elegir el tipo no dibuja nada.

La inserción entera ocupa **un solo Deshacer**: capa, definición y referencia.
Las piezas son bloques CAD nativos; se seleccionan completas, sin agrupar sus
líneas manualmente. Mover, girar, escalar, reflejar, copiar, matriz y borrar usan
las órdenes nativas. El reactor y el marco ya existentes reconcilian los datos
en el mismo paso de Deshacer. El original conserva su identidad; cada copia
recibe la suya y la conserva al rehacer.

## Catálogo inicial

| Familia | Piezas |
| --- | --- |
| Dormitorio | Cama individual, cama doble, mesita, armario exento |
| Salón-comedor | Sofá de dos o tres plazas, sillón, silla, mesa de centro, mesa de comedor con sillas, mueble de TV |
| Cocina | Encimera recta, encimera en L, fregadero, placa, horno, frigorífico, lavavajillas |
| Baño/aseo | Inodoro, lavabo, bidé, ducha, bañera |
| Garaje/otros | Coche, escritorio, estantería, electrodoméstico genérico |

Son **27 tipos**. Las medidas iniciales se declaran en `muebles_catalogo.CATALOGO`.
Los símbolos son genéricos y propios: no se incorpora código de otro programa,
bibliotecas de fabricantes ni dependencias nuevas.

El dibujo se mantiene ligero: polilíneas sencillas, sin splines ni sombreados.
Los pocos detalles ovalados usan 16 vértices; los tipos de tamaño inicial tienen
como máximo 80 vértices cada uno y el conjunto de 27 se limita a 1000, comprobado
por prueba. Las inserciones con el mismo dibujo comparten una definición de
bloque, aunque tengan distinto punto, giro, nivel o identidad. Cien piezas
iguales no crean cien copias de sus trazos.

En la mesa, ancho y fondo incluyen **las sillas**, para no declarar una huella
menor que el dibujo. Se calcula el número inicial según el largo. Una encimera
recta calcula su despiece por módulos de referencia de 60 cm. `ESCALA` conserva
el número de componentes de una pieza ya insertada, igual que sobre cualquier
bloque CAD; no añade sillas ni módulos. Estas cantidades quedan en sus parámetros
para poder reconstruir el dibujo exacto después de escalar. Elegir dimensiones
en una inserción nueva sí calcula de nuevo las cantidades.

La encimera en L ocupa un contorno de seis vértices, con alas proporcionales al
ancho/fondo. La edición independiente del espesor de las dos alas no entra en
esta primera biblioteca. El armario de esta orden es **exento**; para un frente
empotrado, adosado o en partición, use `ARMARIOBIM`, sin alterar su comportamiento.

## Datos y persistencia

La entidad `INSERT` guarda XDATA ARQ por las funciones comunes `metadata` y
`_xdata`. Sus trazos son polilíneas de un bloque nativo, sobre capa 0 y color de
bloque. Así heredan el estado y la presentación de `ARQ-MOBILIARIO` o de su capa
de nivel. No son piezas BIM independientes ni rectángulos con una etiqueta.
El nombre de la definición compartida procede de SHA-256 de sus trazos exactos,
sin redondear. Es un recurso gráfico reutilizable; la identidad de cada pieza
continúa siendo su UUID independiente.

Se guardan `kind=furniture`, esquema, UUID, tipo, nombre genérico, ancho, fondo,
alto reservado, giro, posición, cota, nivel, desplazamiento respecto al nivel,
clase IFC y marca de pieza húmeda. La familia Cocina y los sanitarios llevan
esta marca; no equivale a un cálculo de consumos o conexión a instalaciones.
Las mesas guardan `chairs` y las encimeras rectas `modules` al fijar su despiece.
La reflexión se conserva en `mirrored` y las copias citan `copied_from`.

El anfitrión `space_id` es opcional: se asigna solo si un único recinto a la misma
cota contiene la huella completa. Para la L se usa su contorno; para las demás
piezas se exige la caja total conservadora. No basta que el tanque del inodoro
o el tablero de la mesa queden dentro. Se vuelve a consultar al mover o copiar
la pieza. No se convierte en un sistema de vistas o vínculos asociativos.

El catálogo de niveles conserva la referencia y desplaza la cota de la pieza
con el resto de objetos al cambiar la elevación. Las capas y estados nativos
protegen los niveles apagados, inutilizados o bloqueados. No hay un segundo
sistema de visibilidad o bloqueo del mobiliario.

La definición del bloque y los datos sobreviven a guardar y recargar DXF. DWG
depende de la vía de guardado del anfitrión; no se introduce un conversor propio.

## Alcance futuro

La clase se reserva por tipo: `IfcFurniture`, `IfcSanitaryTerminal`,
`IfcSystemFurnitureElement` e `IfcElectricAppliance`. El coche se clasifica como
`IfcBuildingElementProxy`, sin presentarlo como equipo de transporte del edificio.
Estas clases son **metadatos de preparación**, no una exportación implementada.

En esta fase el mobiliario no se incluye en los sólidos, el contrato `.arqbim`,
las secciones/alzados BIM ni el IFC. No se inventa un volumen con una extrusión
provisional. La futura representación partirá de esta definición, su huella y
sus componentes; habrá que estudiar su despiece tridimensional y las clases
admitidas por el exportador antes de ofrecerla.

El autoamueblado es la Fase 2 opcional del encargo, sin implementar: necesitará
comprobar geometría útil, obstáculos y barridos de puertas antes de proponer y
colocar piezas. La inserción manual no promete comprobar esas colisiones.

## Verificación

`test_r46_catalogo`, `test_r46_modelo`, `test_r46_edicion`, `test_r46_orden` y
`test_r46_recintos` verifican símbolos, dimensiones, capas, identidad, DXF,
reversión ante fallos parciales, edición/copia nativas, niveles, anfitriones y
paridad de la ficha con la variante textual. Se conservan las pruebas previas de
Planos 2D; ahora BLOQUE crea un único INSERT y su definición, no cinco entidades
sueltas. Los fallos en el tercer trazo se inyectan dentro de esa definición.

`tests/ventana_amueblado_r46.py /ruta/evidencias` recorre la línea de órdenes y
la ficha reales de IngeCAD, comprueba edición y Deshacer/Rehacer, guarda un
muestrario sintético DXF y capturas. Necesita un display con OpenGL, por ejemplo
`QT_QPA_PLATFORM=xcb`; un viewport vacío en `offscreen` no acredita el dibujo.
