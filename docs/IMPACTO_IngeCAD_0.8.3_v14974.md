# Impacto de IngeCAD 0.8.3 en ARQBIM-CTEX v1.49.74-dev

Base: `48b9a97`. Anfitrión: etiqueta `v0.8.3`, commit
`383536be9f1b76920c63a2e69fb69c52da5f1dd9`. IngeTrazo: `v0.6.6`.
Se revisan los 56 commits, incluidos dos de integración, y su CHANGELOG.
La revisión de un cambio ajeno al flujo ARQBIM no equivale a ensayar esa función.

## Identificación de las comprobaciones

- **P1**: `tests/test_v14974_persistencia.py`: dos ejemplos reproducibles y seis plantas,
  DXF/DWG por los lectores/escritores del anfitrión, XDATA fragmentado, desborde XRECORD,
  ARQPARCELA, ARQMARCO, niveles y parámetros; sin avisos de pérdida; misma huella BIM.
- **P2**: `tests/test_v14974_apertura.py` y `ventana_v14974_apertura.py`: MainWindow real,
  preparación anticipada y apertura en segundo plano, carga del plugin, adaptador,
  MOVE de muro conservando identidad, un Deshacer y Rehacer.
- **P3**: `tests/test_v14974_seleccion_y_dibujo.py`: selección de INSERT, snap oculto/inutilizado
  y tras renombrar, orden de dibujo, muro/carpintería/forjado tras editar y deshacer.
- **P4**: `tests/test_v14973_opciones.py`: mismo censo real de botones y palabras completas,
  incluidas rutas tras designar y avisos guiados. No se aumenta el timeout para ocultar fallos.

Todos los ensayos del plugin se parametrizan por proceso con `INGECAD_NATIVE=0/1`.
Una prueba comprueba la versión, la ruta de core.document y que `native.library()` realmente
se haya cargado en el modo 1 y no en el 0. No se ensaya IngeCAD anterior.

## Cambio por cambio

| Commit | Cambio del anfitrión | Impacto y contraste |
|---|---|---|
| [`8fe927e`](https://github.com/ingelibre/ingecad/commit/8fe927e28b6b30ee700d2a99b8da9843b22d1ee3) | Object snap: leave out objects on layers that are off or frozen | Referencia a objetos: excluye capas apagadas/inutilizadas. P3 y pruebas originales de snap. |
| [`3dc1514`](https://github.com/ingelibre/ingecad/commit/3dc1514684499f44a35e3dba9b59a8baf5ba8894) | fix: the Flatpak follows the desktop's font smoothing | Suavizado de fuentes Flatpak. Revisión del lanzador; Flatpak no ejecutado. |
| [`6790ecc`](https://github.com/ingelibre/ingecad/commit/6790ecc7b2cd004840b9d9522edf58c66987aa33) | add Traditional Chinese (zh-TW) translation for 0.8.2.1 | Traducción tradicional: metadatos/interfaz. Revisión de recursos; idioma no ensayado. |
| [`c4c5961`](https://github.com/ingelibre/ingecad/commit/c4c59613f16cd0bf9929bbbb5308434c6795ad9f) | core : add Traditional Chinese (zh-TW) translation for 0.8.2.1 | Traducción del núcleo. Revisión de recursos; idioma no ensayado. |
| [`2c9fc25`](https://github.com/ingelibre/ingecad/commit/2c9fc253f7523b4220a74cb5cf47d93d9a2674b0) | carreteras/i18n：add Traditional Chinese (zh-TW) translation for 0.8.2.1 | Traducción carreteras. Ajeno al plugin; revisión de rutas. |
| [`c25ca89`](https://github.com/ingelibre/ingecad/commit/c25ca89b6ea8243abc7266fcc4180a08eeda760c) | terreno/i18n : add Traditional Chinese (zh-TW) translation for 0.8.2.1 | Traducción terreno. Ajeno al plugin; revisión de rutas. |
| [`77b10d6`](https://github.com/ingelibre/ingecad/commit/77b10d653df29a6f83a8235d207bbe4748f946fe) | i18n: add Traditional Chinese (zh-TW) translation for 0.8.2.1 | Recurso de traducción añadido en ruta incorrecta, retirado por d99b637. Sin importación del plugin. |
| [`3ae8489`](https://github.com/ingelibre/ingecad/commit/3ae84890a475deb65c0d81d8f6c33acd6ba00738) | topografia/i18n : add Traditional Chinese (zh-TW) translation for 0.8.2.1 | Traducción topografía. Ajeno al plugin; revisión de rutas. |
| [`d99b637`](https://github.com/ingelibre/ingecad/commit/d99b637a531dfd38ed377efc46325c3514f16be4) | Delete plugins/zh-TW/ui.json | Retira recurso de ruta incorrecta. Sin efecto sobre ARQBIM. |
| [`9dae5c1`](https://github.com/ingelibre/ingecad/commit/9dae5c1d3d016f4eeff1a0693eb564e779d6cf89) | Update ui.json | Ajuste de traducción; no ensayado en chino. |
| [`1ebc231`](https://github.com/ingelibre/ingecad/commit/1ebc2319b6e3996cc373f28fe49fccb5d97a08bd) | Update ui.json | Ajuste de traducción; no ensayado en chino. |
| [`b52bb08`](https://github.com/ingelibre/ingecad/commit/b52bb089719a8b14b9846f1f99164ba4eb38e557) | Merge pull request #183 from csg99999/main | Integración de traducciones #183. Sin cambio propio adicional. |
| [`fbd1cc2`](https://github.com/ingelibre/ingecad/commit/fbd1cc20648d7f2eb7bce296ed62d5fc78cf1561) | i18n: Traditional Chinese answers every prompt | Opciones traducidas. Revisión de recursos; P4 se realiza en español, no acredita chino. |
| [`06a08c6`](https://github.com/ingelibre/ingecad/commit/06a08c618171b050c926f3eb2444b7bccb209b13) | LAYWALK: look at a drawing layer by layer | LAYWALK modifica temporalmente estados de capas. P3 y test_layerwalk del anfitrión; restaura estados/Deshacer. |
| [`d690ac8`](https://github.com/ingelibre/ingecad/commit/d690ac88797ddee658e5fbf17f08d47710c995e4) | perf: the Flatpak carries its Python files compiled | Python precompilado Flatpak. Revisión del manifiesto; distribución no ejecutada. |
| [`24cf535`](https://github.com/ingelibre/ingecad/commit/24cf5355b71846998a4b1761de4dbf3b3e024117) | perf: the Flatpak brings its own optimised Python | Python optimizado propio Flatpak. Revisión de manifiesto/lanzador; distribución no ejecutada. |
| [`c6971ce`](https://github.com/ingelibre/ingecad/commit/c6971ce695c6f51cf5b801cd1b02e71a70884747) | perf: repair a converted DWG's handles in one pass | Reparación de handles de DWG en una pasada. P1 compara identidades BIM y referencias, no el handle del contenedor. |
| [`f9ed6d2`](https://github.com/ingelibre/ingecad/commit/f9ed6d2f520169af7d1ace22e776f4f0579789d8) | perf: convert a double-clicked DWG while the window is built | Conversión adelantada al abrir DWG por doble clic. P2 usa ahead.start y open_path reales. |
| [`4a3c5ef`](https://github.com/ingelibre/ingecad/commit/4a3c5ef9e01408edb96ff2e7cc200385639f73e5) | perf: read a DXF's tags with a small Rust library | Lector Rust opcional de etiquetas. P1 en ambos motores; ABI 5 cargada y guardia que detecta fallback silencioso. |
| [`d4a7163`](https://github.com/ingelibre/ingecad/commit/d4a7163d94ffc089ee2d2295e67094669731b26a) | perf: hatch patterns in Rust, and a block's lines without copying them | Patrones HATCH nativos y líneas de bloques sin copia. P3 y pruebas originales de sombreado/nativo. |
| [`cc2d729`](https://github.com/ingelibre/ingecad/commit/cc2d729e1c1f755414b7a3749a6903a149df10be) | perf: plain entities come finished from the Rust reader | Entidades comunes terminadas en lector Rust. P1 y test_native del anfitrión, activado/desactivado. |
| [`0f9d75c`](https://github.com/ingelibre/ingecad/commit/0f9d75c0b829bbf50138f00dada53c79ceb3c02d) | perf: draw a double-clicked file in a second process while we start | Preparación del dibujo en segundo proceso. P2, reactores y adaptador tras apertura. |
| [`40fa602`](https://github.com/ingelibre/ingecad/commit/40fa6022310e7f0346520d2291783eae1a7b1d56) | perf: show edits of thousands of objects at once | Actualizaciones masivas tras editar. P3 y P2 ejercitan MOVE, Undo/Redo reales; no se atribuye una aceleración medida. |
| [`7e0972c`](https://github.com/ingelibre/ingecad/commit/7e0972c369f4b7805967454d806966a22e6eace4) | perf: save a big drawing in less than half the time | Escritor por lotes/varios procesos. P1 incluye seis plantas y desborde XRECORD, JSON y huella exactos. |
| [`38faacc`](https://github.com/ingelibre/ingecad/commit/38faacce153e248d54b63fcf66eb1ac58a0d7e4d) | feat: go on drawing while the DWG is being made | Guardado DWG responsivo. P1 comprueba fichero terminado; la interacción simultánea durante Ctrl+S no se mide. |
| [`9ce539b`](https://github.com/ingelibre/ingecad/commit/9ce539bf35b4d511865255e28518cedebef71c7f) | perf: read embedded pictures a line at a time | Lectura progresiva de imágenes incrustadas y convertidor. Revisión del código; plugin no genera imágenes OLE. |
| [`2637770`](https://github.com/ingelibre/ingecad/commit/2637770f8404a928200dbeac7b6a7cb06d3dfc1b) | perf: show an opened drawing before what can wait | Aplaza tareas tras abrir. P2 espera a la apertura real y verifica primera orden, edición e historial. |
| [`116443c`](https://github.com/ingelibre/ingecad/commit/116443cfe7188e7df3fbc99ae151ee8a503dd7c6) | feat: show the pictures and tables embedded in a drawing | OLE: representar, seleccionar, transformar y guardar. Revisión: ARQBIM no genera OLE; P3 conserva escena de sus entidades. |
| [`aeeafac`](https://github.com/ingelibre/ingecad/commit/aeeafac1f226ccc9eab1663f1eff7b38bf8d49a4) | fix: keep an edited object's place in the draw order at once | Mantiene posición de entidad editada en orden de dibujo. P3 coteja grupos del backend tras MOVE/Undo. |
| [`83b1f0b`](https://github.com/ingelibre/ingecad/commit/83b1f0ba877cf603871bf0913b14a3b344d00c86) | perf: write the common entities of a DXF in the native library | Escritura nativa de entidades comunes. P1 con motor compilado y sin cargarlo. |
| [`178392d`](https://github.com/ingelibre/ingecad/commit/178392d9b77f248a02c29d9704d94afba448cd3c) | perf: tessellate and pack with the native library | Teselado y empaquetado nativos. P3 verifica primitivas reales; pruebas originales native_scene/hatch. |
| [`e8b900c`](https://github.com/ingelibre/ingecad/commit/e8b900ca81f15fc572b93fbaa263cfbf3f9fb4e4) | perf: measure a block once for the selection index | Caja de bloque compartida para selección. P3 compara GeometryIndex con ezdxf.bbox antes/después de MOVE y Undo. |
| [`c801042`](https://github.com/ingelibre/ingecad/commit/c801042b6b3da9cca6a04aa5f5d6df98d1027a57) | fix: DWG files we save open in the classic CAD without recovery | DWG R2000: restricciones/colores, estilos y PDF. P1 confirma registros y ausencia de avisos; no se ensaya otro CAD comercial. |
| [`604e6fb`](https://github.com/ingelibre/ingecad/commit/604e6fb2c565247522ed4ec48466eefd58352b0d) | fix: multileaders survive being saved as DWG | Multidirectrices DWG conservadas. P1 usa convertidor oficial actualizado; ARQBIM no depende de parámetros MLEADER. |
| [`878595f`](https://github.com/ingelibre/ingecad/commit/878595fbb7db13b4fdb905d0656106e87ec1d9e2) | fix: shape files, vertical styles and fields survive being saved as DWG | Formas/estilos verticales/campos en DWG. Revisión; no se usa el contenido de esos objetos como dato BIM. |
| [`8b43a03`](https://github.com/ingelibre/ingecad/commit/8b43a03e524f0d0af6b332f3ef80284ae6126ffd) | fix: the data records of a drawing are saved whole in a DWG | Registros de extensión completos. P1 fuerza XRECORD overflow y catálogos raíz en DXF/DWG. |
| [`085e8ab`](https://github.com/ingelibre/ingecad/commit/085e8abacd6cf2376d8baf6be098060234ce44ee) | fix: dynamic blocks are saved whole in a DWG | Bloques dinámicos conservados. Revisión; bloques ARQBIM no son dinámicos. P1/P3 cubren sus INSERT y metadatos. |
| [`2fe9831`](https://github.com/ingelibre/ingecad/commit/2fe98315faf72b2544237f3200f5668ded616a35) | feat: ask before a save that would lose 3D solids | Aviso antes de perder sólidos ACIS. P1 asserts solids_lost_in == 0; ARQBIM no crea Body ACIS. |
| [`5a2ebb2`](https://github.com/ingelibre/ingecad/commit/5a2ebb2e91ea013924a775f26e374eb2636e5556) | fix: DWG files with scale actions open, and table styles keep their values | Acciones de escala y estilos de tabla. Revisión; P1 valida nuestro propio modelo, sin atribuir compatibilidad de bloques ajenos. |
| [`680255c`](https://github.com/ingelibre/ingecad/commit/680255c05079cc76155867a93f79dfb457125a37) | feat: ask before a save that would flatten civil design objects | Aviso antes de aplanar civil. P1 asserts civil_objects_lost_in == 0 para las entidades de ARQBIM. |
| [`60e5ff7`](https://github.com/ingelibre/ingecad/commit/60e5ff7facf2dc984b4e48bdfb2daa497a5c61c2) | perf: draw a sheet without working out what its viewports do not show | Recorte a viewports antes de calcular geometría. Revisión de backend; P3 usa escena de modelo. No se mide velocidad en láminas. |
| [`786a493`](https://github.com/ingelibre/ingecad/commit/786a493c57866def3672db713bc517e2cceda7f1) | perf: write a DXF in large blocks, not a group at a time | Salida del convertidor por bloques. P1 con ejecutables oficiales 0.8.3 y SHA verificado. |
| [`22d9a8e`](https://github.com/ingelibre/ingecad/commit/22d9a8ee1dfb554845a10abbbbd710420aed3520) | feat: INGECAD_TIMES records where starting and opening spend their time | INGECAD_TIMES diagnóstico. Revisión; desactivado por defecto y sin dependencia del plugin. |
| [`2240273`](https://github.com/ingelibre/ingecad/commit/2240273f28e5b8f75aceb90ea0bb16b82d163a58) | fix: the timing record no longer brings the program down on Windows | Corrige diagnóstico de tiempos en Windows. Revisión; la plataforma pasa la matriz del plugin, sin activar ese diagnóstico opcional. |
| [`1f7dc38`](https://github.com/ingelibre/ingecad/commit/1f7dc38ba4ef7fbb57347d91b43115cb5789ce12) | perf: loose lines and polylines are measured without ezdxf too | Caja de líneas/polilíneas sin ezdxf. P3 comprueba límites y contornos del modelo real. |
| [`c5ab0f3`](https://github.com/ingelibre/ingecad/commit/c5ab0f31eeeb14260087970a735bfb3c0363d3ad) | perf: on Windows, prepare the double-clicked drawing while the program starts | Preparación anticipada Windows. P2 contempla spawn y ruta main.py; pasa en Windows con ambos modos nativos en Actions 52611283399. |
| [`5908f89`](https://github.com/ingelibre/ingecad/commit/5908f89abe7e6977d0f2986419d65bf68af6c214) | feat: INGECAD_TIMES_PROFILE tells which functions the start is spent in | Perfil de arranque opcional. Revisión, sin alterar configuración del usuario. |
| [`7f1ca20`](https://github.com/ingelibre/ingecad/commit/7f1ca20393eb566d9284c65d09518db49c721ebb) | perf: a shorter start | Inicio más breve: iconos/red/GL diferidos. Revisión; P2 carga plugin y ejecuta orden en MainWindow. |
| [`dea6269`](https://github.com/ingelibre/ingecad/commit/dea6269a6f3577278adf7b44d0eef488be61854e) | fix: icons with letters are measured where they are drawn | Medición de iconos con letras. Revisión; recursos propios sin cambios; no se afirma inspección visual de todos los iconos. |
| [`3c92c1c`](https://github.com/ingelibre/ingecad/commit/3c92c1c4783d22b5ff01af073633dac0d6eb5736) | fix: the program ends when closed while a drawing opens; a shorter start | Cierre durante apertura y carga diferida. Revisión de guardias de cierre; P2 espera trabajadores al cerrar. |
| [`e76fbdb`](https://github.com/ingelibre/ingecad/commit/e76fbdbbcce6d243620f82f53ee050aa16041717) | perf: the recent drawings' pictures are made by another process | Miniaturas en otro proceso. Revisión; no interviene en metadatos BIM ni exportación. |
| [`ed6eb3e`](https://github.com/ingelibre/ingecad/commit/ed6eb3ef5fd7ad01ae933d00030d9b723a01faa3) | Merge pull request #181 from Urkoh00: object snap leaves out hidden layers | Integración #181. P3 comprueba la aportación integrada, sin reenviarla. |
| [`ff43dae`](https://github.com/ingelibre/ingecad/commit/ff43dae8d0cf35e32aecd5ec52d108e7e4f557ac) | fix: hidden layers inside blocks and references, and renamed ones, do not snap | Snap en capas internas de bloques/referencias y renombradas. P3 prueba renombre; pruebas originales cubren internos/referencias. |
| [`6320fee`](https://github.com/ingelibre/ingecad/commit/6320fee76903568b26418b5b9b3d2821e1aeab1a) | tools: the release bench answers what a save cannot keep | Banco de entrega responde avisos de pérdida. Herramienta del anfitrión; revisión, no invocada por el plugin. |
| [`a38427e`](https://github.com/ingelibre/ingecad/commit/a38427eeb493946be1396aded21bfae64465eed4) | fix: the pictures of the recent drawings are the right way up | Orientación de miniaturas recientes. Revisión; no modifica geometría del dibujo. |
| [`383536b`](https://github.com/ingelibre/ingecad/commit/383536be9f1b76920c63a2e69fb69c52da5f1dd9) | release: IngeCAD 0.8.3 | Publicación 0.8.3. Guardias de versión y procedencia reales; pin de CI/documentación. |

## Límites de esta revisión

Las pruebas Qt usan widgets y MainWindow reales con plataforma `offscreen`; comprueban
interacción y escena calculada, no la calidad visual de píxeles de una tarjeta gráfica.
El conjunto de datos es sintético y reproducible, sin planos privados. No se ensayan
Flatpak, chino tradicional, OLE de terceros ni apertura en otro CAD. Windows y Linux
pasan la matriz del plugin con ambos modos nativos en Actions 52611283399; las cifras
y omisiones de contrastes externos están en el informe de aceptación.

El convertidor DWG procede del paquete oficial 0.8.3; el script de provisión verifica
SHA-256 y extrae solo los ejecutables requeridos. No viaja ningún binario de terceros
en el repositorio ni en el instalable del plugin.
