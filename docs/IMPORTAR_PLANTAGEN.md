# Importar una planta por contrato JSON — R45

La importación pertenece al perfil **Modelo BIM** y al perfil térmico. Es una
capacidad posterior a la 1.0: `perfiles.PUBLICADOS` permanece en `("planos",)`.
Planos 2D oculta la entrada del menú y su variante textual; al escribir la orden
explica que pertenece a una versión posterior y no importa nada.

## Uso

- `ARQIMPORTAPLANTAGEN ruta.json` importa directamente, sin selector.
- `ARQIMPORTAPLANTAGEN` abre el selector si hay ventana disponible.
- `-ARQIMPORTAPLANTAGEN` pide la ruta escrita, incluidos espacios; no abre diálogos.

Ambas vías llaman al mismo lector y a la misma transacción. El informe indica
cuántos elementos se crearon y cuáles se omitieron, con su identificador y motivo.
El dibujo debe trabajar en metros (`$INSUNITS` 0 o 6); la importación no convierte
ni desplaza lo que ya está dibujado.

## Contrato admitido

`cabecera.schema="plantagen_bim_bridge"`, `schema_version="1.0.0"`. Se codifica
contra este contrato, sin importar el programa productor ni su solver.
Las unidades admitidas son `m` y, de forma defensiva, `mm` declarados. En este
último caso todas las longitudes se convierten a metros una vez, y las áreas
informativas a metros cuadrados. Las claves duplicadas y los números no finitos
se rechazan con aviso.

Los muros conservan exactamente el eje dirigido `a=(x1,y1) → b=(x2,y2)`, espesor,
altura, cota y referencia. Los seis tipos genéricos se mapean a fachada, medianera
o partición, con nombres y material genéricos. No se crean capas constructivas
ni propiedades térmicas supuestas. El booleano `cara_exterior` se conserva como
`exterior_origen`: no identifica izquierda/derecha. La propiedad arquitectónica
`cara_exterior` permanece en `auto`, resuelta por la geometría normal del modelo.

`center_s` es la distancia al centro del hueco, medida desde `a` sobre el eje.
La API de carpintería recibe el inicio: `offset=center_s-ancho/2`.
Se comprueban ambos extremos, el anfitrión, la altura, el antepecho y los solapes.
Las puertas tienen antepecho cero; las ventanas leen `sill`, o `alfizar` en el
JSON de ejemplo, con 0,90 m de valor por defecto.

### Mano y sentido: convención confirmada por el propietario

La convención es uniforme para fachada y partición y está referida al eje
**tal como lo exporta el productor**. Su normal izquierda es `(-dy, dx)`:

| Campo del contrato | Campo de la carpintería |
| --- | --- |
| `mano="izquierda"` | `hinge=0`: bisagra en la jamba inicial, junto a `a` |
| `mano="derecha"` | `hinge=1`: bisagra en la jamba final, junto a `b` |
| `sentido_apertura="hacia_dentro"` | `side=+1`: la hoja barre hacia la normal izquierda |
| `sentido_apertura="hacia_fuera"` | `side=-1`: barre hacia el lado derecho |

El productor conoce sus recintos y entrega esos valores respecto a su eje. El
importador los aplica literalmente: no reorienta el muro ni cambia el sentido
para hacerlo coincidir con el interior geométrico del edificio. Las pruebas
incluyen ejes invertidos y una fachada aislada sin recinto.

## Recintos y separaciones

Las separaciones se crean con `particiones_virtuales.create`. Los recintos se
buscan por semilla en la misma red y las mismas bandas que utiliza `RECINTO`,
con esas separaciones y los pilares existentes. Una semilla dentro de un muro o
pilar, fuera de una estancia cerrada o repetida en el mismo recinto se omite con
aviso. No se usa el `bbox` ni el área del JSON para fabricar un contorno.

El uso y los indicadores `humedo`/`requiere_ventana` se conservan; el área declarada
se guarda como `area_origen_m2`, informativa. La superficie y `NetVolume` proceden
de la geometría calculada. Se aplica el modo de altura libre automática, con la
altura declarada como respaldo y los límites superiores que ya tenga el modelo.

Los niveles se fusionan con el catálogo existente, manteniendo el activo. Las
cotas del contrato son las bases reales. Si un nivel ya existe a otra elevación,
se conserva su elevación y se informa del desfase de los elementos importados.
Los niveles no se purgan al reimportar, para conservar posibles referencias.

## Identidad, sustitución y Deshacer

Cada fuente conserva un id técnico estable `PG-<id del contrato>` y XDATA ARQ
con `origen="plantagen"` y `variante`. Los identificadores repetidos se omiten;
un identificador técnico que ya pertenezca a un elemento manual no se sobrescribe.
Los metadatos persisten al guardar y abrir DXF.

La segunda importación sustituye **todas las entidades de esa procedencia**,
independientemente de su variante. Se conservan los elementos manuales. Si el
reemplazo dejara una carpintería manual sin anfitrión o sin cabida en el muro,
se rechaza antes de modificar el documento. Un JSON inválido o sin objetos
creables conserva la importación anterior.

Catálogo, retirada, creación y regeneración forman un único paso del historial.
Deshacer recupera la importación previa y Rehacer las mismas identidades. Un
fallo inesperado durante una fábrica revierte también las entidades no devueltas,
mediante las transacciones arquitectónicas existentes.

## Verificación y reservas

`tests/datos/r45/minimo_sintetico.json` es un caso propio y válido: cinco muros,
cinco huecos, tres recintos (pasillo, cocina y salón) y una separación virtual
entre cocina y salón. Tiene superficies y volúmenes analíticos de contraste.
`ejemplo_defensivo.json` es la salida real 1.7 aportada con el encargo: se prueban
sus ocho anfitriones inexistentes y los demás registros inválidos.

La cadena sintética usa `UNIONESARQ → EXPORTARBIM → lector oficial → IGZ → IFC`.
El script `scripts/verificar_importacion_r45.py` verifica las clases, las
cantidades geométricas y EXPRESS. En IngeTrazo 0.6.3.3 los vanos están tallados en
la geometría de los muros y las carpinterías se exportan; el escritor todavía no
crea `IfcOpeningElement`, `IfcRelVoidsElement` ni `IfcRelFillsElement`. El informe
registra esos contadores: el humo geométrico no acredita esas relaciones.
No se modifica el escritor del anfitrión en R45.

La prueba del JSON limpio del productor está preparada y se omite mientras no
se suministre mediante `ARQ_PLANTAGEN_V18=/ruta/al/contrato.json`. Esta puerta
lee el mismo esquema y no exige un número de versión del programa generador.
El caso sintético verde no sustituye la comprobación del fichero externo real.
