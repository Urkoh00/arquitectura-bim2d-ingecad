# Cotas editables al seleccionar — v1.48.88-dev

Fecha: 06-12-2026. Base: v1.48.87-dev, `eb79fb7`.

## Comportamiento

Una puerta o ventana seleccionada en muro recto muestra distancias libres y
ancho de hueco. En puertas, Hoja principal es un control nominal separado:
el hueco tiene testigos geométricos y es informativo, pues incluye el cerco.
En ventanas, Hueco se edita directamente. No se representan cuerdas como
longitudes sobre curvas. La edición de esos casos sigue disponible en sus fichas.

Libre inicio/fin sigue el eje dirigido del muro, aunque esté girado. Se mide
sobre la cara de apertura hasta el encuentro real o la jamba vecina más próxima.
Las restricciones incluyen ambas caras del muro. No se desplaza una esquina ni
se acepta un solape para hacer caber la nueva medida. El ancho se cambia
conservando la jamba inicial; una distancia desplaza el hueco completo.

El editor admite coma, punto y cm. Abre el valor completo, independiente de los
decimales de presentación. Enter acepta; Esc y pérdida de foco cancelan. El
editor consume Enter y no lo transmite al CAD. Rechazar conserva el valor y
ofrece el motivo en consola y en la ayuda del campo. No se modifica la ficha
ni la lógica de carpintería: la operación se prepara con la misma función de
la paleta y se ejecuta con la transacción arquitectónica existente.

Una selección compuesta por varios trazos de la misma carpintería no multiplica
controles. Las selecciones mixtas, armarios y muros curvos no los ofrecen.
Cambiar selección, revisión, dibujo, papel o herramienta invalida la edición.
Las capas apagadas, inutilizadas o bloqueadas no se editan por este medio.
Los recintos conservan las superficies por sus caras interiores.

## Apariencia y API

Se contrastó la presentación de medidas de IngeTrazo 0.6.4.2, commit `65e2ed8`:
texto oscuro destacado con fondo/halo claro, líneas finas y tono cálido al
escribir. Se conservan testigos y marcas arquitectónicas, botones accesibles,
títulos que distinguen hoja y hueco y separación de etiquetas coincidentes.
Es un cambio de presentación, sin modificar medidas, normas ni los anfitriones.

Los controles son hijos Qt del viewport de IngeCAD 0.8. Se usan PluginContext y
los hooks públicos; no se sustituyen métodos internos. La posición se reproyecta
al cambiar zoom/encuadre. El análisis geométrico se repite al cambiar selección,
revisión o capas, no por cada movimiento del ratón. El temporizador pertenece a
Qt y la desactivación oculta la superposición. No se crean capas ni cotas DXF.

## Instalación sin duplicados

El ZIP dev contiene únicamente las carpetas instalables `arquitectura_ingecad/`
y `arquitectura_ingetrazo/`. La segunda incluye su `arq_shared/` necesario; no
aparece otra copia `ingetrazo_ext/` al nivel superior. El identificador de registro
de IngeCAD coincide con la carpeta, como exige su cargador. Una entrada mínima
generada registra el mismo motor, sin reescribirlo ni mantener otra implementación.
La barra y las cotas resuelven ese identificador desde el paquete instalado.

Cierre los programas y retire las antiguas copias del mismo complemento antes
de copiar la nueva carpeta correspondiente. Conserve dibujos y bibliotecas.
Las preferencias de activación corresponden ahora a `arquitectura_ingecad`.
El ZIP de fuentes conserva el árbol del repositorio y las pruebas; sus rutas
`arquitectura/` e `ingetrazo_ext/` son de desarrollo, no otra copia para instalar.

## Verificación reproducible

- `test_usabilidad6_cotas_modelo.py`: lectura sin cambios, hoja/hueco, distancias
  y referencias, giros, esquina por cada cara, segunda hoja, recintos interiores,
  identidades, Un solo Deshacer/Rehacer y rechazos sin cambios.
- `test_usabilidad6_interfaz.py`: caché al hacer zoom, controles únicos, teclado,
  Escape, Enter y rechazo; cancelación al cambiar contexto o desactivar.
- `test_usabilidad6_paquete.py`: dos carpetas, ninguna ruta antigua duplicada y
  equivalencia literal de cada módulo con la fuente.
- `ventana_usabilidad6.py`: clics reales en los controles de una ventana IngeCAD,
  edición de hoja y ventana, unidades, cancelación, rechazo, zoom, otra orden,
  Deshacer/Rehacer y reapertura de otro Document desde el DXF guardado.
- `scripts/comprobar_paquete.py`: carga aislada con los cargadores de ambos
  anfitriones y comprobación SHA-256 de las copias compartidas.

La entrega adjunta resultados, capturas, sumas y comparación con la batería de
base. No se afirma ampliar todavía esta interacción a curvas, armarios o a
editar objetos desde sus alzados/perspectivas.
