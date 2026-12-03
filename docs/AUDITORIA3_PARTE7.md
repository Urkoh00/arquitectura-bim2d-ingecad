# Auditoría 3 — Parte 7: esquema y separación del registro

Base: v1.48.70-dev, `0fcccfd82fe091118aace06a5ca0792f1048639b`.
Las partes 1–6 se conservan. Se trabaja sobre las fuentes, con IngeCAD 0.8.0 e
IngeTrazo 0.6.4.2, sin modificar esos anfitriones.

## Una declaración, sin otra representación del edificio

`esquemas_modelo` es puro: no importa IngeCAD ni IngeTrazo. Declara campos
obligatorios y opcionales para muro, pilar, carpintería, recinto, forjado,
cubierta, vista y mueble. Las dataclasses y el registro son inmutables. La variante de armario incluye
su frente interno `_cabinet_front`: este descriptor mantiene el maletero sin
reactivar `cabinet`, que volvería a generar el cuerpo de forma recursiva.
Los campos de variantes activas tienen reglas declarativas: defensa, armario y
altura fija, entre niveles o hasta cubierta. `limpiar` devuelve una copia
profunda, conserva los campos adicionales y no modifica identidades ni plantas.
La ausencia de un `kind` conocido no autoriza a eliminar extensiones.

Los campos obligatorios sirven para auditar las fuentes reales; no se introduce
un validador geométrico paralelo ni una migración. Cada motor sigue validando
su geometría y sus restricciones. `architectural_v10`, `columns`,
`linea_fichas` y `openings` reutilizan la limpieza al editar/normalizar.
Un registro de altura fija mantiene su vínculo de planta: se retiran solo las
referencias superiores y los desfases exclusivos de la restricción anterior.
La creación por texto vincula después el muro a la planta activa, como antes.

Las longitudes, puntos, áreas y volúmenes se declaran aquí una sola vez.
`unidades_exportacion` y `magnitudes_modelo` importan esos mismos conjuntos;
las unidades propias de carpintería se obtienen del esquema. Se mantienen los
tratamientos de pluviales SI y del multiplicador de sección de catálogo.
Las pruebas usan también el modelo completo de la Parte 3, con los ocho tipos,
para comprobar campos obligatorios y conversión mm→m→mm sin mutar el origen.

`propiedades_clonado_muro` es la selección constructiva común para PARTEMURO,
BORRATRAMO y DIVIDEMURO. No copia identidad, puntos ni curvatura: cada operación
calcula su geometría. DIVIDEMURO crea particiones nuevas, no recorta el muro de
referencia; por eso comparte las propiedades y no el algoritmo de corte.
Las capas se copian profundamente y el orden de los argumentos es estable.

## Registro y herramientas

`__init__` conserva el literal de versión, PluginSpec, menú, barras y reactores.
`legacy_tools` contiene las clases heredadas; `legacy_support` reúne sus capas
y utilidades geométricas/deshacibles. Los alias del paquete apuntan a las mismas
clases y funciones, sin generar adaptadores o duplicar las herramientas.
La versión de AYUDAARQ se consulta al ejecutar la orden, evitando un ciclo al
importar. Se conservan los nombres de API existentes para sus consumidores.

`wall_operaciones` reúne lectura, selección, geometría, desplazamiento de huecos
y aplicación transaccional de muros. `wall_tools` conserva los gestos y reexporta
los ayudantes existentes. No se altera el agrupamiento de Deshacer/Rehacer.
El código trasladado se formatea con una instrucción por línea; no se hace una
reescritura funcional de todas las herramientas históricas.

## Errores visibles

Se acotan las capturas de datos en `arq_properties`, `superficies` y
`conversion_plan`. Un RuntimeError de programación ya no se transforma en un
resultado parcial. En `grids.endpoints`, donde no había una captura silenciosa,
se añade diagnóstico y se relanza el mismo error: no se inventa una recuperación.

`incidencias_ejecucion` conserva hasta 64 avisos de sesión: operación, tipo,
mensaje, handle o identificador y último punto de la traza. No conserva la
excepción ni referencias fuertes al dibujo. ARQDIAG los presenta también por
texto y permite copiar el informe. Los avisos de entidades se filtran por dibujo;
los cálculos sin entidad se identifican como avisos de sesión. El diario no se
guarda en DXF/DWG ni transforma el modelo según el perfil.

## Paridad y CI

La instantánea de v1.48.70 congela 115 órdenes y sus 115 entradas de ayuda,
así como los tres perfiles. Incluye la edición de cubierta y la resolución de
cada tipo derivado de `cubiertas_cad.DERIVADOS` a su cubierta propietaria.
Se comprueban tres ciclos de edición/Deshacer/Rehacer de muro y pilar, junto a
las regresiones acumuladas de unidades, partición y mobiliario de las partes
anteriores, que siguen entrando en la batería completa de CI.

También se corrige un fallo de la orden de empaquetado de CI: `dist/*.zip`
seleccionaba instalable y fuentes para un argumento que solo admite un paquete.
La orden ahora selecciona exclusivamente `Arquitectura_Ingecad_v*.zip`.
Su prueba crea ambos ZIP y verifica los argumentos resultantes.

Las pruebas nuevas incluyen regresiones y comprobaciones de paridad: el informe
de entrega distingue las que fallan sobre la base de las que ya pasaban.
Se verifica la batería completa antes de subir versión, después el paquete
construido desde un archivo Git limpio y la ventana nativa de Planos 2D.

Siguen pendientes el recorrido completo hasta PDF y el recálculo de recintos al
mover ayudas de partición virtual en IngeTrazo. Esta parte no los implementa.
