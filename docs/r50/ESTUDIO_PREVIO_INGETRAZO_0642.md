# Impacto de IngeTrazo 0.6.4.2 en Arquitectura v1.48.47-dev

30-11-2026. Revisión de código y ensayos dirigidos. No se modifica el plugin ni los anfitriones.

## Dictamen

**No he encontrado una ruptura funcional de la cadena de Arquitectura v1.48.47-dev al usar IngeTrazo 0.6.4.2 en los casos ensayados.** La actualización puede adoptarse como objetivo de trabajo, conservando el carácter experimental del IFC. Sí hay que actualizar la CI y una comprobación de versión de sus pruebas: esta última falla con la publicación nueva antes de llegar a exportar.

La novedad específica de 0.6.4.2 es recuperar carpetas y opacidad de etiquetas al importar `.skp`. El anuncio reúne también funciones que 0.6.4.1 ya incluía. No es una nueva mejora del escritor IFC, del metrado o del motor Rust respecto a esa versión.

## Bases y fuentes

- Plugin: ZIP original `Arquitectura_IngeCAD_v1.48.47-dev.zip`, SHA-256 `662f55be7128263ea1e084ccff302225f3c159789ed5caf4950654daa8d84f95`. Se carga también ese paquete original, sin reconstruirlo, en el ensayo aislado.
- Copia de lectura del plugin: instantánea local `22e079d12291d77fd027177c938ee1bde1c059bb`. No se presenta como commit del main privado.
- IngeTrazo: etiqueta oficial `v0.6.4.2`, commit `65e2ed8de377faa1909a379b4932050b2ba8e508`, publicada el 29-11-2026 a las 10:32 UTC.
- IngeCAD: 0.8.0. Las ejecuciones del modelador usan únicamente IngeTrazo 0.6.4.2. La etiqueta anterior se consulta para comparar fuentes; no se ejecuta.
- La revisión no usa los cambios de R49 ni la propuesta R48B: ambos están fuera de la base v1.48.47-dev solicitada.

Fuentes oficiales:

- Publicación: https://github.com/ingelibre/ingetrazo/releases/tag/v0.6.4.2
- Comparación: https://github.com/ingelibre/ingetrazo/compare/v0.6.4.1...v0.6.4.2
- Versión: https://github.com/ingelibre/ingetrazo/blob/65e2ed8de377faa1909a379b4932050b2ba8e508/core/version.py
- Escritor IFC: https://github.com/ingelibre/ingetrazo/blob/65e2ed8de377faa1909a379b4932050b2ba8e508/formats/ifc.py
- Validador: https://github.com/ingelibre/ingetrazo/blob/65e2ed8de377faa1909a379b4932050b2ba8e508/core/turkiye_delivery.py

## Qué cambia realmente

La comparación contiene tres commits y **cinco archivos**:

| Archivo | Cambio | Efecto sobre Arquitectura |
|---|---|---|
| `formats/openskp_compat.py` | Conserva datos del lector para reconstruir carpetas de etiquetas | No interviene en la importación `.arqbim` |
| `formats/skp_openskp.py` | Recupera la opacidad de etiquetas desde los materiales del archivo | Beneficia a quien importe esos archivos en el modelador; no cambia nuestra cadena |
| `core/version.py` | 0.6.4.1 → 0.6.4.2 | El detector del plugin reconoce la nueva versión |
| `CHANGELOG.md` | Notas de versión, también acumuladas | No implica nuevas capacidades de API |
| Metadatos Flatpak | Descripción de la publicación | Sin efecto en el contrato |

Se ha comprobado identidad de contenido de `formats/ifc.py`, `formats/igz.py`, `core/bim.py`, `core/takeoff.py`, `core/turkiye_delivery.py`, `core/scene.py` y `core/group.py`; las sumas constan en las evidencias. El diff completo tampoco cambia el motor de topología, la API de extensiones ni sus operaciones de edición.

Por ello no atribuyo a pasar de 0.6.4.1 a 0.6.4.2 las grandes aceleraciones del anuncio, ni la incorporación de plantas IFC, componentes dinámicos, matrices, informes o USD: ya estaban en la base anterior. La corrección del lector se ha estudiado, sin instalar ni usar bibliotecas de SketchUp.

## Resultados de los ensayos

| Ensayo | Resultado |
|---|---|
| Pruebas dirigidas del plugin | **127 correctas, 0 omitidas y 0 fallos**, en 49,35 s |
| Carga aislada del ZIP original | Plugin 2D y extensión cargan; 44 copias compartidas verificadas |
| Detector y aviso reales | Detecta `0.6.4.2`, acepta sus capacidades y muestra la cabecera correcta |
| Cadena de modelo sintético | Contrato → escena → IGZ guardado/releído → IFC: **45 elementos, 2 plantas y 0 errores EXPRESS** |
| Cantidades IFC frente a metrado | **107 cantidades contrastadas** |
| Cantidades comunes frente al plugin | **104 cantidades contrastadas**, con las tolerancias geométricas del ensayo |
| Prueba R48 original sin cambios | **1 fallo reproducido**, causado por exigir literalmente `0.6.4.1` |

Las 127 pruebas incluyen materiales y protección de capas, cantidades y propiedades, huecos, muros curvos, ida y vuelta, recubrimientos de pilar, estructura y pluviales. No constituyen una repetición de la batería completa del plugin ni de las más de 15 000 pruebas anunciadas por IngeTrazo.

Para ejecutar la misma cadena de R48 con la versión nueva he creado un **ensayo externo** que cambia únicamente la versión exigida a `0.6.4.2` y la ubicación de sus fuentes. Se conservan íntegramente las comprobaciones de geometría, metrado, plantas y rechazo de capas. El diff de esas dos líneas se adjunta: no se ha quitado una validación del modelo ni modificado el script original.

## Incidencias y soluciones propuestas

### 1. La CI sigue fijada a la publicación anterior

En `.github/workflows/pruebas.yml:40` figura `ref: v0.6.4.1`. Mantenerla no valida el objetivo de trabajar solo con la última versión. Cambiar únicamente esa referencia provocaría el fallo del punto siguiente.

**Propuesta:** en una corrección conjunta, fijar `v0.6.4.2`, ajustar el ensayo de R48 y repetir la batería completa y la carga aislada en Ubuntu y Windows de esa CI. No añadir ramas para versiones antiguas.

### 2. El ensayo de R48 rechaza una versión válida

`scripts/verificar_cadena_r48.py:26` exige `__version__ == "0.6.4.1"`. Lo invoca `tests/test_r48_cadena_real.py:62`. La aserción falla con 0.6.4.2 antes de leer el contrato, por lo que no demuestra un error IFC.

**Propuesta:** hacer coherente la versión objetivo de esa guarda, el nombre del caso, la CI y la documentación con 0.6.4.2. El ensayo externo adjunto demuestra que la cadena posterior pasa sin cambios funcionales. No basta con borrar la aserción y dar por validado cualquier modelador.

### 3. El aviso reconoce 0.6.4.2, pero aún cita 0.6.4.1

`arquitectura/version_ingetrazo.py:15` establece un umbral de capacidades, no un bloqueo a una versión exacta. Reconoce correctamente 0.6.4.2: **no hace falta subir ese umbral por rutina** para que el programa funcione.

En cambio, `arquitectura/bim_export.py:26` muestra «IngeTrazo 0.6.4.2» y después describe limitaciones «en 0.6.4.1». En esta publicación siguen siendo ciertas, pero el mensaje parece sin revisar.

**Propuesta:** actualizar las referencias de la advertencia y los documentos a la versión efectivamente comprobada. Añadir su caso explícito de detección y aviso al revisar las pruebas. Si no hay fuentes configuradas en `INGETRAZO_SRC`, la detección sigue dando versión desconocida; la exportación no exige disponer de ellas.

### 4. Las capas IFC de los muros siguen bloqueadas

El validador real devuelve `Material layers are only implemented for IfcCovering` en `core/turkiye_delivery.py:154`. Se ha forzado un candidato bien formado: el escritor lo rechaza y no crea el archivo de salida. El plugin mantiene correctamente la protección de `ingetrazo_ext/arquitectura_bim.py:444`: conserva las capas en el IGZ y no rompe la exportación completa enviándolas como capas IFC de `IfcWall`.

**Propuesta:** conservar esa protección. La publicación no incorpora ni hace innecesaria la revisión R48B. Eliminar solamente el rechazo no resolvería por sí mismo la orientación y el referencial de capas en muros girados.

### 5. Persisten dos límites semánticos de los recubrimientos

El ensayo de pilar confirma volúmenes geométricos coherentes y cero errores EXPRESS, pero sigue dando:

| Recubrimiento | NetArea del contrato | NetArea del IFC |
|---|---:|---:|
| Partición / CLADDING | 6,48 m² | 11,5432 m² |
| Aislamiento / INSULATION | 4,80 m² | 8,540002 m² |

El contrato identifica el pilar; el IFC no crea `IfcRelCoversBldgElements` —recuento: **0**—. Son las reservas ya detectadas, no regresiones nuevas de 0.6.4.2. La mejora anunciada en cantidades de muros, losas y barras no acredita haber corregido este caso de `IfcCovering`.

**Propuesta:** mantener los casos mínimos al revisar el metrado de recubrimientos y la relación con su soporte. No sustituir las cantidades del contrato por las del IFC sin resolver qué superficie corresponde medir.

## Qué no queda resuelto y qué se puede aprovechar

- El escritor conserva las mismas clases admitidas. Las clases no soportadas siguen degradándose a `IfcBuildingElementProxy`: la actualización no aporta semántica específica de mobiliario o instalaciones.
- Continúan las reservas sobre `IfcOpeningElement`, relaciones `RelVoids`/`RelFills` y fronteras de espacio. Cero errores EXPRESS no acredita esas relaciones.
- El estado nuevo/existente/demoler ya existe en el escritor, pero no se convierte automáticamente en una ficha o un dato gestionado por Arquitectura. Su integración requeriría definir y conservar ese dato de extremo a extremo.
- Componentes dinámicos, matrices e informes son capacidades útiles del modelador, ya disponibles en la versión anterior. Usarlos para nuestro mobiliario o el ida y vuelta exigiría controlar identidad, planta, parámetros, materiales y Deshacer; actualizar IngeTrazo no hace esa integración.
- En **Planos 2D**, este parche no cambia las órdenes ni el dibujo de IngeCAD. Tampoco integra R49, rehace bloques ni corrige su carpintería: esos cambios requieren la entrega del plugin correspondiente.

## Alcance y conclusión operativa

Los ensayos se han hecho en Linux, Python 3.12 y las fuentes oficiales de 0.6.4.2. No se ha instalado ni certificado el ejecutable Windows, ni ejecutado un recorrido gráfico completo del modelador, pruebas de rendimiento Rust o pruebas de importación `.skp`.

**Recomiendo adoptar 0.6.4.2 como objetivo, revisar conjuntamente la CI y la guarda del ensayo y mantener las protecciones IFC actuales.** No se justifica rehacer el contrato o el importador por este parche. La base 1.48.47 continúa operativa en la cadena ensayada; sus reservas IFC siguen abiertas.

Se adjuntan logs, JUnit, el ajuste del ensayo externo, hashes de módulos, modelo sintético y sus resultados. Las fuentes versionadas de Arquitectura e IngeTrazo permanecen intactas.
