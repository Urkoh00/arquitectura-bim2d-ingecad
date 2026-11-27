# R40: aceptación del perfil Planos 2D

Este arnés verifica el paquete distribuido y las órdenes que ofrece el perfil
`planos`. No autoriza una publicación ni sustituye la instalación en Windows.
No cambia la versión del plugin: Claude revisa e integra los parches sobre
las fuentes distribuidas de v1.48.35-dev.

## Ejecución

Se necesitan el intérprete de pruebas y las dependencias que ya utiliza el
anfitrión. No se añade ninguna dependencia. Las variables `INGECAD_SRC` e
`INGETRAZO_SRC` deben apuntar a las fuentes de las versiones objetivo,
0.8.0 y 0.6.3.2 respectivamente. No se prueban versiones anteriores.

En Windows, desde la raíz del repositorio:

```text
python scripts/aceptar_planos2d.py --salida resultados_r40
```

El ejecutor comprueba primero el sistema, después ejecuta la aceptación y
finalmente la batería completa. Guarda registros, XML y `resultado.json`.
La batería completa se ejecuta con `ARQ_PERFIL=termico`; cada caso de R40
fuerza `planos`. En otro sistema exige `--exploratorio`, y el resultado
conserva expresamente que no se ha comprobado Windows. Nunca declara una
autorización de publicación.

Para ejecutar solo R40:

```text
python -m pytest tests/test_r40_aceptacion_planos2d.py -q
```

No se deben ejecutar simultáneamente dos baterías sobre el mismo árbol:
`tests/conftest.py` genera la copia compartida de la extensión.

## Qué se comprueba

- **Paquete aislado.** Se copia únicamente `arquitectura/` a un directorio
  temporal y se carga con el cargador real en un proceso `python -I`.
  Solo se añade la ruta del anfitrión; se impiden imports de `tests`,
  `vendor` y `ingetrazo_ext`. Una prueba de control retira `wall_tools.py`
  y exige que la carga falle nombrándolo. Se verifica también la
  declaración literal de `PLUGIN`, su identificador y su nombre.
- **Inventario dinámico.** Se recorren menús, barras, alias y registros,
  consultando `perfiles.PUBLICADOS` y `perfiles.disponible`. Ninguna lista
  de recorridos decide qué se publica. En esta base se obtienen 90 nombres,
  79 herramientas y 11 alias. Cada nombre debe resolver a una herramienta
  instanciable o a una función registrada.
- **Cobertura funcional.** Las herramientas de dibujo y edición tienen
  respuestas sintéticas explícitas. Se reutilizan las respuestas existentes
  de R27, no sus sustitutos geométricos. Una herramienta publicada nueva,
  sin recorrido declarado, hace fallar el arnés. Las consultas y las
  herramientas de configuración tienen clasificación explícita; se
  comprueba su registro e instanciación y no se les exige dibujar.
- **Historial real.** Cada recorrido usa `Document`, `History` y las
  herramientas originales. Debe producir exactamente una marca, cambiar
  el dibujo y restaurarlo con un Deshacer; un Rehacer recupera el resultado.
  Las órdenes heredadas continuas se terminan con Esc, como en la ventana.
  Las respuestas de ficha necesarias se simulan; esto no es un ensayo
  visual de todos los controles.
- **Estado comparado.** Entidades, geometría y XDATA, capas y sus estados,
  grupos y miembros, niveles y parámetros. No se redondean coordenadas.
  Se normaliza únicamente la escritura explícita de valores DXF implícitos
  y las referencias internas regenerables. Los bloques gráficos de las
  cotas se comparan por contenido. No se pretende comparar el archivo DXF
  byte por byte ni sus contadores internos de manejadores.
- **Integridad.** Se reutilizan `architectural.collect` y `validate_wall`:
  identificadores únicos, huecos dentro de su anfitrión y alturas válidas.
  Se comprueban también huecos realojados al tramo nuevo, movimiento y
  borrado nativos con los reactores reales, arco con vano en ambas caras,
  y cubierta convexa con muro dependiente tras editar cubierta o nivel.
- **Una solución geométrica.** Los encuentros L/T/X se contrastan con
  `geom.bands`, `geom.junctions` y `geom.solids`, los motores existentes.
  Se comparan todos los contornos, se detectan contornos sobrantes o
  duplicados, se comprueban áreas analíticas de la unión, ausencia de
  solapes y volumen por caras. No se escribe ningún contrato ni fichero
  de intercambio ni se ejecutan los motores de estructura o pluviales.

Los auxiliares son `tests/aceptacion_planos2d.py` y
`tests/recorridos_planos2d.py`. El primero prepara, observa y compara; el
segundo suministra entradas. Ninguno sustituye la lógica de las órdenes.

## Defectos encontrados y corregidos

1. **Marco tras Deshacer un movimiento.** La captura del marco intentaba
   convertir todos los valores XDATA en tuplas. Los escalares provocaban
   una excepción y se descartaba el marco completo. Al deshacer, se
   restablecía un marco identidad antes de aplicar el movimiento inverso.
   Ahora se conserva cada valor, incluidos los escalares. Se comprueba
   además otro movimiento después de Deshacer.
2. **Capa de símbolos sin Deshacer.** La primera regeneración creaba
   `ARQ-CARPINTERIA` fuera del diario. Ahora su creación usa la orden
   pública de capa dentro de la regeneración. Una capa preexistente se
   conserva, incluidos sus atributos.
3. **Cuadro de superficies.** Deshacer dejaba `ARQ-CUADROS` y Rehacer
   generaba otra identidad de tabla. Se conservan las entidades para
   reenlazarlas y se registra la capa. Se comprueban creación y actualización.
4. **Límite del perfil.** Estructura y pluviales se ofrecían en Planos 2D
   por faltar sus entradas de perfil mínimo. Se filtran con el mecanismo
   existente de perfiles. No se modifica ninguno de esos motores ni el modelo.
5. **Segunda rejilla.** Incluía siempre una creación de `ARQ-EJES`, aunque
   la capa ya existiese. Su Deshacer borraba la capa de la primera rejilla.
   Ahora cada rejilla solo deshace la capa que realmente creó.

Las cinco reproducciones fallan sobre la base distribuida sin los arreglos.
Cada corrección tiene un commit separado y una prueba asociada.

## Resultados y límites de esta entrega

En Linux, con las versiones objetivo:

- Aceptación R40: **210 correctas, 0 omitidas, 0 fallos**.
- Batería completa: **2373 correctas, 3 omitidas, 0 fallos**.
- Control sobre la base sin arreglos: **5 fallos esperados**, uno por defecto.

Las omisiones existentes requieren `ARQ_BDC_PRUEBA`, `ARQ_CEC_PRUEBA` o
`ARQ_VISTAS_DXF`; no se han aportado datos privados para activarlas.
**La instalación nativa en Windows no se ha ejecutado.** El criterio de
publicación queda pendiente de ese recorrido; el informe del ejecutor
indica `EXPLORATORIO CORRECTO` y `windows: false`.

El ZIP fuente adjunto no incluye `.coveragerc`, requerido por una prueba
existente. Para esa batería se utilizó una configuración local de soporte
incluida en las evidencias, sin incorporarla al parche. Sus equivalencias
unen las copias del cargador con `arquitectura/`. No se afirma que sea el
fichero de configuración del repositorio privado, que sigue devolviendo 404.

No se ha usado ninguna biblioteca de SketchUp.
