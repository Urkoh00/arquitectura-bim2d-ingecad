# Usabilidad, mejora 3 — datos incompletos y manual

Entrega **1.48.85-dev**, 06-12-2026. Base **1.48.84-dev**,
`7a2136e33025c1967198ed368fd1af2726cac164`.

## Alcance autorizado

Validación de datos incompletos y corrección del manual. El propietario añade
manillas en L con brazo corto de 5 cm y largo de 12 cm. No se inicia el trabajo
posterior de perspectivas; se mantiene excluida la imagen fotorrealista.

## Fuente antes de interpretación

Se utiliza la lista de obligatorios de `esquemas_modelo`. La guarda no normaliza
ni escribe: rechaza ausentes, nulos, puntos mal formados y medidas no finitas,
incluidos booleanos. Los motores conservan sus validadores físicos y los campos
opcionales. La paleta muestra un aviso de lectura con campo y manejador; ficha,
doble clic, texto y Crear similar no abren otra definición con valores supuestos.
ARQVALIDAR informa de muebles incompletos y permite localizar vistas dañadas.
Una carpintería con muro incompleto conserva su vínculo: el aviso remite a
los datos de ese muro y lo distingue de un anfitrión inexistente.
No se cambia un identificador ni se registra Deshacer al leer o rechazar.

El diagnóstico no proporciona reparación automática. Una altura manual perdida
se restaura desde una copia correcta o al recrear la fuente; regenerar su dibujo
no permite deducir esa altura. La guarda no certifica medidas físicas ni normas.

## Manilla compartida

La L se mide por su eje: 0,05 y 0,12 m, con sección cuadrada de 0,012 m. Se
mantiene la orientación horizontal del modelo. Los brazos no se encogen para
caber; una hoja demasiado estrecha se rechaza. Las dos caras de una puerta
abatible se reflejan; ventanas conservan una o dos manillas interiores y las
correderas un herraje. Las alturas siguen las reglas existentes.

Dos celdas sin solape definen una sola pieza conectada; su frontera cerrada y
volumen proceden del motor geométrico. La caja envolvente solo sirve para
proyecciones y altura. La palanca no se curva al colocarla en una hoja curva:
se sitúa en una tangente. La sección de planta procede de las caras finales,
sin la línea interna de unión de las dos celdas. Los armarios trasladan también
las celdas y sus ejes. `manillas.py` viaja en las copias puras para IngeTrazo.
La carpintería sigue siendo un único elemento en el contrato.

MEMORIACARP utiliza representación 5. ARQVALIDAR avisa de un plano con 4;
Actualizar conserva identidad e inserción. Las vistas existentes utilizan su
huella de caras del contrato para advertir el cambio geométrico.

## Comprobaciones y límites

- `test_usabilidad3_datos.py`: 41 casos de obligatorios, valores nulos y formatos,
  avisos de paleta, doble clic, texto, lectura sin escritura y localización.
- `test_usabilidad3_manillas.py`: 19 casos de dimensiones, ortogonalidad,
  material real, contrato, planta, memoria y rigidez en hojas curvas.
- `tests/ventana_usabilidad3.py`: panel nativo, fuente sintética incompleta,
  doble clic y ARQVALIDAR sin modificación, detalle de manillas, edición de las
  cuatro familias, Crear similar, Deshacer/Rehacer y reapertura DXF.
- El informe de entrega recoge batería completa, omisiones, aplicación de los
  parches a la base, paquete aislado y capturas. Los modelos son sintéticos.
- IngeCAD e IngeTrazo no se modifican. Las áreas de recintos continúan siendo
  interiores a los muros y particiones. La paleta mantiene sus límites de la
  etapa 2: geometría múltiple y magnitudes derivadas en lectura.
